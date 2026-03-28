---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: loop
---

# Compounding — L0 Investing Primitive

## Primitive
The mechanism by which returns earned on capital become capital that earns further returns; the exponential growth function that makes time the investor's greatest asset.

## Role
Compounding is the single most important concept in investing. It is why Buffett's wealth is almost entirely post-age-65: the exponential curve is flat in the early decades and explosive in the later ones. It is why every interruption of the compounding process — selling in a panic, withdrawing income, paying unnecessary taxes, incurring excessive fees — costs exponentially more than it appears to cost at the moment. The investor's job is simple and hard: identify quality compounding machines (great businesses) and then do not interrupt the compounding.

## Properties
- **Exponential growth** — wealth = P × (1 + r)^n; linear inputs (time, rate) produce exponential outputs (wealth)
- **Back-loading** — the largest gains occur in the final periods; the investor who holds for 30 years earns more in the last ten than in the first twenty
- **Interruption cost** — every interruption (sale, withdrawal, tax event) resets the base; the cost compounds forward
- **Rate sensitivity** — small differences in annual return rate compound to enormous wealth differences over decades (10% vs 12% over 30 years: 17x vs 30x)
- **Universality** — compounding applies to earnings, dividends, interest, rents; any income reinvested becomes capital that earns further income
- **Negative compounding** — losses also compound; a 50% loss requires a 100% gain to recover; debt interest compounds against the borrower

## Behavior
```
Given: initial capital P earning return rate r, with all returns reinvested each period
Apply: at each period, add r × current_capital to current_capital
Yield: after n periods: P × (1+r)^n; grows without bound as n increases
```

## Interactions
- **time** — compounding operates along the time dimension; the two are inseparable
- **reinvest** — the operation that keeps the compounding loop active; withdrawing breaks it
- **return** — the rate at which capital grows each period; the input to the compounding function
- **tax-efficiency** — taxes interrupt compounding by reducing the base; deferral preserves it
- **hold** — the operation required to allow compounding to continue; selling breaks the loop

## Failure Modes
- **Impatience** — exiting early before the exponential growth phase; the investor who sells a 30-year compounder at year 10 forfeits the largest gains
- **Fee drag** — a 2% annual fee on a 10% gross return reduces 30-year wealth by approximately 40%; the fee compounds against the investor
- **Tax interruption** — realizing gains unnecessarily triggers tax that could have compounded; long-term deferral is a compound return booster
- **Compounding bad businesses** — a business with low returns on capital compounds its mediocrity; only businesses with high ROIC are worth holding for compounding's benefit

## Composes Into
- **compound** — the operation of actively allowing and protecting the compounding loop
- **reinvest** — the operational mechanism of compounding
- **long-term-thinking** — the philosophy that enables compounding to work
- **compounding** (L9) — the meta-philosophy that compounding is the entire game

## uncode.it Analog
**loop** — Compounding is a `loop` where the output of each iteration feeds back as input to the next: `capital = capital × (1 + r)` repeated indefinitely. Like a `loop` that accumulates state across iterations, compounding accumulates wealth across periods. The critical property shared with `loop`: interrupting it (via `break` or early exit) forfeits all future iterations, which is where the exponential value lives.
