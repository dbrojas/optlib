# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- Divide the documentation: the README describes how to use the library, and `THEORY.md` and `CHANGELOG.md` contain the rest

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

[Unreleased]: https://github.com/dbrojas/optlib/compare/4560d04...HEAD

[0.8.0]: https://github.com/dbrojas/optlib/compare/6b8f684...4560d04

[0.7.0]: https://github.com/dbrojas/optlib/compare/23c2a69...6b8f684

[0.6.0]: https://github.com/dbrojas/optlib/compare/c6a975d...23c2a69

[0.5.1]: https://github.com/dbrojas/optlib/compare/398dad3...f205a74

[0.5.0]: https://github.com/dbrojas/optlib/compare/6df338b...398dad3

[0.4.0]: https://github.com/dbrojas/optlib/compare/2553ff6...6df338b

[0.3.0]: https://github.com/dbrojas/optlib/compare/a54c77e...2553ff6

[0.2.0]: https://github.com/dbrojas/optlib/compare/2d4cc0a...a54c77e

[0.1.0]: https://github.com/dbrojas/optlib/commits/2d4cc0a
