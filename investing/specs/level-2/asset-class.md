---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: type
---

# Asset Class — L2 Investing Primitive

## Primitive
A category of investments sharing similar cash flow characteristics, risk profiles, and return drivers; the type system for organizing the investable universe.

## Role
Asset classes provide the first layer of portfolio organization: equities, fixed income, real estate, commodities, and alternatives each have distinct risk/return profiles, inflation sensitivities, and correlation structures. Strategic asset allocation — the decision about how to divide capital among asset classes — is the most important portfolio decision, explaining the majority of long-run return variation across portfolios. Before selecting individual securities, the investor must decide what types of assets to own.

## Properties
- **Return driver coherence** — assets within a class share similar fundamental return drivers: equity returns are driven by earnings growth and multiple expansion; bond returns by coupon and rate changes
- **Correlation structure** — within-class assets tend to be more correlated than cross-class assets; asset class allocation is the primary diversification tool
- **Risk profile** — each class has characteristic risk: equities have high volatility and positive long-run expected return; government bonds have low volatility and lower expected return
- **Liquidity profile** — publicly traded equity is highly liquid; private equity is illiquid; each class has characteristic liquidity
- **Inflation sensitivity** — equities and real assets are partially inflation-hedged; nominal bonds are inflation-exposed; class selection is a macro positioning decision
- **Historical return expectations** — long-run return data for each major asset class provides base rate expectations for planning

## Behavior
```
Given: the universe of investable assets
Apply: classify by shared return driver, risk profile, and correlation structure
Yield: distinct categories (equities, fixed income, real estate, commodities, alternatives) with characteristic properties
```

## Interactions
- **diversification** — diversifying across asset classes provides stronger diversification than within asset classes
- **allocation** — strategic allocation first decides asset class weights, then individual security selection
- **correlation** — cross-asset-class correlations are lower than within-class correlations in most environments
- **benchmark** — each asset class has a corresponding benchmark (S&P 500 for US equities, Bloomberg Aggregate for bonds)

## Failure Modes
- **Within-class pseudo-diversification** — believing a portfolio of 50 US growth stocks is well-diversified; they are all the same asset class with high internal correlation
- **Asset class definition drift** — treating high-yield bonds as fixed income when they behave more like equities; classification affects expected behavior
- **Historical return extrapolation** — assuming each asset class will produce its historical return in future periods; return expectations vary with valuation levels

## Composes Into
- **portfolio-construction** — strategic asset class weights are the first layer of portfolio design
- **modern-portfolio-theory** — MPT optimizes across asset classes using their historical return, risk, and correlation data
- **allocation** — the operation that distributes capital across asset classes

## uncode.it Analog
**type** — Asset class is the `type` system of investing: each asset class is a type with defined properties (return driver, risk profile, liquidity, inflation sensitivity), and assets are instances of their class. Just as a type system provides compile-time guarantees about how values behave, asset class membership provides expectations about how an investment will behave in different market environments.
