---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: scheduler
---

# Dollar-Cost Averaging — L3 Investing Primitive

## Primitive
Invest a fixed dollar amount at regular intervals regardless of current price; automatically purchases more shares when prices are low and fewer when prices are high, reducing average cost over time.

## Role
Dollar-cost averaging (DCA) is the investor's answer to the timing problem: since nobody reliably knows when prices are low or high, investing at fixed intervals captures the average price rather than attempting to buy only at the bottom. For most individual investors accumulating wealth through regular income (monthly salary, annual bonus), DCA is the natural and optimal strategy — invest a fixed amount each pay period, maintain the schedule through market cycles, and allow time to average out the variation. DCA converts the problem of market timing into the discipline of regular saving.

## Properties
- **Timing agnostic** — DCA does not require (or attempt) market timing; regular investment continues regardless of market conditions
- **Average cost advantage** — by investing fixed dollars rather than fixed shares, DCA automatically buys more shares when cheap and fewer when expensive; the mathematical result is an average cost below the arithmetic average price
- **Behavioral benefit** — the commitment to a fixed schedule overrides the impulse to stop investing after market declines (when DCA is most beneficial) or invest more after rallies (when DCA is least beneficial)
- **Income integration** — DCA integrates naturally with regular income; the discipline is to invest immediately rather than accumulating cash and making timing decisions
- **Lump-sum comparison** — in markets that trend upward over time, lump-sum investing outperforms DCA on average; DCA wins by reducing regret and smoothing the purchase cost in volatile markets
- **Opportunity cost** — cash waiting to be invested in a DCA schedule earns less than invested capital; for large lump sums, immediate investment is statistically optimal

## Behavior
```
Given: a fixed investment amount, a defined interval (weekly, monthly, quarterly), and a target asset
Apply: execute a buy of the fixed dollar amount on schedule regardless of current price
Yield: an accumulating position with an average cost that is automatically lower than the arithmetic average price over the period
```

## Interactions
- **buy** — DCA schedules regular buy operations regardless of price
- **reinvest** — reinvesting income on schedule is a form of DCA
- **time** — DCA requires time to capture the averaging benefit; single-period DCA provides no benefit
- **compounding** — DCA feeds compounding by maintaining the investment flow
- **behavioral-finance** — DCA is a behavioral tool as much as a financial one; it removes timing decisions

## Failure Modes
- **Schedule abandonment in downturns** — stopping the DCA schedule precisely when it is most beneficial (buying cheap shares)
- **Applying DCA to volatile individual stocks** — DCA works best with assets expected to appreciate over time; averaging into a declining business accelerates losses
- **False precision** — thinking DCA has "guaranteed" a good outcome by removing timing; it reduces timing risk but does not eliminate investment risk
- **Cash accumulation delay** — waiting to accumulate a "better" amount before starting; the cost of delay exceeds the cost of starting small

## Composes Into
- **index-investing** — systematic DCA into index funds is the canonical wealth-building strategy
- **dividend-income** — reinvesting dividends via DCA compounds the income stream
- **portfolio-management** — DCA is the operational implementation of the regular investment plan

## uncode.it Analog
**scheduler** — DCA is a `scheduler` that executes the `buy` operation on a fixed interval. Like a cron job or scheduled task that runs at a defined cadence regardless of external conditions, DCA removes the decision from each execution — the schedule runs, the buy executes, and the investor is protected from their own timing impulses.
