---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: tap
---

# Signal — L0 Trading Primitive

## Primitive
Information that has statistically validated predictive value for future price movement; the atomic unit of trading edge.

## Role
Signal is what converts market observation into actionable trading decision. Without signal, all trading is noise. A signal is not merely any piece of information — it is information that has been validated to have predictive value, that is: the future price distribution is different depending on whether the signal is present. Signal degrades over time as more participants discover and trade it. Signal has a half-life that depends on how exclusive it is and how quickly markets adapt to it.

## Properties
- **Predictive validity** — must have demonstrated, statistically significant relationship with future price in out-of-sample testing
- **Decay** — signals weaken as more capital trades on them; a signal known to all is already priced in
- **Horizon specificity** — signals are predictive over a specific time horizon; using a daily signal for intraday trading is a category error
- **Noise ratio** — every signal contains noise; the signal-to-noise ratio determines how strongly to act on it
- **Independence** — multiple signals have diminishing returns if correlated; uncorrelated signals combine to improve prediction

## Behavior
```
Given: a market with observable price, volume, and derived data over a lookback period
Apply: compute signal value according to its formula; compare to historical distribution
Yield: signal reading (direction, magnitude, confidence) with defined predictive horizon
       — signal degrades if acted upon by too much capital simultaneously
```

## Interactions
- **price** — price is the primary input to most signals (moving averages, momentum, mean reversion)
- **volume** — volume-based signals add information about conviction behind price moves
- **edge** — a strategy's edge is the systematic exploitation of one or more signals
- **thesis** — a thesis is a signal elevated to a specific position-level belief
- **setup** — a setup is the market configuration in which a signal is most reliably predictive

## Failure Modes
- **Overfitting** — a signal that fits historical data precisely but has no genuine predictive power; noise mistaken for signal
- **Decay blindness** — continuing to trade a signal after too much capital has discovered it and arbitraged it away
- **False precision** — treating a signal reading of 0.73 as meaningfully different from 0.71; more significant figures than the underlying predictive power warrants
- **Horizon mismatch** — applying a signal validated on daily data to intraday decisions; the signal exists at a different time scale than the trade

## Composes Into
- **setup** — the specific market configuration where a signal fires reliably
- **thesis** — a signal elevated to a specific directional belief about a specific asset
- **research-pipeline** — the systematic process for identifying, validating, and monitoring signals
- **edge** — systematic exploitation of one or more validated signals

## uncode.it Analog
**tap** — Signal is the tap primitive of trading: it observes market data without (at small scale) changing it, extracting predictive information from the stream of prices and volumes. Like tap, signal degrades fundamentally when acted upon at scale — if everyone taps the same stream and acts on what they see, the price adjusts and the tap loses its value. Edge requires exclusive or underexploited taps.
