---
reviewed: 2026-03-28
level: L9
type: philosophy
uncode_analog: defensive-programming
---

# Risk-First — L9 Trading Primitive

## Primitive
The philosophical priority of capital preservation and survival over maximizing return; the recognition that without survival, compounding cannot occur and edge cannot be realized.

## Role
Risk-first is the philosophical inversion of the intuitive focus on profits. Most trading failures are not caused by failure to find edge — they are caused by failure to survive long enough for edge to compound. A strategy with 60% win rate and 2:1 win-loss ratio will still go broke if position sizing is wrong and a 10-trade losing streak (which happens) depletes capital past the point of recovery. Risk-first says: before you ask "how much can I make?", ask "how much can I lose?" And then: "if I lose that, can I survive?" Survival is the prerequisite for everything else.

## Properties
- **Asymmetric consequences** — gains are bounded by how much you can make; losses are bounded by how much you have; ruin is permanent
- **Compounding requires survival** — the power of compounding only manifests over long periods; any episode of ruin resets the clock permanently
- **Worst-case design** — risk-first means designing the strategy to survive the worst historical drawdown, not to maximize the expected return
- **Kelly criterion** — the mathematical formalization of risk-first: the optimal bet size that maximizes long-run wealth is less than the bet that maximizes expected return; the difference is the risk-of-ruin discount
- **Margin of safety** — always operate with less risk than the maximum allowed; the margin of safety protects against model errors and unexpected events

## Behavior
```
Given: a trading strategy with defined edge and capital
Apply: define maximum loss per trade, per day, and maximum drawdown before strategy review
       size positions well below the Kelly-optimal to provide margin for error
       maintain dry powder (undeployed capital) for stress periods
Yield: a strategy that survives adverse periods; capital is available to deploy when edge is high; compounding continues
```

## Interactions
- **capital** — risk-first is fundamentally about protecting capital; capital is the resource that makes all future trading possible
- **drawdown** — risk-first is operationalized through drawdown limits; maximum drawdown defines the strategy's survival boundary
- **risk-management** — risk-management is the operational implementation of the risk-first philosophy
- **edge** — risk-first is not risk-averse; it is the recognition that edge cannot compound without capital survival

## Failure Modes
- **Risk-first paralysis** — interpreting risk-first as never taking risk; risk-first does not mean no risk, it means defined and survived risk
- **False safety in diversification** — believing that diversification eliminates the need for risk limits; correlated losses in crises violate diversification assumptions
- **Asymmetry blindness** — focusing on expected return without recognizing the asymmetry of ruin; a 1% chance of losing everything is not equivalent to a 1% drag on returns
- **Survivorship confusion** — pointing to traders who "bet big and won" as evidence that risk-first is wrong; survivorship bias hides the many who bet big and were ruined

## Composes Into
- **risk-management** — the operational pattern that implements risk-first in daily practice
- **edge-or-exit** — risk-first and edge-or-exit are complementary; edge is why you trade; risk-first is how you survive long enough for edge to matter
- **process-over-outcome** — risk-first evaluates process by whether it is survivable, not by whether any individual outcome was large

## uncode.it Analog
**defensive-programming** — Risk-first is defensive programming for capital: it anticipates and explicitly handles the worst-case scenarios rather than assuming the happy path. Just as defensive programming validates inputs, handles error conditions, and never assumes the environment is cooperative, risk-first validates position sizes, handles drawdown conditions, and never assumes markets will be cooperative. The defensive programmer and the risk-first trader both know that the failure modes are more important to design for than the success cases.
