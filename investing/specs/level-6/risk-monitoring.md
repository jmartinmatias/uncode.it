---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: watchdog
---

# Risk Monitoring — L6 Investing Primitive

## Primitive
The ongoing system for tracking drawdown, concentration, correlation, and factor exposures across the portfolio; an early warning system that detects risk accumulation before it becomes permanent loss.

## Role
Risk monitoring is the portfolio's immune system. It continuously scans for warning signs: concentration growing too large, correlations spiking, factor exposures accumulating unintentionally, leverage ratios increasing. Risk monitoring does not prevent all bad outcomes — investing operates in an uncertain world — but it ensures that the investor is aware of the portfolio's current risk profile and can make deliberate decisions about risk rather than discovering it after a loss. The investor who is surprised by a drawdown has a risk monitoring failure.

## Properties
- **Real-time awareness** — risk monitoring operates continuously, not just at scheduled review points; large position moves and news events trigger immediate review
- **Multi-dimensional scope** — monitors drawdown, concentration, correlation, factor exposure, liquidity profile, leverage, and benchmark deviation simultaneously
- **Early warning orientation** — designed to detect risk accumulation before it manifests as loss; lagging indicators are insufficient
- **Threshold-based alerts** — defines acceptable ranges for each risk metric; alerts fire when thresholds are exceeded, prompting review and potential action
- **Stress testing** — periodically applies hypothetical stress scenarios (2008 financial crisis, 2020 pandemic, interest rate spikes) to assess portfolio vulnerability
- **Attribution integration** — risk monitoring feeds into performance attribution to distinguish whether losses came from systematic risk or idiosyncratic decisions

## Behavior
```
Given: a portfolio with positions, exposures, and defined risk thresholds
Apply: continuously calculate drawdown, concentration ratios, factor exposures, and correlation structure; alert when thresholds are exceeded
Yield: a continuously updated risk picture that enables proactive risk management rather than reactive loss management
```

## Interactions
- **drawdown** — the primary metric being monitored
- **risk** — the dimension being measured and managed
- **correlation** — key input to portfolio-level risk measurement
- **portfolio-management** — risk monitoring is a component of portfolio management
- **permanent-capital-loss-avoidance** — risk monitoring serves this philosophy

## Failure Modes
- **Metric narrow focus** — monitoring only one risk metric (e.g., volatility) while missing others (concentration, liquidity)
- **Threshold miscalibration** — setting thresholds so high that alerts fire only after significant damage has occurred
- **Model risk** — using risk models that don't capture the actual distribution of outcomes (normal distribution assumption for fat-tailed returns)
- **Alarm fatigue** — too many alerts that are routinely ignored; alert systems that cry wolf lose their value

## Composes Into
- **portfolio-management** — risk monitoring is the early-warning component
- **performance-attribution** — risk monitoring feeds attribution analysis
- **permanent-capital-loss-avoidance** — risk monitoring implements this philosophy operationally

## uncode.it Analog
**watchdog** — Risk monitoring is a `watchdog`: it continuously checks that the portfolio's risk metrics are within acceptable bounds and triggers alerts when they are not. Like a watchdog timer that fires if a system goes too long without a heartbeat, or a health check that alerts when a service exceeds resource thresholds, risk monitoring watches the portfolio's vital signs and fires when any breach acceptable limits.
