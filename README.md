# optlib
A library to price financial options using closed-form solutions written in Python. Original code written by Davis Edwards, packaged by Daniel Rojas. MIT License.

**Changelog**

* 1/1/2017 Davis Edwards, Created GBS and Asian option formulas
* 3/2/2017 Davis Edwards, added TeX formulas to describe calculations
* 4/9/2017 Davis Edwards, added spread option (Kirk's approximation)
* 5/10/2017 Davis Edwards, added graphics for sensitivity analysis
* 5/18/2017 Davis Edwards, added Bjerksund-Stensland (2002) approximation for American Options
* 5/19/2017 Davis Edwards, added implied volatility calculations
* 6/7/2017 Davis Edwards, expanded sensitivity tests for American option approximation.
* 6/21/2017 Davis Edwards, added documentation for Bjerksund-Stensland models
* 7/21/2017 Davis Edwards, refactored all of the functions to match the parameter order to Haug's "The Complete Guide to Option Pricing Formulas".
* 08/31/2020 Daniel Rojas, Added functionality to fetch option chains using the TDAmeritrade API.
* 09/05/2020 Daniel Rojas, Added functionality to fetch historical data using the TDAmeritrade API.
* 04/10/2021 Daniel Rojas, Write classes to represent API responses
* 12/30/2026 Version 0.6.0
    * Removed `optlib.api`, `OptionChain` and `Pricehistory`, because TDAmeritrade shut down the API that they used. The last version with this code is 0.5.1.
    * American options work with SciPy 1.14 and later. pandas and requests are no longer required.
    * Changed results: all Greeks of American options, rho of `black_76()`, `american_76()` and `asian_76()`, and theta and vega of `asian_76()`. Prices are the same, except `asian_76()` at very low volatility, which was wrong.
    * `kirks_76()` returns NaN instead of 0 for the Greeks, because it does not calculate them.
    * American options no longer fail at very low volatility. Implied volatility is found for more options, and prices that do not determine a volatility raise `GBS_CalculationError`.
* 12/30/2026 Version 0.7.0
    * Added `kirks_76_greeks()` for the Greeks of spread options.
    * The search for implied volatility starts closer to the result. The results are the same.
    * Added charts to README.md.
* 12/30/2026 Version 0.8.0
    * All functions accept arrays, to calculate many options in one call. See [Arrays](#arrays).
    * Corrected the Greeks of American options at low volatility. Rounding errors made them wrong for about 1 in 1,000 contracts with a volatility below 8%.
    * Calls for a single option return Python numbers. Most of them take longer than before, so use arrays instead of a loop.

## Installation

To install `optlib` clone the repository
```
git clone https://github.com/BartolomeD/optlib.git
```

Create a virtual environment
```
python3 -m venv env
source env/bin/activate
```

and in the `optlib` directory execute
```
pip install .
```

To run the tests, execute
```
python -m unittest discover -s tests
```

To draw the charts in this file again after a change to the models, install the library and `matplotlib`, and execute
```
python docs/charts.py
```

## Purpose

The software in this model is intended to price particular types of financial products called "options". These are a common type of financial product and fall into the category of "financial derivative". This documentation assumes that the reader is already familiar with options terminology. The models are largely variations of the Black Scholes Merton option framework (collectively called "Black Scholes Genre" or "Generalized Black Scholes") that are used to price European options (options that can only be exercised at one point in time). This library also includes approximations to value American options (options that can be exercised prior to the expiration date) and implied volatility calculators.

Pricing Formulas
1. `black_scholes()` Stock Options (no dividend yield)
2. `merton()` Assets with continuous dividend yield (Index Options)
3. `black_76()` Commodity Options
4. `garman_kohlhagen()` FX Options
5. `asian_76()` Asian Options on Commodities
6. `kirks_76()` Spread Options (Kirk's Approximation)
7. `kirks_76_greeks()` Spread Options with Greeks for both assets
8. `american()` American options
9. `american_76()` American Commodity Options

Implied Volatility Formulas

10.  `euro_implied_vol()` Implied volatility calculator for European options
11.  `euro_implied_vol_76()` Implied volatility calculator for European commodity options
12.  `amer_implied_vol()` Implied volatility calculator for American options
13.  `amer_implied_vol_76()` Implied volatility calculator for American commodity options

Note:
In honor of the `black_76` model, the `_76` on the end of functions indicates a commodity option.

## Scope
This model is built to price financial option contracts on a wide variety of financial commodities. These options are widely used and represent the benchmark to which other (more complicated) models are compared. While those more complicated models may outperform these models in specific areas, out-performance is relatively uncommon. By an large, these models have taken on all challengers and remain the de-facto industry standard.

## Theory

### Generalized Black Scholes
Black Scholes genre option models widely used to value European options. The original “Black Scholes” model was published in 1973 for non-dividend paying stocks. This created a revolution in quantitative finance and opened up option trading to the general population. Since that time, a wide variety of extensions to the original Black Scholes model have been created. Collectively, these are referred to as "Black Scholes genre” option models. Modifications of the formula are used to price other financial instruments like dividend paying stocks, commodity futures, and FX forwards. Mathematically, these formulas are nearly identical. The primary difference between these models is whether the asset has a carrying cost (if the asset has a cost or benefit associated with holding it) and how the asset gets present valued. To illustrate this relationship, a “generalized” form of the Black Scholes equation is shown below.

The Black Scholes model is based on number of assumptions about how financial markets operate. Black Scholes style models assume:

1.	**Arbitrage Free Markets**. Black Scholes formulas assume that traders try to maximize their personal profits and don’t allow arbitrage opportunities (riskless opportunities to make a profit) to persist.
2.	**Frictionless, Continuous Markets**. This assumption of frictionless markets assumes that it is possible to buy and sell any amount of the underlying at any time without transaction costs.
3.	**Risk Free Rates**. It is possible to borrow and lend money at a risk-free interest rate
4.	**Log-normally Distributed Price Movements**. Prices are log-normally distributed and described by Geometric Brownian Motion
5.	**Constant Volatility**. The Black Scholes genre options formulas assume that volatility is constant across the life of the option contract.

In practice, these assumptions are not particularly limiting. The primary limitation imposed by these models is that it is possible to (reasonably) describe the dispersion of prices at some point in the future in a mathematical equation.

In the traditional Black Scholes model intended to price stock options, the underlying assumption is that the stock is traded at its present value and that prices will follow a random walk diffusion style process over time. Prices are assumed to start at the spot price and, on the average, to drift upwards over time at the risk free rate. The Merton formula modifies the basic Black Scholes equation by introducing an additional term to incorporate dividends or holding costs. The Black 76 formula modifies the assumption so that the underlying starts at some forward price rather than a spot price. A fourth variation, the Garman Kohlhagen model, is used to value foreign exchange (FX) options. In the GK model, each currency in the currency pair is discounted based on its own interest rate.

1. **Black Scholes (Stocks)**. In the traditional Black Scholes model, the option is based on common stock - an instrument that is traded at its present value. The stock price does not get present valued – it starts at its present value (a ‘spot price’) and drifts upwards over time at the risk free rate.
2. **Merton (Stocks with continuous dividend yield)**. The Merton model is a variation of the Black Scholes model for assets that pay dividends to shareholders. Dividends reduce the value of the option because the option owner does not own the right to dividends until the option is exercised.
3. **Black 76 (Commodity Futures)**. The Black 76 model is for an option where the underlying commodity is traded based on a future price rather than a spot price. Instead of dealing with a spot price that drifts upwards at the risk free rate, this model deals with a forward price that needs to be present valued.
4. **Garman-Kohlhagen (FX Futures)**. The Garman Kohlhagen model is used to value foreign exchange (FX) options. In the GK model, each currency in the currency pair is discounted based on its own interest rate.

An important concept of Black Scholes models is that the actual way that the underlying asset drifts over time isn't important to the valuation. Since European options can only be exercised when the contract expires, it is only the distribution of possible prices on that date that matters - the path that the underlying took to that point doesn't affect the value of the option. This is why the primary limitation of the model is being able to describe the dispersion of prices at some point in the future, not that the dispersion process is simplistic.

The generalized Black Scholes formula can found below (see Figure 1). While these formulas may look complicated at first glance, most of the terms can be found as part of an options contract or are prices readily available in the market.  The only term that is difficult to calculate is the implied volatility (σ). Implied volatility is typically calculated using prices of other options that have recently been traded.

*Call Price*

```math
C = Fe^{(b-r)T} N(D_1) - Xe^{-rT} N(D_2)
```

*Put Price*

```math
P = Xe^{-rT} N(-D_2) - Fe^{(b-r)T} N(-D_1)
```

with the following intermediate calculations

```math
D_1 = \frac{ln\frac{F}{X} + (b+\frac{V^2}{2})T}{V*\sqrt{T}}
```



```math
D_2 = D_1 - V\sqrt{T}
```

and the following inputs

|    Symbol    |    Meaning    |
|--------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
|    F or S   |    **Underlying Price**. The price of the underlying asset on the valuation date. S is used commonly used to represent a spot price, F a forward price     |
|    X    |    **Strike Price**. The strike, or exercise, price of the option.    |
|    T    |    **Time to expiration**. The time to expiration in years. This can be calculated by comparing the time between the expiration date and the valuation date. T = (t_1 - t_0) / 365    |
|    t_0    |    **Valuation Date**. The date on which the option is being valued. For example, it might be today’s date if the option we being valued today.    |
|    t_1    |    **Expiration Date**. The date on which the option must be exercised.    |
|    V    |    **Volatility**. The volatility of the underlying security. This factor usually cannot be directly observed in the market. It is most often calculated by looking at the prices for recent option transactions and back-solving a Black-Scholes style equation to find the volatility that would result in the observed price. This is commonly abbreviated with the Greek letter sigma, σ, although V is used here for consistency with the code below.    |
|    q    |    **Continuous Yield**. Used in the Merton model, this is the continuous yield of the underlying security. Option holders are typically not paid dividends or other payments until they exercise the option. As a result, this factor decreases the value of an option.    |
|    r    |    **Risk Free Rate**. This is expected return on a risk-free investment. This is commonly a approximated by the yield on a low-risk government bond or the rate that large banks borrow between themselves (LIBOR). The rate depends on tenor of the cash flow. For example, a 10-year risk-free bond is likely to have a different rate than a 20-year risk-free bond.    |
|    rf    |    **Foreign Risk Free Rate**. Used in the Garman-Kohlhagen model, this is the risk free rate of the foreign currency. Each currency will have a risk free rate.    |

**Figure 1.** Generalized Black Scholes Formula.

The correction term, b, varies by formula – it differentiates the various Black Scholes formula from one another (see Figure 2). The cost of carry refers to the cost of “carrying” or holding a position. For example, holding a bond may result in earnings from interest, holding a stock may result in stock dividends, or the like. Those payments are made to the owner of the underlying asset and not the owner of the option. As a result, they reduce the value of the option.

|      | Model              | Cost of Carry (b) |
| ---- | ------------------ | ----------------- |
| 1.   | `black_scholes`    | b = r             |
| 2.   | `merton`           | b = r - q         |
| 3.   | `black_76`         | b = 0             |
| 4.   | `garman_kohlhagen` | b = r - rf        |
| 5.   | `asian_76`         | b = 0, modified V |

**Figure 2.** Generalized Black Scholes Cost of Carry Adjustment.

Chart 1 shows how the value and the Greeks of a call depend on the price of the underlying and the time to expiration. Close to expiration, gamma and theta are concentrated around the strike price, while vega and rho get smaller.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/greeks-dark.svg">
  <img src="docs/greeks-light.svg" alt="Six line charts of the value, delta, gamma, theta, vega and rho of a call against the price of the underlying, for 1 month, 6 months and 1 year to expiration. For 1 month, gamma and theta have a sharp peak near the strike of 100. Vega and rho are largest for 1 year.">
</picture>

**Chart 1.** Value and Greeks of a Call. `black_scholes()` with X = 100, r = 5% and V = 25%.

### Asian Volatility Adjustment

An Asian option is an option whose payoff is calculated using the average price of the underlying over some period of time rather than the price on the expiration date. As a result, Asian options are also called average price options. The reason that traders use Asian options is that averaging a settlement price over a period of time reduces the affect of manipulation or unusual price movements on the expiration date on the value of the option. As a result, Asian options are often found on strategically important commodities, like crude oil or in markets with intermittent trading.

The average of a set of random numbers (prices in this case) will have a lower dispersion (a lower volatility) than the dispersion of prices observed on any single day. As a result, the implied volatility used to price Asian options will usually be slightly lower than the implied volatility on a comparable European option. From a mathematical perspective, valuing an Asian option is slightly complicated since the average of a set of log-normal distributions is not itself log-normally distributed. However, a reasonably good approximation of the correct answer is not too difficult to obtain.

In the case of Asian options on futures, it is possible to use a modified Black-76 formula that replaces the implied volatility term with an adjusted implied volatility of the average price.  As long as the first day of the averaging period is in the future, the following formula can be used to value Asian options (see Figure 3).

*Asian Adjusted Volatility*

```math
V_a = \sqrt{\frac{ln(M)}{T}}
```

with the intermediate calculation

```math
M = \frac{2e^{V^2T} - 2e^{V^2t_a}[1+V^2(T-t_a)]}{V^4(T-t_a)^2}
```

| Symbol | Meaning |
|--------|-----------------------------------------------------------------------------------------------------------------|
| Va | **Asian Adjusted Volatility**, This will replace the volatility (V) term in the GBS equations shown previously. |
| T | **Time to expiration**. The time to expiration of the option (measured in years).  |
| t_a | **Time to start of averaging period**. The time to the start of the averaging period (measured in years). |

**Figure 3.** Asian Option Formula.

For a low volatility or a short averaging period, the numerator of M is a small difference of large numbers. The code uses a power series there.

The longer the averaging period, the lower the value of the option (see Chart 2). As the start of the averaging period gets closer to the expiration, the value gets closer to that of an option without averaging.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/asian-dark.svg">
  <img src="docs/asian-light.svg" alt="Line chart of the value of an Asian call against the start of the averaging period. It rises from 5.49 when averaging over the whole year to 9.46, the value without averaging.">
</picture>

**Chart 2.** Value of an Asian Call. `asian_76()` with F = 100, X = 100, T = 1, r = 5% and V = 25%.

#### Accuracy

The approximation gets worse as volatility rises and as the averaging period gets longer. This is the error of `asian_76()` compared to a Monte Carlo simulation, for a call with F = 100, X = 100, T = 1 and r = 5%:

| Volatility | Averaging over the whole year (t_a = 0) | Averaging over the last 6 months (t_a = 0.5) |
|------------|------------------------------------------|-----------------------------------------------|
| 20%        | +0.2%                                    | 0.0%                                          |
| 50%        | +1.3%                                    | +0.2%                                         |
| 80%        | +3.3%                                    | +0.4%                                         |
| 120%       | +7.4%                                    | +0.9%                                         |
| 200%       | +19%                                     | +2%                                           |

Errors relative to the price are larger for options that are far out of the money, even at a low volatility. For example, with X = 130, a volatility of 20% and averaging over the whole year, the result is 0.050 instead of 0.060.

The simulation used 160,000 pairs of antithetic paths with 300 averaging points, and the geometric average as control variate. The standard error of the values in the table is about 0.1% of the price or less, except for a volatility of 200%, where it is about 0.4%.


### Spread Option (Kirk's Approximation) Calculation

Spread options are based on the spread between two commodity prices. They are commonly used to model physical investments as "real options" or to mark-to-market contracts that hedge physical assets. For example, a natural gas fueled electrical generation unit can be used to convert fuel (natural gas) into electricity. Whenever this conversion is profitable, it would be rational to operate the unit. This type of conversion is readily modeled by a spread option. When the spread of (electricity prices - fuel costs) is greater than the conversion cost, then the unit would operate. In this example, the conversion cost, which might be called the *Variable Operations and Maintenance* (VOM) for a generation unit, would represent the strike price.

Analytic formulas similar to the Black Scholes equation are commonly used to value commodity spread options. One such formula is called *Kirk’s approximation*. While an exact closed form solution does not exist to value spread options, approximate solutions can give reasonably accurate results.  Kirk’s approximation uses a Black Scholes style framework to analyze the joint distribution that results from the ratio of two log-normal distributions.

In a Black Scholes equation, the distribution of price returns is assumed to be normally distributed on the expiration date. Kirk’s approximation builds on the Black Scholes framework by taking advantage of the fact that the ratio of two log-normally distributed prices is log-normally distributed too.  By modeling a ratio of two prices rather than the spread between the prices, Kirk’s approximation can use the same formulas designed for options based on a single underlying. In other words, Kirk’s approximation uses an algebraic transformation to fit the spread option into the Black Scholes framework.

The payoff of a spread option is shown in Figure 4.

```math
C = max[F_1 - F_2 - X, 0]
```

```math
P = max[X - (F_1 - F_2), 0]
```

Where

| Symbol | Meaning |
|--------|----------------------------------------------------|
| F_1 | **Price of Asset 1**, The prices of the first asset.  |
| F_2 | **Price of Asset 2**. The price of the second asset.  |


**Figure 4.** Spread Option Payoff.

This can be algebraically manipulated as shown in Figure 5.

```math
C = max \biggl[\frac{F_1}{F_2+X}-1,0 \biggr](F_2 + X)
```



```math
P = max \biggl[1-\frac{F_1}{F_2+X},0 \biggr](F_2 + X)
```

**Figure 5.** - Spread Option Payoff, Manipulated.

This allows Kirk’s approximation to model the distribution of the spread as the ratio of the price of asset 1 over the price of asset 2 plus the strike price. This ratio can then be converted into a formula very similar to the Generalized Black Scholes formulas. In fact, this is the Black Scholes formula shown above with the addition of a (F_2 + X) term (see Figure 6).

*Ratio of prices*

```math
F = \frac{F_1}{F_2 + X}
```

The ratio implies that the option is profitable to exercise (*in the money*) whenever the ratio of prices (F in the formula above) is greater than 1. This occurs the cost of the finished product (F_1) exceeds total cost of the raw materials (F_2) and the conversion cost (X). This requires a modification to the Call/Put Price formulas and to the D_1 formula. Because the option is in the money when F>1, the "strike" price used in inner square brackets of the Call/Put Price formulas and the D1 formula is set to 1.

*Spread Option Call Price*

```math
C = (F_2 + X)\biggl[Fe^{(b-r)T} N(D_1) - e^{-rT} N(D_2)\biggr]
```

*Spread Option Put Price*

```math
P = (F_2 + X)\biggl[e^{-rT} N(-D_2) - Fe^{(b-r)T} N(-D_1)\biggr]
```



```math
D_1 = \frac{ln(F) + (b+\frac{V^2}{2})T}{V*\sqrt{T}}
```



```math
D_2 = D_1 - V\sqrt{T}
```

**Figure 6.** Kirk's Approximation Ratio.

The key complexity is determining the appropriate volatility that needs to be used in the equation. The “approximation” which defines Kirk’s approximation is the assumption that the price of asset 2 plus the strike price (F_2 + X) is log-normally distributed, although only F_2 is. That assumption makes it possible to estimate the volatility needed for the modified Black Scholes style equation (see Figure 7).

```math
V = \sqrt{ V_1^{2}+ \biggl[V_2\frac{F_2}{F_2+X}\biggr]^2 - 2\rho V_1 V_2 \frac{F_2}{F_2+X} }
```

|    Symbol    |    Meaning    |
|--------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
|    V   |    **Volatility**. The Kirk's approximation volatility that will be placed into the formula shown in Figure 6    |
|    V1    |    **Volatility of Asset 1**. The volatility of the first asset.    |
|    V2    |    **Volatility of Asset 2**. The volatility of the second asset   |
|    ρ    |    **Correlation**. The correlation between price of asset 1 and the price of asset 2.    |

**Figure 7.** Kirk's Approximation (Volatility).

A second complexity is that the prices of two assets (F1 and F2) have to be in the same units. For example, in a heat rate option, the option represents the ability to convert fuel (natural gas) into electricity. The price of the first asset, electricity, might be quoted in US dollars per megawatt-hour or USD/MWH. However, the price of the second asset might be quoted in USD/MMBTU. To use the approximation, it is necessary to convert the price of the second asset into the units of the first asset (See *Example 1 - a Heat Rate Option*). This conversion rate will typically be specified as part of the contract.

Example: A 10 MMBTU/MWH heat rate call option

* F1 = price of electricity = USD 35/MWH
* F2* = price of natural gas = USD 3.40/MMBTU; *This is not the price to plug into the model!*
* V1 = volatility of electricity forward prices = 35%
* V2 = volatility of natural gas forward price = 35%
* Rho = correlation between electricity and natural gas forward prices = 90%
* VOM = variable operation and maintenance cost (the conversion cost) = USD 3/MWH

Before being placed into a spread option model, the price of natural gas would need to be converted into the correct units.
* F2 = Heat Rate * Fuel Cost = (10 MMBTU/MWH)(USD 3.40/MMBTU) = USD 34/MWH

The strike price would be set equal to the conversion cost
* X = VOM costs = USD 3/MWH

**Example 1.** A Heat Rate Call Option.

The correlation matters a lot for the value. When the two prices move together, the spread between them changes little, and the option is worth less (see Chart 3).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/spread-dark.svg">
  <img src="docs/spread-light.svg" alt="Line chart of the value of the heat rate call option against the correlation. It falls from 8.08 at a correlation of -100% to 5.52 at 0% and 1.27 at 90%, and is close to 0 at 100%.">
</picture>

**Chart 3.** Value of the Option in Example 1. `kirks_76()` with T = 1 and r = 5%, which the example does not specify.

Another important consideration (not discussed in this write-up) is that volatility and correlation need to be matched to the tenor of the underlying assets. This means that it is necessary to measure the volatility of forward prices rather than spot prices. It may also be necessary to match the volatility and correlation to the correct month. For example, power prices in August may behave very differently than power prices in October or May in certain regions.

Like any model, spread options are subject to the "garbage in = garbage out" problem. However, the relative complexity of modeling commodity prices (the typical underlying for spread options) makes calibrating inputs a key part of the model.


### American Options
American options differ from European options because they can be exercised at any time. If there is a possibility that it will be more profitable to exercise the option than sell it, an American option will have more value than a corresponding European option. Early exercise typically occurs only when an option is *in the money*. If an option is out of the money, there is usually no reason to exercise early - it would be better to sell the option (in the case of a put option, to sell the option and the underlying asset).

The decision of whether to exercise early is primarily a question of interest rates and carrying costs. Carrying costs, or *cost of carry*, is a term that means an intermediate cash flows that is the result of holding an asset. For example, dividends on stocks are a positive cost of carry (owning the asset gives the owner a cash flow). A commodity might have a negative cost of carry. For example, a commodity that requires its owner to pay for storage would cause the owner of the physical commodity to pay cash to hold the asset. (**Note:** Commodity options are typically written on forwards or futures which have zero cost of carry instead of the actual underlying commodity). Cost of carry is cash flow that affects the owner of the underlying commodity and not the owner of the option. For example, when a stock pays a dividend, the owner of a call option does not receive the dividend - just the owner of the stock. For the perspective for the owner of a call option on a stock, the cost of carry will be the interest received from holding cash (r) less any dividends paid to owners of the stock (q).

Since an option has some value (the *extrinsic value*) that would be given up by exercising the option, exercising an option prior to maturity is a trade off between the option's extrinsic value (the remaining optionality) and the relative benefit of holding cash (time value of money) versus the benefit of holding the asset (carrying costs).

The early exercise feature of **American equity put options** may have value when:
* The cost of carry on the asset is low - preferably zero or negative.
* Interest rates are high
* The option is in the money

The early exercise feature of **American equity call options** may have value when:
* The cost of carry on the asset is positive
* Interest rates are low or negative
* The option is in the money

With commodities, things are a slightly different. There is typically no cost of carry since the underlying is a forward or a futures contract. It does not cost any money to enter an at-the-money commodity forward, swap, or futures contract. Also, these contracts don't have any intermediate cash flows. As a result, the primary benefit of early exercise is to get cash immediately (exercising an in-the-money option) rather than cash in the future. In high interest rate environments, the money received immediately from immediate execution may exceed the extrinsic value of the contract. This is due to strike price not being present valued in immediate execution (it is specified in the contract and a fixed number) but the payoff of a European option is discounted (forward price - strike price).

The overall result is that early exercise is fairly uncommon for most commodity options. Typically, it only occurs when interest rates are high. Generally, interest rates have to be higher than 15%-20% for American commodity options to differ substantially in value from European options with the same terms.

The early exercise feature of **American commodity options** has value when:
* Interest rates are high
* Volatility is low (this makes selling the option less of a good option)
* The option is in the money

Chart 4 shows the effect on a stock put. When the price of the underlying is low enough, the American put is worth exactly what exercising it pays. The European put is worth less than that, because its owner has to wait for the money.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/early-exercise-dark.svg">
  <img src="docs/early-exercise-light.svg" alt="Line chart of the value of an American and a European put with a strike of 100 against the price of the underlying. Below a price of about 76, the American put equals the value of exercising it. At a price of 60 it is worth 40, and the European put 35. The difference gets smaller as the price rises: 4.62 and 4.43 at a price of 110.">
</picture>

**Chart 4.** Early Exercise of an American Put. `american()` and `black_scholes()` with X = 100, T = 1, r = 5%, q = 0 and V = 25%.

There is no exact closed-form solution for American options. However, there are many approximations that are reasonably close to prices produced by open-form solutions (like binomial tree models). Two models are shown below, both created by Bjerksund and Stensland. The first was produced in 1993 and the second in 2002. The second model is a refinement of the first model, adding more complexity, in exchange for better accuracy.

#### Put-Call Transformation
Because a put is the right to exchange the underlying for the strike, and a call the right to exchange the strike for the underlying, it is possible to use a call valuation formula to calculate the value of a put option.

```math
P(S,X,T,r,b,V) = C(X,S,T,r-b,-b,V)
```

This gives the value of the put, but not its Greeks: the delta of the call on the right is the sensitivity to X, not to S.

#### Bjerksund Stensland 1993 (BS1993)
There is no closed form solution for American options, and there are multiple people who have developed closed-form approximations to value American options. This is one such approximation. It is included as a secondary test on the BS2002 calculation, and replaces it for very low volatilities, where the terms of BS2002 get too large to calculate. This function uses a numerical approximation to estimate the value of an American option. It does this by estimating an early exercise boundary and analytically estimating the probability of hitting that boundary. This uses the same inputs as a Generalized Black Scholes model:

```
    FS = Forward or spot price (abbreviated FS in code, F in formulas below)
    X = Strike Price
    T = time to expiration
    r = risk free rate
    b = cost of carry
    V = volatility
```

_Intermediate Calculations_. To be consistent with the Bjerksund Stensland paper, this write-up uses similar notation. Please note that both a capital B (B_0 and B_Infinity), a lower case b, and the Greek symbol Beta are all being used. B_0 and B_infinity represent that optimal exercise boundaries in edge cases (for call options where T=0 and T=infinity respectively), lower case b is the cost of carry (passed in as an input), and Beta is an intermediate calculations.

```math
\begin{array}{lcl} \beta & = & (0.5 - \frac{b}{V^2}) + \sqrt{(\frac{b}{V^2} - 0.5)^2 + 2 \frac{r}{V^2}} \\
B_\infty & = & \frac{\beta}{\beta-1} X \\
B_0 & = & max\biggl[X, (\frac{r}{r-b}) X\biggr] \\
h_1 & = & min\biggl[0, -(b T + 2 V \sqrt{T}) \frac{B_0}{B_\infty-B_0}\biggr] \end{array}
```

_Calculate the Early Exercise Boundary (i)_. The lower case i represents the early exercise boundary. Alpha is an intermediate calculation.

```math
\begin{array}{lcl} i & = & B_0 + (B_\infty-B_0)(1 - e^{h_1} ) \\
\alpha & = & (i-X) i^{-\beta} \end{array}
```

Check for immediate exercise.

```math
Value = F - X \text{ if } F >= i
```

If no immediate exercise, approximate the early exercise price.

```math
\begin{array}{lcl} Value & = & \alpha * F^\beta \\
& - & \alpha * \phi(F,T,\beta,i,i,r,b,V) \\
& + & \phi(F,T,1,i,i,r,b,V) \\
& - & \phi(F,T,1,X,i,r,b,V) \\
& - & X * \phi(F,T,0,i,i,r,b,V) \\
& + & X * \phi(F,T,0,X,i,r,b,V) \end{array}
```

_Compare to European Value_.
Due to the approximation, it is sometime possible to get a value slightly smaller than the European value. If so, set the value equal to the European value estimated using Generalized Black Scholes.

```math
Value_{BS1993} = Max \biggl[ Value, Value_{GBS} \biggr]
```

#### Bjerksund Stensland 2002 (BS2002)
Source: https://www.researchgate.net/publication/228801918

This refines the 1993 model by dividing the time to expiration into two periods, each with its own early exercise boundary. It has the same inputs:

```
    FS = Forward or spot price (abbreviated FS in code, F in formulas below)
    X = Strike Price
    T = time to expiration
    r = risk free rate
    b = cost of carry
    V = volatility
```

_Intermediate Calculations_. Beta, B_0 and B_infinity are the same as in the 1993 model. The first period ends at t_1, the second at expiration.

```math
\begin{array}{lcl} t_1 & = & \frac{\sqrt{5}-1}{2} T \\
t_2 & = & T \\
h_1 & = & -(b t_1 + 2 V \sqrt{t_1}) \frac{X^2}{(B_\infty-B_0) B_0} \\
h_2 & = & -(b t_2 + 2 V \sqrt{t_2}) \frac{X^2}{(B_\infty-B_0) B_0} \end{array}
```

_Calculate the Early Exercise Boundaries (I_1 and I_2)_. I_2 applies during the first period, and I_1 during the second.

```math
\begin{array}{lcl} I_1 & = & B_0 + (B_\infty-B_0)(1 - e^{h_1}) \\
I_2 & = & B_0 + (B_\infty-B_0)(1 - e^{h_2}) \\
\alpha_1 & = & (I_1-X) I_1^{-\beta} \\
\alpha_2 & = & (I_2-X) I_2^{-\beta} \end{array}
```

Check for immediate exercise.

```math
Value = F - X \text{ if } F \geq I_2
```

If no immediate exercise, approximate the early exercise price. The functions Phi and Psi are described below.

```math
\begin{array}{lcl} Value & = & \alpha_2 F^\beta \\
& - & \alpha_2 \phi(F,t_1,\beta,I_2,I_2,r,b,V) \\
& + & \phi(F,t_1,1,I_2,I_2,r,b,V) \\
& - & \phi(F,t_1,1,I_1,I_2,r,b,V) \\
& - & X \phi(F,t_1,0,I_2,I_2,r,b,V) \\
& + & X \phi(F,t_1,0,I_1,I_2,r,b,V) \\
& + & \alpha_1 \phi(F,t_1,\beta,I_1,I_2,r,b,V) \\
& - & \alpha_1 \psi(F,t_2,\beta,I_1,I_2,I_1,t_1,r,b,V) \\
& + & \psi(F,t_2,1,I_1,I_2,I_1,t_1,r,b,V) \\
& - & \psi(F,t_2,1,X,I_2,I_1,t_1,r,b,V) \\
& - & X \psi(F,t_2,0,I_1,I_2,I_1,t_1,r,b,V) \\
& + & X \psi(F,t_2,0,X,I_2,I_1,t_1,r,b,V) \end{array}
```

_Compare to European Value_. As in the 1993 model, the result is at least the European value.

```math
Value_{BS2002} = Max \biggl[ Value, Value_{GBS} \biggr]
```

#### Psi
Psi is an intermediate calculation used by the Bjerksund Stensland 2002 approximation.

```math
\psi(F, t_2, \gamma, H, I_2, I_1, t_1, r, b, V)
```

_Intermediate calculations_.
The Psi function has a large number of intermediate calculations. For clarity, these are loosely organized into groups with each group used to simplify the next set of intermediate calculations.

```math
\begin{array}{lcl} A_1 & = & V \sqrt{t_1} \\
A_2 & = & V \sqrt{t_2} \\
B_1 & = & \biggl[ b+(\gamma-0.5) V^2 \biggr] t_1 \\
B_2 & = & \biggl[ b+(\gamma-0.5) V^2 \biggr] t_2 \end{array}
```

More Intermediate calculations

```math
\begin{array}{lcl} d_1 & = & \frac{ln(\frac{F}{I_1}) + B_1}{A_1} \\
d_2 & = & \frac{ln(\frac{I_2^2}{F I_1}) + B_1}{A_1} \\
d_3 & = & \frac{ln(\frac{F}{I_1}) - B_1}{A_1} \\
d_4 & = & \frac{ln(\frac{I_2^2}{F I_1}) - B_1}{A_1} \\
e_1 & = & \frac{ln(\frac{F}{H}) + B_2}{A_2} \\
e_2 & = & \frac{ln(\frac{I_2^2}{F H}) + B_2}{A_2} \\
e_3 & = & \frac{ln(\frac{I_1^2}{F H}) + B_2}{A_2} \\
e_4 & = & \frac{ln(\frac{F I_1^2}{H I_2^2}) + B_2}{A_2} \end{array}
```

Even More Intermediate calculations

```math
\begin{array}{lcl} \tau & = & \sqrt{\frac{t_1}{t_2}} \\
\lambda & = & -r+\gamma b+\frac{\gamma}{2} (\gamma-1) V^2 \\
\kappa & = & \frac{2b}{V^2} +(2 \gamma - 1) \end{array}
```

_The calculation of Psi_.
This is the actual calculation of the Psi function. In the function below, M() represents the cumulative bivariate normal distribution (described a couple of paragraphs below this section). The abbreviation M() is used instead of CBND() in this section to make the equation a bit more readable and to match the naming convention used in Haug's book "The Complete Guide to Option Pricing Formulas".

```math
\begin{array}{lcl} \psi & = & e^{\lambda t_2} F^\gamma \biggl[ M(-d_1, -e_1, \tau) \\
& - & \left(\frac{I_2}{F}\right)^\kappa M(-d_2, -e_2, \tau) \\
& - & \left(\frac{I_1}{F}\right)^\kappa M(-d_3, -e_3, -\tau) \\
& + & \left(\frac{I_1}{I_2}\right)^\kappa M(-d_4, -e_4, -\tau) \biggr] \end{array}
```

#### Phi
Phi is an intermediate calculation used by both the Bjerksund Stensland 1993 and 2002 approximations. Many of the parameters are the same as the GBS model.

```math
\phi(F, T, \gamma, h, I, r, b, V)
```

```
    FS = Forward or spot price (abbreviated FS in code, F in formulas below).
    T = time to expiration.
    gamma = exponent of the price: 0, 1 or beta
    h = price that is compared to F, either the strike or a trigger price
    I = trigger price (as calculated in either the BS1993 or BS2002 formulas)
    r = risk free rate.
    b = cost of carry.
    V = volatility.
```

Internally, the `Phi()` function is implemented as follows:

```math
d_1 = -\frac{ln(\frac{F}{h}) + \biggl[b+(\gamma-0.5) V^2 \biggr] T}{V \sqrt{T}}
```



```math
d_2 = d_1 - 2 \frac{ln(I/F)}{V \sqrt{T}}
```



```math
\lambda = -r+\gamma b+0.5 \gamma (\gamma-1) V^2
```



```math
\kappa = \frac{2b}{V^2}+(2\gamma-1)
```



```math
\phi = e^{\lambda T} F^{\gamma} \biggl[ N(d_1)-\left(\frac{I}{F}\right)^{\kappa} N(d_2) \biggr]
```

##### Normal Cumulative Density Function (N)
This is the normal cumulative density function. It can be found described in a variety of statistical textbooks and/or Wikipedia. It is part of SciPy and imported using the `from scipy.special import ndtr` command.

Example:

```math
N(d_1)
```

#### Cumulative bivariate normal distribution (CBND)
The bivariate normal density function (BNDF) is given below (see Figure 8):

```math
BNDF(x, y) = \frac{1}{2 \pi \sqrt{1-p^2}} exp \biggl[-\frac{x^2-2pxy+y^2}{2(1-p^2)}\biggr]
```

**Figure 8.** Bivariate Normal Density Function (BNDF).

This can be integrated over x and y to calculate the joint probability that x < a and y < b. This is called the cumulative bivariate normal distribution (CBND; see Figure 9):

```math
CBND(a, b, p) = \frac{1}{2 \pi \sqrt{1-p^2}} \int_{-\infty}^{a} \int_{-\infty}^{b} exp \biggl[-\frac{x^2-2pxy+y^2}{2(1-p^2)}\biggr] d_x d_y
```

**Figure 9.** Cumulative Bivariate Normal Distribution (CBND).

Where
* x = the first variable
* y = the second variable
* a = upper bound for first variable
* b = upper bound for second variable
* p = correlation between first and second variables

There is no closed-form solution for this equation. It can be written as an integral over one variable (Drezner and Wesolowsky, 1990), which `optlib` calculates with Gauss-Legendre quadrature:

```math
CBND(a, b, p) = N(a) N(b) + \frac{1}{2 \pi} \int_{0}^{\arcsin p} e^{-\frac{a^2 + b^2 - 2ab \sin z}{2 \cos^2 z}} dz
```

The Bjerksund Stensland 2002 model only needs p = τ and p = -τ. Since t_1 is a fixed part of t_2, τ is the same for all options, so the quadrature uses the same 14 values of z. The exponent is a sum of two products, of (a² + b²) and of ab with a factor that only depends on z. For many options, this is a multiplication of two matrices.

## Limitations
These functions have been tested for accuracy within an allowable range of inputs (see "Model Input" section below). However, general modeling advice applies to the use of the model. These models depend on a number of assumptions. In plain English, these models assume that the distribution of future prices can be described by variables like implied volatility. To get good results from the model, the model should only be used with reliable inputs.

The following limitations are also in effect:

1. The Asian Option approximation shouldn't be used for Asian options that are into the Asian option calculation period. It overstates the value at high volatility, see [Accuracy](#accuracy).
2. The American and American76 approximations break down when `r` < -20%. The limits are set wider in this example for testing purposes, but production code should probably limit interest rates to values between -20% and 100%. In practice, negative interest rates should be extremely rare.
3. `kirks_76()` returns NaN for the Greeks. Use `kirks_76_greeks()` to get them. They are the Greeks of the approximation, which gets less precise as the strike gets larger compared to the price of asset 2.
4. These models assume a constant volatility term structure. This has no effect on European options. However, options that are likely to be exercise early (certain American options) and Asian options may be more affected.
5. The Greeks of American options are finite differences of the price approximation, so they share its errors. These are largest close to the price where early exercise becomes optimal.

## Model Inputs
This section describes the function calls an inputs needed to call this model:

These functions encapsulate the most commonly encountered option pricing formulas. These function primarily figure out the cost-of-carry term (b) and then call the generic version of the function. All of these functions return the premium and the Greeks.

#### Public Functions in the Library

Pricing Formulas
1. `black_scholes(option_type, fs, x, t, r, v)`
2. `merton(option_type, fs, x, t, r, q, v)`
3. `black_76(option_type, fs, x, t, r, v)`
4. `garman_kohlhagen(option_type, fs, x, t, r, rf, v)`
5. `asian_76(option_type, fs, x, t, t_a, r, v)`
6. `kirks_76(option_type, f1, f2, x, t, r, v1, v2, corr)`
7. `kirks_76_greeks(option_type, f1, f2, x, t, r, v1, v2, corr)`
8. `american(option_type, fs, x, t, r, q, v)`
9. `american_76(option_type, fs, x, t, r, v)`

Implied Volatility Formulas

10. `euro_implied_vol(option_type, fs, x, t, r, q, cp)`
11. `euro_implied_vol_76(option_type, fs, x, t, r, cp)`
12. `amer_implied_vol(option_type, fs, x, t, r, q, cp)`
13. `amer_implied_vol_76(option_type, fs, x, t, r, cp)`

#### Inputs used by all models
| **Parameter** | **Description**                                              |
| ------------- | ------------------------------------------------------------ |
| `option_type` | **Put/Call Indicator** Single character, `"c"` indicates a call; `"p"` a put |
| `fs`          | **Price of Underlying** `fs` is generically used, but for specific models, the following abbreviations may be used: F = Forward Price, S = Spot Price) |
| `x`           | **Strike Price**                                             |
| `t`           | **Time to Maturity** This is in years (1.0 = 1 year, 0.5 = six months, etc) |
| `r`           | **Risk Free Interest Rate** Interest rates (0.10 = 10% interest rate) |
| `v`           | **Implied Volatility** Annualized implied volatility (1 = 100% annual volatility, 0.34 = 34% annual volatility) |

#### Inputs used by some models
| **Parameter** | **Description**                                                                                                                                      |
|---------------|------------------------------------------------------------------------------------------------------------------------------------------------------|
| `b`           | **Cost of Carry** This is only found in internal implementations, but is identical to the cost of carry (`b`) term commonly found in academic option pricing literature |
| `q`           | **Continuous Dividend** Used in Merton and American models; Internally, this is converted into cost of carry, `b`, with formula `b = r - q`          |
| `rf`          | **Foreign Interest Rate** Only used GK model; this functions similarly to `q`                                                                        |
| `t_a`           | **Asian Start** Used for Asian options; This is the time that starts the averaging period (`t_a`=0 means that averaging starts immediately). As `t_a` approaches `t`, the Asian value should become very close to the Black76 Value |
| `cp`           | **Option Price** Used in the implied vol calculations; This is the price of the call or put observed in the market |


#### Arrays
Every input can be a number or an array, a list or a pandas column. With arrays, the functions calculate one option per row, which is much faster than a loop:

```python
import numpy as np
from optlib.gbs import american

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

| Model                               | 4 threads | 1 thread |
|-------------------------------------|-----------|----------|
| European options with Greeks        | 0.06 s    | 0.09 s   |
| Implied volatility, European options | 0.4 s    | 0.5 s    |
| American options with Greeks        | 7 s       | 16 s     |
| Implied volatility, American options | 5 s      | 10 s     |

Arrays with more than 65,536 rows use several threads (American options with Greeks from about 7,000 rows). Set `optlib.gbs.MAX_THREADS = 1` to use one, for example if your program already runs several calculations at the same time.

**Rows that fail.** If a row has an invalid input, or no implied volatility, its results are NaN. The other rows are not affected. The `logging` module reports it, with the logger `optlib.gbs`:

* `WARNING`: one message per call, which counts the rows by reason. Python prints it by default.
  ```
  american: 2 of 1,000,000 rows failed, their results are NaN: 2 with an invalid Time (T)
  ```
* `DEBUG`: one message for each of these rows, with its number, input and valid range.

To hide the warnings, use `logging.getLogger("optlib.gbs").setLevel(logging.ERROR)`.

If all inputs are numbers, the functions return numbers, and raise `GBS_InputError` or `GBS_CalculationError` instead.

#### Outputs
Except for `kirks_76_greeks()`, all of the option pricing functions return six results. The first one is the value of the option, the others are the Greeks which measure the sensitivity of the option to changes in inputs. The Greeks are used primarily for risk-management purposes.

| **Output** | **Description**                                                                                                   |
|------------|-------------------------------------------------------------------------------------------------------------------|
| [0]        | **Value**                                                                                                         |
| [1]        | **Delta**  Sensitivity of Value to changes in price                                                               |
| [2]        | **Gamma** Sensitivity of Delta to changes in price                                                                |
| [3]        | **Theta** Change of Value as time passes (annualized). To get a daily Theta, divide by 365 |
| [4]        | **Vega** Sensitivity of Value to changes in Volatility                                                            |
| [5]        | **Rho** Sensitivity of Value to changes in risk-free rates. The dividend yield or foreign rate stays the same |

`kirks_76_greeks()` returns a named tuple instead, because a spread option depends on two prices and two volatilities:

| **Output**         | **Description**                                                                       |
|--------------------|---------------------------------------------------------------------------------------|
| `value`            | **Value**, the same as `kirks_76()`                                                   |
| `delta_f1`         | **Delta** Sensitivity of Value to changes in the price of asset 1                     |
| `delta_f2`         | **Delta** Sensitivity of Value to changes in the price of asset 2                     |
| `gamma_f1`         | **Gamma** Sensitivity of `delta_f1` to changes in the price of asset 1                |
| `gamma_f2`         | **Gamma** Sensitivity of `delta_f2` to changes in the price of asset 2                |
| `gamma_cross`      | **Cross Gamma** Sensitivity of each Delta to changes in the price of the other asset  |
| `theta`            | **Theta** Change of Value as time passes (annualized)                                 |
| `vega_v1`          | **Vega** Sensitivity of Value to changes in the volatility of asset 1                 |
| `vega_v2`          | **Vega** Sensitivity of Value to changes in the volatility of asset 2                 |
| `rho`              | **Rho** Sensitivity of Value to changes in risk-free rates                            |
| `corr_sensitivity` | **Correlation Sensitivity** Sensitivity of Value to changes in the correlation        |

For example, `kirks_76_greeks("c", 100, 90, 5, 1, 0.05, 0.3, 0.25, 0.6).delta_f2` is -0.507. A price of asset 2 that is 1 higher lowers the value by about 0.51.

The implied volatility functions return a single value (the implied volatility).

#### Acceptable Range for inputs
All of the inputs are bounded. While many of these functions will work with inputs outside of these bounds, they haven't been tested and are generally believed to be uncommon. The pricer will raise an exception if an out-of-bounds input is used, or return NaN for that row of an array (see [Arrays](#arrays)). If that was a valid input, the code below will need to be modified to allow wider inputs and the testing section updated to test that the models work under the widened inputs.

## Bibliography

**European options**
* Black, F. and Scholes, M. (1973). "The Pricing of Options and Corporate Liabilities". *Journal of Political Economy*, 81(3), 637-654. Used in `black_scholes()`.
* Merton, R. C. (1973). "Theory of Rational Option Pricing". *Bell Journal of Economics and Management Science*, 4(1), 141-183. Used in `merton()`.
* Black, F. (1976). "The Pricing of Commodity Contracts". *Journal of Financial Economics*, 3, 167-179. Used in `black_76()`.
* Garman, M. B. and Kohlhagen, S. W. (1983). "Foreign Currency Option Values". *Journal of International Money and Finance*, 2, 231-237. Used in `garman_kohlhagen()`.

**Asian and spread options**
* Turnbull, S. M. and Wakeman, L. M. (1991). "A Quick Algorithm for Pricing European Average Options". *Journal of Financial and Quantitative Analysis*, 26(3), 377-389. `asian_76()` uses a simpler variant that matches only the mean and variance of the average price.
* Kirk, E. (1995). "Correlation in the Energy Markets". In *Managing Energy Price Risk*, Risk Publications, 71-78. Used in `kirks_76()`.

**American options**
* Bjerksund, P. and Stensland, G. (1993). "Closed-Form Approximation of American Options". *Scandinavian Journal of Management*, 9, S87-S99.
* Bjerksund, P. and Stensland, G. (2002). ["Closed Form Valuation of American Options"](https://www.researchgate.net/publication/228801918). Working paper, NHH. Used in `american()` and `american_76()`.
* Drezner, Z. and Wesolowsky, G. O. (1990). ["On the Computation of the Bivariate Normal Integral"](https://doi.org/10.1080/00949659008811236). *Journal of Statistical Computation and Simulation*, 35, 101-107. Used for the cumulative bivariate normal distribution.

**Implied volatility**
* Brenner, M. and Subrahmanyam, M. G. (1988). "A Simple Formula to Compute the Implied Standard Deviation". *Financial Analysts Journal*, 44, 80-83. Used to start the search for options at the money.
* Corrado, C. J. and Miller, T. W. (1996). "A Note on a Simple, Accurate Formula to Compute Implied Standard Deviations". *Journal of Banking & Finance*, 20, 595-603. Extends the formula to other options.
* Feinstein, S. (1988). "A Source of Unbiased Implied Volatility Forecasts". Working Paper 88-9, Federal Reserve Bank of Atlanta. Derives the same formula independently.

**Books**
* Haug, E. G. (2007). *The Complete Guide to Option Pricing Formulas*, 2nd edition. McGraw-Hill. Source of the parameter order.
* Edwards, D. W. *Energy Trading and Investing*, *Risk Management in Trading* and *Energy Investing Demystified*. Describe some of the models in this library.
