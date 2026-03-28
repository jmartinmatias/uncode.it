---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: Err
---

# Risk — L0 Investing Primitive

## Primitive
The probability and magnitude of permanent capital loss; distinct from volatility, which is temporary price fluctuation that does not destroy capital unless the investor reacts to it.

## Role
Risk is what the investor is paid to bear — but only permanent loss, not temporary volatility. This distinction is not semantic; it drives every other decision. An investor who defines risk as volatility will sell during drawdowns to "manage risk" and crystallize permanent losses from temporary dislocations. An investor who defines risk as permanent loss will hold quality assets through volatility, knowing that the business's cash-generating capacity has not been impaired. The correct definition of risk is the foundation of sound investing process.

## Properties
- **Permanence** — risk in the investing sense is irreversible; volatility is temporary, permanent loss is not
- **Severity weighting** — a 50% loss requires a 100% gain to recover; a 90% loss requires a 900% gain; severity has nonlinear consequences
- **Source diversity** — risk arises from business fundamentals, financial leverage, valuation error, concentration, liquidity, and investor behavior
- **Asymmetry** — downside is bounded at zero (you lose everything); upside is theoretically unbounded; risk management focuses on the bounded side
- **Uncertainty vs. known probability** — most investment risk is Knightian uncertainty (unmeasurable) not measurable probability
- **Interdependence** — correlations among assets spike in crises; what appeared diversified becomes concentrated at the moment risk materializes

## Behavior
```
Given: a capital allocation with exposure to various risk sources
Apply: stress scenarios across business deterioration, valuation compression, leverage amplification
Yield: probability-weighted expected loss, with special attention to tail scenarios that cause permanent impairment
```

## Interactions
- **margin-of-safety** — the primary tool for managing valuation risk; buffer against being wrong about value
- **diversification** — reduces concentration risk and idiosyncratic risk
- **capital** — risk destroys capital; capital preservation is the prerequisite for compounding
- **hedge** — partially offsets specific risk exposures without full exit
- **drawdown** — the measured manifestation of risk in the portfolio

## Failure Modes
- **Volatility conflation** — managing volatility rather than managing permanent loss; causes selling at the bottom
- **Model risk** — using a risk model (VaR, standard deviation) that does not capture the actual distribution of outcomes, especially tails
- **Correlation blindness** — assuming diversification across asset classes is stable; correlations converge to 1 in severe dislocations
- **Risk theater** — appearing to manage risk (many small positions, hedges, risk reports) without actually reducing the probability of permanent loss
- **Recency bias in risk assessment** — calibrating risk to recent volatility rather than structural probability of impairment

## Composes Into
- **margin-of-safety** — the buffer against valuation risk specifically
- **portfolio-construction** — the process of assembling assets to manage aggregate risk
- **risk-monitoring** — the ongoing system for tracking risk exposures
- **permanent-capital-loss-avoidance** — the philosophy built around this primitive

## uncode.it Analog
**Err** — Risk is the `Err` variant of the investment result: the path that leads to loss rather than gain. Like `Err`, it carries information about what went wrong and its severity. The investing insight is that `Err` values are weighted not just by probability but by magnitude — a 0.1% chance of total loss deserves more attention than a 30% chance of a 5% loss, because the former is unrecoverable.
