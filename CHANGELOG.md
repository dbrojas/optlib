# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.1.1] - 2027-01-01

### Changed

- Divide `optlib/gbs.py` into one file per type of option. The results are the same, and imports from `optlib.gbs` still work
- Move the library to the folder `src`, so that the tests use the installed package. To work on the library, install it first with `pip install -e ".[dev]"`

## [1.1.0] - 2026-12-30

### Changed

- The Greeks of American options are exact derivatives, instead of finite differences. Delta changes by less than 0.001 for more than 99% of options. Close to the price where early exercise becomes optimal, they no longer mix the two sides
- Large arrays of American options with Greeks take less than a third of the time. A call for a single option takes about 1.1 ms instead of 0.6 ms

## [1.0.0] - 2026-12-30

First stable version. The names that can be imported from `optlib` are the public interface.

### Added

- All functions and exceptions can be imported from `optlib`, for example `from optlib import american`. Imports from `optlib.gbs` still work
- `AUTHORS.md`
- Tests with every Python version from 3.8 to 3.15, and a code checker

### Changed

- Divide the documentation: the README describes how to use the library, and `THEORY.md` and `CHANGELOG.md` contain the rest
- Replace `setup.py` by `pyproject.toml`, with complete information about the package
- NumPy 1.17.3 is the oldest version that is supported

## [0.8.0] - 2026-12-30

### Added

- All functions accept arrays, to calculate many options in one call
- Rows of an array that fail are NaN, and are reported by the logger `optlib.gbs`
- `optlib.gbs.MAX_THREADS` limits the number of threads for large arrays

### Changed

- Calls for a single option return Python numbers. Most of them take longer than before, so use arrays instead of a loop

### Fixed

- Greeks of American options at low volatility. Rounding errors made them wrong for about 1 in 1,000 contracts with a volatility below 8%

## [0.7.0] - 2026-12-30

### Added

- `kirks_76_greeks()` for the Greeks of spread options
- Charts in the documentation, and `docs/charts.py` to draw them

### Changed

- The search for implied volatility starts closer to the result. The results are the same

## [0.6.0] - 2026-12-30

### Changed

- `kirks_76()` returns NaN instead of 0 for the Greeks, because it does not calculate them
- Prices that do not determine an implied volatility raise `GBS_CalculationError`
- Invalid inputs that raised other exceptions, or were not noticed, such as NaN, raise `GBS_InputError`

### Removed

- `optlib.api`, `OptionChain` and `Pricehistory`, because TD Ameritrade shut down the API that they used. The last version with this code is 0.5.1
- The pandas and requests dependencies

### Fixed

- American options with SciPy 1.14 and later
- Greeks of American options. Those of puts had the wrong sign for delta
- Rho of `black_76()`, `american_76()` and `asian_76()`
- Theta and vega of `asian_76()`, and its value at very low volatility
- American options at very low volatility, which failed
- Implied volatility of some options that are far out of the money, which was not found
- Formulas in the documentation that did not match the code
- The tests, which did not fail if a value was wrong

## [0.5.1] - 2022-06-27

### Changed

- The functions of `optlib.api` list their parameters (added on 2022-11-18, without a new version number)
- Use requests instead of curl for the TD Ameritrade API ([@wassname](https://github.com/wassname))

## [0.5.0] - 2021-05-21

### Added

- `get()` on the classes for API responses, to request the data from the API
- The API key can be set in the environment variable `TDA_API_KEY`

### Changed

- Rename `optlib.classes` to `optlib.instruments`. Its classes can be imported from `optlib`

## [0.4.0] - 2021-04-10

### Added

- Classes for the responses of the TD Ameritrade API
- Functions for quotes and fundamental data

## [0.3.0] - 2020-09-05

### Added

- Historical data from the TD Ameritrade API

## [0.2.0] - 2020-08-31

### Added

- `optlib.api`, to get option chains from the TD Ameritrade API

## [0.1.0] - 2020-08-17

First version as a Python package, by Daniel Rojas.

### Added

- `optlib.gbs`, with the pricing functions from the notebook of Davis Edwards
- Tests and installation instructions

### Removed

- The notebook `GBS.ipynb`

## 2017

Before it was a package, by Davis Edwards.

- 2017-07-21: Match the parameter order of all functions to Haug's "The Complete Guide to Option Pricing Formulas"
- 2017-06-21: Add documentation for the Bjerksund-Stensland models
- 2017-06-07: Expand the sensitivity tests for the American option approximation
- 2017-05-19: Add implied volatility calculations
- 2017-05-18: Add the Bjerksund-Stensland (2002) approximation for American options
- 2017-05-10: Add graphics for sensitivity analysis
- 2017-04-09: Add spread options (Kirk's approximation)
- 2017-03-02: Add TeX formulas to describe the calculations
- 2017-01-01: Create the GBS and Asian option formulas

[Unreleased]: https://github.com/dbrojas/optlib/compare/v1.1.1...HEAD

[1.1.1]: https://github.com/dbrojas/optlib/compare/v1.1.0...v1.1.1

[1.1.0]: https://github.com/dbrojas/optlib/compare/v1.0.0...v1.1.0

[1.0.0]: https://github.com/dbrojas/optlib/compare/v0.8.0...v1.0.0

[0.8.0]: https://github.com/dbrojas/optlib/compare/v0.7.0...v0.8.0

[0.7.0]: https://github.com/dbrojas/optlib/compare/v0.6.0...v0.7.0

[0.6.0]: https://github.com/dbrojas/optlib/compare/v0.5.1...v0.6.0

[0.5.1]: https://github.com/dbrojas/optlib/compare/v0.5.0...v0.5.1

[0.5.0]: https://github.com/dbrojas/optlib/compare/v0.4.0...v0.5.0

[0.4.0]: https://github.com/dbrojas/optlib/compare/v0.3.0...v0.4.0

[0.3.0]: https://github.com/dbrojas/optlib/compare/v0.2.0...v0.3.0

[0.2.0]: https://github.com/dbrojas/optlib/compare/v0.1.0...v0.2.0

[0.1.0]: https://github.com/dbrojas/optlib/releases/tag/v0.1.0
