---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: timeout
---

# Time — L0 Trading Primitive

## Primitive
The fourth dimension of all trading; every price, position, order, and signal is time-indexed, and time itself creates opportunity through decay, expiration, and regime change.

## Role
Time is not merely a timestamp. In trading, time is an active dimension: it creates the difference between a profitable and unprofitable position, it determines whether an options contract has value, it defines the lookback window that makes a signal meaningful, and it eventually proves or disproves every thesis. A trade held for too long becomes a different trade. A strategy that works at one time horizon fails at another. Time is the dimension in which risk accumulates, edge compounds, and markets change character.

## Properties
- **Universality** — every trading primitive is time-indexed; there is no valid price, position, or signal without a time reference
- **Directionality** — time moves only forward; a loss at T=0 cannot be recovered by reversing time, only by subsequent profitable trades
- **Horizon specificity** — a strategy's validity depends on its time horizon; momentum works differently at 1 day vs. 12 months
- **Decay** — options theta, signal half-life, and competitive edge all decay with time in characteristic ways
- **Regime demarcation** — market regimes have durations; time eventually ends the regime that makes any strategy work

## Behavior
```
Given: a market with participants holding positions and orders
Apply: the passage of time, continuously
Yield: accumulated P&L changes, order expirations, options decay, regime shifts, and eventual validation or falsification of all theses
```

## Interactions
- **price** — all price observations are time-stamped; time creates the sequence that makes price movement meaningful
- **volatility** — volatility is measured over time; holding period determines which volatility measure is relevant
- **signal** — signals have half-lives; they are predictive over a specific time horizon and cease to be predictive beyond it
- **position** — positions accumulate carry costs and overnight risk over time; holding period determines total risk exposure
- **stop** — stops are often time-based as well as price-based; a thesis that has not played out within a defined period may warrant exit

## Failure Modes
- **Horizon confusion** — applying a signal designed for one time horizon to a different one; daily signals used for intraday trading
- **Infinite holding** — refusing to exit a losing position because "eventually it will come back"; ignoring time cost of capital
- **Lookback fixation** — treating a strategy's historical performance window as permanent rather than a sample from a changing regime
- **Time-zone blindness** — in global markets, ignoring that price action at different times of day has different character (open vs. close, US hours vs. Asia hours)

## Composes Into
- **signal** — time series of price and volume generate signals over defined lookback periods
- **volatility** — measured as dispersion of returns over a time window
- **backtesting-system** — uses historical time series to validate strategy behavior
- **regime** — time is the dimension in which market regimes are defined and measured

## uncode.it Analog
**timeout** — Time in trading is the timeout primitive: it imposes deadlines on everything. A stop-loss is a price timeout; a thesis review is a time timeout; options expiration is a contractual timeout. Just as timeout terminates a computation that exceeds its allowed duration, time terminates trading theses, signal validity windows, and eventually every market regime.
