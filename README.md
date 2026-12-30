# optlib

[![tests](https://github.com/dbrojas/optlib/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/dbrojas/optlib/actions/workflows/tests.yml)

Prices financial options with closed-form formulas, in Python. `optlib` calculates the value, the Greeks and the implied volatility of a single option, or of millions of options at once.

- [Purpose](#purpose)
- [Installation](#installation)
- [Usage](#usage)
  - [One option](#one-option)
  - [Many options](#many-options)
  - [Model inputs](#model-inputs)
  - [Outputs](#outputs)
  - [Invalid inputs](#invalid-inputs)
- [Theory](THEORY.md): formulas, accuracy, limitations and bibliography
- [Changelog](CHANGELOG.md)

## Purpose

Most models in this library are variations of Black Scholes, for European options, which can only be exercised on the expiration date. Others are approximations for options that Black Scholes does not cover: American options, which can be exercised earlier, options on an average price, and options on the difference between two prices. These models are widely used, and are the benchmark for more complicated ones.

This documentation assumes that you know the terminology of options.

| Options on                                      | Exercise | Value and Greeks                    | Implied volatility      |
|-------------------------------------------------|----------|-------------------------------------|-------------------------|
| Stocks without dividends                        | European | `black_scholes()`                   | `euro_implied_vol()`    |
| Stocks and indexes with a continuous dividend   | European | `merton()`                          | `euro_implied_vol()`    |
| Commodities and other futures                   | European | `black_76()`                        | `euro_implied_vol_76()` |
| Currencies                                      | European | `garman_kohlhagen()`                | `euro_implied_vol()`    |
| Average price of a commodity (Asian options)    | European | `asian_76()`                        |                         |
| Spread between two commodities                  | European | `kirks_76()`, `kirks_76_greeks()`   |                         |
| Stocks                                          | American | `american()`                        | `amer_implied_vol()`    |
| Commodities and other futures                   | American | `american_76()`                     | `amer_implied_vol_76()` |

The functions that end with `_76` are for commodities, after the Black 76 model.

[THEORY.md](THEORY.md) explains the models. Read its [limitations](THEORY.md#limitations) before you rely on the results.

## Installation

`optlib` requires Python 3.8 or later. Install it from GitHub:

```bash
pip install git+https://github.com/dbrojas/optlib.git
```

To install one of the [versions](CHANGELOG.md), add its tag, for example `optlib.git@v1.0.0`.

Do not use `pip install optlib`. The package with that name on PyPI is a different project.

To work on the library itself, clone the repository, install it with the tools for development, and run the tests and the code checker:

```bash
git clone https://github.com/dbrojas/optlib.git
cd optlib
pip install -e ".[dev]"
python -m unittest discover -s tests
ruff check .
```

After a change to the models, draw the charts of the documentation again:

```bash
python docs/charts.py
```

## Usage

### One option

An American put on a stock at a price of 100, with a strike of 95, 6 months to expiration, an interest rate of 5%, a dividend yield of 2% and a volatility of 25%:

```python
from optlib import american

value, delta, gamma, theta, vega, rho = american("p", fs=100, x=95, t=0.5, r=0.05, q=0.02, v=0.25)
# value is 4.0977, delta is -0.3256
```

The volatility that explains a price of 4.20 for the same option:

```python
from optlib import amer_implied_vol

amer_implied_vol("p", fs=100, x=95, t=0.5, r=0.05, q=0.02, cp=4.20)
# 0.2540
```

### Many options

Every input can be a number or an array, a list or a pandas column. With arrays, the functions calculate one option per row, which is much faster than a loop:

```python
import numpy as np
from optlib import american

value, delta, gamma, theta, vega, rho = american(
    option_type=np.array(["c", "p", "p"]),
    fs=np.array([100, 100, 100]),
    x=np.array([95, 100, 105]),
    t=0.5,
    r=0.05,
    q=0.02,
    v=np.array([0.25, 0.22, 0.2])
)
# delta is array([ 0.6717091 , -0.44115912, -0.5907213 ])
```

Numbers apply to all rows. The inputs are combined by the [broadcasting rules](https://numpy.org/doc/stable/user/basics.broadcasting.html) of NumPy, so a row of strikes and a column of volatilities give a table.

This is the time for 1,000,000 options, on a server with 4 processor cores:

| Model                                | 4 threads | 1 thread |
|--------------------------------------|-----------|----------|
| European options with Greeks         | 0.06 s    | 0.09 s   |
| Implied volatility, European options | 0.4 s     | 0.5 s    |
| American options with Greeks         | 7 s       | 16 s     |
| Implied volatility, American options | 5 s       | 10 s     |

Large arrays use several threads: from 65,536 rows, or about 7,000 for American options with Greeks. Set `optlib.gbs.MAX_THREADS = 1` to use one, for example if your program already runs several calculations at the same time.

### Model inputs

Inputs can be given by position or by name:

| Function                | Inputs, in this order                              |
|-------------------------|----------------------------------------------------|
| `black_scholes()`       | `option_type, fs, x, t, r, v`                      |
| `merton()`              | `option_type, fs, x, t, r, q, v`                   |
| `black_76()`            | `option_type, fs, x, t, r, v`                      |
| `garman_kohlhagen()`    | `option_type, fs, x, t, r, rf, v`                  |
| `asian_76()`            | `option_type, fs, x, t, t_a, r, v`                 |
| `kirks_76()`            | `option_type, f1, f2, x, t, r, v1, v2, corr`       |
| `kirks_76_greeks()`     | `option_type, f1, f2, x, t, r, v1, v2, corr`       |
| `american()`            | `option_type, fs, x, t, r, q, v`                   |
| `american_76()`         | `option_type, fs, x, t, r, v`                      |
| `euro_implied_vol()`    | `option_type, fs, x, t, r, q, cp`                  |
| `euro_implied_vol_76()` | `option_type, fs, x, t, r, cp`                     |
| `amer_implied_vol()`    | `option_type, fs, x, t, r, q, cp`                  |
| `amer_implied_vol_76()` | `option_type, fs, x, t, r, cp`                     |

This is what they mean:

| Input         | Description                                                                                         | Valid range              |
|---------------|-----------------------------------------------------------------------------------------------------|--------------------------|
| `option_type` | `"c"` for a call, `"p"` for a put                                                                   |                          |
| `fs`          | Price of the underlying: the forward price for commodities, the spot price for the others           | 0.01 to 2,147,483,248    |
| `x`           | Strike price. For spread options, it can be zero or negative                                        | 0.01 to 2,147,483,248    |
| `t`           | Time to expiration in years. 0.5 is six months                                                      | 0.001 to 100             |
| `r`           | Risk free interest rate. 0.05 is 5%                                                                 | -1 to 2                  |
| `v`           | Volatility per year. 0.25 is 25%                                                                    | 0.005 to 2               |
| `q`           | Continuous dividend yield. 0 if there are no dividends                                              | `r - q` from -1 to 1     |
| `rf`          | Risk free interest rate of the foreign currency                                                     | `r - rf` from -1 to 1    |
| `t_a`         | Time to the start of the averaging period in years. 0 if it starts now                              | 0 to `t`                 |
| `f1`, `f2`    | Forward prices of the two assets, in the same unit                                                  | `f1 / (f2 + x)` as `fs`  |
| `v1`, `v2`    | Volatilities of the two assets                                                                      | combined volatility as `v` |
| `corr`        | Correlation between the prices of the two assets                                                    | -1 to 1                  |
| `cp`          | Price of the option in the market                                                                   | see [Invalid inputs](#invalid-inputs) |

For the implied volatility of options on currencies, use `rf` as `q`.

### Outputs

The implied volatility functions return the volatility. The others return six results:

| Position | Result    | Description                                                                                  |
|----------|-----------|----------------------------------------------------------------------------------------------|
| 0        | **Value** | Value of the option                                                                          |
| 1        | **Delta** | Sensitivity of the value to the price of the underlying                                      |
| 2        | **Gamma** | Sensitivity of delta to the price of the underlying                                          |
| 3        | **Theta** | Change of the value as time passes, per year. Divide it by 365 for a day                     |
| 4        | **Vega**  | Sensitivity of the value to the volatility                                                   |
| 5        | **Rho**   | Sensitivity of the value to the risk free rate. The dividend yield or foreign rate stays the same |

A spread option depends on two prices and two volatilities. So `kirks_76()` returns NaN for the Greeks, and `kirks_76_greeks()` returns a named tuple:

| Result                 | Description                                                                 |
|------------------------|-----------------------------------------------------------------------------|
| `value`                | Value of the option, the same as `kirks_76()`                               |
| `delta_f1`, `delta_f2` | Sensitivity of the value to the price of asset 1 and asset 2                |
| `gamma_f1`, `gamma_f2` | Sensitivity of each delta to the price of its own asset                     |
| `gamma_cross`          | Sensitivity of each delta to the price of the other asset                   |
| `theta`                | Change of the value as time passes, per year                                |
| `vega_v1`, `vega_v2`   | Sensitivity of the value to the volatility of asset 1 and asset 2           |
| `rho`                  | Sensitivity of the value to the risk free rate                              |
| `corr_sensitivity`     | Sensitivity of the value to the correlation                                 |

For example, `kirks_76_greeks("c", 100, 90, 5, 1, 0.05, 0.3, 0.25, 0.6).delta_f2` is -0.507. A price of asset 2 that is 1 higher lowers the value by about 0.51.

### Invalid inputs

If all inputs are numbers, the functions raise an exception:

- `GBS_InputError` if an input is outside of its valid range
- `GBS_CalculationError` if there is no implied volatility for a price, for example because it is below the value of exercising the option

If any input is an array, only the results of the rows that fail are NaN. The `logging` module reports them, with the logger `optlib.gbs`:

- `WARNING`: one message per call, which counts the rows by reason. Python prints it by default.
  ```
  american: 2 of 1,000,000 rows failed, their results are NaN: 2 with an invalid Time (T)
  ```
- `DEBUG`: one message for each of these rows, with its number, input and valid range.

To hide the warnings, use `logging.getLogger("optlib.gbs").setLevel(logging.ERROR)`.

## License

[MIT](LICENSE). See [AUTHORS.md](AUTHORS.md) for the contributors.
