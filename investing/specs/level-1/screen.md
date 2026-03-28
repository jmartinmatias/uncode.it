---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: filter
---

# Screen — L1 Investing Primitive

## Primitive
Filter the investable universe of assets to a manageable candidate set by applying quantitative or qualitative criteria; the first pass that enables deeper analysis on a tractable subset.

## Role
There are thousands of investable securities; no investor can analyze all of them deeply. Screening is the operation that reduces the universe to a candidate set worth deeper investigation. A good screen preserves the best opportunities while efficiently eliminating clearly inappropriate assets. A bad screen eliminates great opportunities through overly narrow criteria or retains clearly inappropriate assets through overly loose ones. Screens are hypotheses about what correlates with quality and value, not filters for certainty.

## Properties
- **Hypothesis expression** — a screen encodes a belief about what characteristics correlate with investment quality: low P/E, high ROE, growing dividends, strong balance sheet
- **False negative risk** — overly strict screens eliminate good investments; the best opportunity often looks odd on standard screens
- **False positive tolerance** — screens are expected to produce candidates that don't survive deeper analysis; a 20% pass rate through full due diligence is fine
- **Quantitative vs. qualitative** — quantitative screens use financial ratios; qualitative screens use business characteristics; best screens combine both
- **Universe definition** — the starting universe matters; screening only large-cap US stocks misses global opportunities
- **Dynamic nature** — criteria that worked in one market regime may not work in another; screens should be periodically re-evaluated

## Behavior
```
Given: a defined investable universe (all public equities, bonds, REITs, etc.)
Apply: a set of filter criteria (minimum ROE, maximum debt/equity, minimum dividend growth, etc.)
Yield: a candidate list of assets that pass initial criteria and warrant deeper analysis
```

## Interactions
- **analyze** — screen produces candidates; analyze applies deep work to each candidate
- **fundamental-analysis** — the technique used to define meaningful screen criteria
- **factor-investing** — systematic screening based on factor exposures (value, quality, momentum)
- **research-process** — screen is the first stage of the research process
- **circle-of-competence** — screens should include competence criteria; only generate candidates in understood domains

## Failure Modes
- **Value trap generation** — screens for cheap assets without quality criteria surface deteriorating businesses
- **Mechanical reliance** — treating screen output as investment recommendations rather than starting points for analysis
- **Backtest overfitting** — designing screens that would have worked in the historical period they were optimized on; forward performance often disappoints
- **Universe blindness** — missing an entire asset class or geography because it was never added to the starting universe

## Composes Into
- **research-process** — screening is the first stage; analysis follows
- **factor-investing** — systematic screening by factor exposures
- **fundamental-analysis** — screens identify candidates for fundamental analysis
- **due-diligence** — screen candidates that pass initial review enter due diligence

## uncode.it Analog
**filter** — Screen is `filter` applied to the asset universe: it takes the collection of all investable assets and returns only those that satisfy the screening predicate. Like `filter(universe, criteria)` that returns a subset, screen reduces the investable universe to a tractable candidate list. Unlike a sell operation's filter (which removes from a portfolio), screen filters to include in the candidate set.
