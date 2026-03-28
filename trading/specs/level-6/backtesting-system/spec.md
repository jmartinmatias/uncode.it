---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: test
---

# Backtesting-System — L6 Trading Primitive

## Primitive
Historical simulation of strategy performance on past data; the primary tool for strategy validation before deploying real capital.

## Role
The backtesting system is the laboratory of systematic trading. Before a strategy is run with real money, it is simulated on historical data to estimate its expected performance. Backtesting answers: what would this strategy have returned? what were the drawdowns? how did it perform across different market regimes? A backtesting system is only as useful as its assumptions are realistic — and realistic backtesting requires careful modeling of transaction costs, slippage, data availability, and the risk of overfitting to historical data.

## Properties
- **Historical fidelity** — the simulation must accurately represent the conditions that existed at each historical moment, including data that was actually available at that time (no look-ahead bias)
- **Transaction cost modeling** — slippage, commissions, and market impact must be modeled; without them, backtest results are systematically optimistic
- **Out-of-sample testing** — a portion of historical data is held out during strategy development and only used for final validation; tests generalization rather than in-sample fit
- **Walk-forward analysis** — the strategy is periodically re-optimized and re-validated on rolling windows; tests robustness to parameter change
- **Statistical significance testing** — the backtest must produce statistically significant results (sufficient trade count, low p-value); eye-balling returns is not validation

## Behavior
```
Given: historical price, volume, and fundamental data; a defined strategy with explicit rules
Apply: simulate strategy execution day by day (or bar by bar) using only data available at each point
       record all simulated trades with realistic transaction costs
Yield: simulated P&L series; risk metrics (Sharpe, drawdown, win rate); statistical significance measures
       — compare in-sample to out-of-sample performance; large degradation suggests overfitting
```

## Interactions
- **signal** — the strategy's signals are the primary inputs to the backtesting simulation
- **systematic** — systematic strategies are precisely defined enough to be accurately backtested
- **performance-attribution** — backtesting produces the data for performance attribution analysis
- **research-pipeline** — backtesting is the validation stage of the research pipeline

## Failure Modes
- **Look-ahead bias** — using data in the backtest that would not have been available at the time of the simulated trade; all backtests must use point-in-time data
- **Overfitting** — parameters selected by optimizing backtest performance; the strategy fits the historical data but not future data
- **Transaction cost neglect** — backtesting on theoretical prices without realistic spread, impact, and commissions; results are unfeasible in practice
- **Survivorship bias** — backtesting on the current universe of assets without accounting for assets that no longer exist (went bankrupt, were delisted); inflates results

## Composes Into
- **research-pipeline** — backtesting is the validation stage; it determines which signals proceed to live testing
- **systematic** — systematic strategies require backtesting infrastructure; the two are inseparable
- **performance-attribution** — backtested performance is compared to live performance to diagnose implementation shortfall

## uncode.it Analog
**test** — The backtesting system is the test infrastructure for trading strategies: it provides a controlled environment for running the strategy against historical data, verifying that it behaves as specified and produces the expected outputs (returns, risk metrics). Just as a test suite runs a program against known inputs and verifies outputs before deployment, a backtesting system runs a strategy against historical data and verifies performance before live deployment. All the caveats about tests not guaranteeing production behavior apply equally.
