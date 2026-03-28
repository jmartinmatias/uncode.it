---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: result
---

# Return (Structure) — L2 Investing Primitive

## Primitive
The total gain from an investment: price appreciation plus income received over a defined holding period, expressed as a percentage of capital deployed.

## Role
Return as a structure is the output of the investment computation — the Ok(value) that results when the thesis works out. Unlike the atom (return as the concept of gain), the structure is the specific calculated outcome for a specific holding period: beginning capital, ending capital, income received, period held. Understanding return as a structure requires computing both components (appreciation and income), accounting for timing of cash flows, and comparing to the appropriate benchmark and risk.

## Properties
- **Holding period definition** — return is meaningless without a defined period; the holding period return is a specific calculation
- **Total return requirement** — return includes both price appreciation and income; ignoring either component distorts the picture
- **Annualization** — returns over different periods must be annualized (CAGR) for comparison
- **After-cost measurement** — transaction costs, management fees, and taxes must be deducted; gross return is not the investor's return
- **Benchmark relativity** — absolute return must be compared to benchmark return at comparable risk to determine whether value was added
- **Geometric compounding** — the correct way to aggregate returns across periods is geometric (multiplicative), not arithmetic (additive); arithmetic average return overstates actual wealth growth

## Behavior
```
Given: beginning capital, ending capital, income received during period, fees paid, taxes incurred
Apply: total return = (ending capital - beginning capital + net income) / beginning capital
Yield: holding period total return, annualized if period differs from one year, net of all costs
```

## Interactions
- **compounding** — return compounds over time; the compounding structure amplifies return rates
- **benchmark** — return is evaluated relative to benchmark return
- **capital** — return is calculated on deployed capital; uninvested capital earns lower returns
- **tax-efficiency** — after-tax return is the only return that matters; tax treatment is part of the return structure
- **performance-attribution** — return is decomposed into its sources by attribution analysis

## Failure Modes
- **Partial return calculation** — including only price appreciation without dividends; common in informal reporting
- **Arithmetic averaging** — averaging returns across years arithmetically overstates compound growth
- **Survivorship bias** — reporting returns on current holdings without including positions that were closed at a loss
- **Currency blindness** — international investments require currency return accounting; ignoring FX return distorts the picture

## Composes Into
- **benchmark** — return is compared to benchmark to measure relative performance
- **performance-attribution** — return is decomposed into components for attribution
- **compound** — return structures compound over successive periods
- **reporting-system** — return is the primary output the reporting system produces

## uncode.it Analog
**result Ok** — Return as a structure is `result Ok(value)`: the successful outcome of the investment computation, carrying the specific economic gain. Like `Ok(value)` in a Result type, it contains the actual computed value (the gain) and signals that the investment process executed successfully. The structure is meaningful only when paired with the `Err` case (the loss scenario) that it is always implicitly compared against.
