"""Calculates single options and arrays of options with the same formulas

Every model has one implementation, that calculates many options (rows) at once. It is called a kernel here. A kernel
takes the sign of the option type (1 for calls and -1 for puts) and one array of numbers per input, all with the same
length. It returns a list with one array per output, and None or an array with the reason why each row failed (see
Failure; 0 if it did not).

run() is between the public functions and the kernels. It checks the inputs, so that the kernels do not have to:
    - If all inputs are single numbers, it returns single numbers, and raises an exception if the option is invalid.
    - If any input is an array, it returns arrays. Rows that fail are NaN, and are reported with the logging module:
      one WARNING per call that counts them by reason, and a DEBUG message for each row.
"""

import logging
import math
from collections import namedtuple
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from optlib._validation import GBS_CalculationError, GBS_InputError

# The name of the logger is part of the public interface, and it is older than this file
logger = logging.getLogger("optlib.gbs")

# Rows that are calculated together. The first number keeps them in the cache of the processor. Threads need more rows.
# With short calculations, they spend their time on waiting for each other (for the lock of the Python interpreter)
_CHUNK = 4096
_THREAD_CHUNK = 65536

# A failure that only a kernel can detect. message is a function of the inputs of the row
Failure = namedtuple("Failure", ["summary", "message"])

# Is added to the reason of a failure, if the value is NaN
_IS_NAN = 1000


# The setting is a variable that programs can change, so read it in each call. optlib.gbs imports the models, which
# import this file, so it can only be imported here
def _max_threads():
    from optlib import gbs
    return gbs.MAX_THREADS


# checks is a function of the inputs. It returns a list of (name, value, lowest and highest valid value)
def run(model, kernel, checks, option_type, inputs, outputs=6, failures=(), **constants):
    inputs = [np.asarray(value) for value in inputs]
    option_type = np.asarray(option_type)
    if option_type.dtype.kind != "U":
        option_type = option_type.astype(str)

    shape = np.broadcast(option_type, *inputs).shape
    size = math.prod(shape)
    # Broadcasting does not copy the data. Neither does reshape, unless there are several dimensions
    option_type, *inputs = [np.broadcast_to(value, shape).reshape(-1) for value in (option_type, *inputs)]

    results = np.empty((outputs, size))

    # Why each row failed. 0 if it did not, 1 for the option type, and then the checks in their order, followed by the
    # failures of the kernel. _IS_NAN is added if the value that was checked is NaN
    reasons = np.zeros(size, dtype=np.int16)

    def calculate(rows):
        columns = [np.array(value[rows], dtype=float) for value in inputs]
        sign = np.where(option_type[rows] == "c", 1.0, np.where(option_type[rows] == "p", -1.0, 0.0))
        reason = np.where(sign == 0, 1, 0)

        # Dividing by zero and the like only happens in rows that fail, or that are replaced later
        with np.errstate(all="ignore"):
            limits = checks(*columns)
            for number, (_, value, low, high) in enumerate(limits, start=2):
                valid = (value >= low) & (value <= high)
                if not valid.all():
                    invalid = np.where(np.isnan(value), number + _IS_NAN, number)
                    reason = np.where(valid | (reason != 0), reason, invalid)

            valid = reason == 0
            if valid.all():
                result, failed = kernel(sign, *columns, **constants)
                for output, values in zip(results, result):
                    output[rows] = values
                if failed is not None:
                    reason = np.where(failed, failed + 1 + len(limits), 0)
            elif valid.any():
                result, failed = kernel(sign[valid], *[column[valid] for column in columns], **constants)
                for output, values in zip(results, result):
                    part = output[rows]
                    part[valid] = values
                if failed is not None:
                    reason[valid] = np.where(failed, failed + 1 + len(limits), 0)
        reasons[rows] = reason

    threads = min(_max_threads(), math.ceil(size / _THREAD_CHUNK))
    chunk = _THREAD_CHUNK if threads > 1 else _CHUNK
    chunks = [slice(start, start + chunk) for start in range(0, size, chunk)]
    if threads > 1:
        with ThreadPoolExecutor(threads) as pool:
            list(pool.map(calculate, chunks))
    else:
        for rows in chunks:
            calculate(rows)

    failed = np.flatnonzero(reasons)
    if failed.size:
        _report(model, checks, failures, option_type, inputs, shape, reasons, failed)
        results[:, failed] = np.nan

    if shape == ():
        return tuple(results[:, 0].tolist())
    return tuple(output.reshape(shape) for output in results)


# Raise an exception for a single option, or log the rows of an array that failed
def _report(model, checks, failures, option_type, inputs, shape, reasons, failed):
    columns = [np.array(value[failed], dtype=float) for value in inputs]
    with np.errstate(all="ignore"):
        limits = checks(*columns)
    names = ["option_type"] + [name for name, _, _, _ in limits]

    def summary(reason):
        if reason > _IS_NAN:
            return "with NaN for {0}".format(names[reason - _IS_NAN - 1])
        if reason > len(names):
            return failures[reason - len(names) - 1].summary
        return "with an invalid {0}".format(names[reason - 1])

    def message(i):
        reason = reasons[failed[i]] % _IS_NAN
        if reason == 1:
            return "Invalid Input option_type ({0}). Acceptable value are: c, p".format(option_type[failed[i]])
        if reason > len(names):
            return failures[reason - len(names) - 1].message(option_type[failed[i]], *[column[i] for column in columns])
        name, *numbers = limits[reason - 2]
        value, low, high = [np.broadcast_to(number, failed.shape)[i] for number in numbers]
        return "Invalid Input {0} = {1}. Acceptable range for inputs is {2} to {3}".format(name, value, low, high)

    if shape == ():
        raise (GBS_CalculationError if reasons[0] % _IS_NAN > len(names) else GBS_InputError)(message(0))

    counts = sorted(zip(*np.unique(reasons[failed], return_counts=True)), key=lambda pair: -pair[1])
    logger.warning("%s: %s of %s rows failed, their results are NaN: %s", model, format(failed.size, ","),
                   format(reasons.size, ","),
                   ", ".join("{0:,} {1}".format(count, summary(reason)) for reason, count in counts))
    if logger.isEnabledFor(logging.DEBUG):
        for i, row in enumerate(failed):
            position = row if len(shape) == 1 else tuple(int(index) for index in np.unravel_index(row, shape))
            logger.debug("%s: row %s: %s", model, position, message(i))


# Difference of two inputs that can be numbers, lists or arrays
def subtract(a, b):
    return np.subtract(np.asarray(a, dtype=float), np.asarray(b, dtype=float))
