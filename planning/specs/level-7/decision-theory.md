---
reviewed: 2026-03-28
level: L7
type: framework
uncode_analog: expected value calculation with Bayesian updating
---

# Decision Theory — L7 Planning Primitive

## Primitive
The mathematical framework for rational choice under uncertainty: expected utility, Bayesian updating, and decision under risk; the foundation for quantitative planning decisions where outcomes are probabilistic.

## Role
Decision theory provides the mathematical foundation for planning under uncertainty. Every planning decision is made with incomplete information about future outcomes; decision theory provides the framework for making those decisions rationally. Expected utility theory says: choose the action that maximizes the probability-weighted sum of outcomes. Bayesian updating says: update your probability estimates as new information arrives. Together, they provide a normative standard against which planning decisions can be evaluated and a method for improving decision quality.

## Properties
- **Expected value** — the probability-weighted average of possible outcomes; the basic criterion for rational choice under uncertainty
- **Utility function** — decision-makers maximize expected utility, not expected value; utility captures risk preferences
- **Bayesian updating** — beliefs are probabilities; they are updated as evidence arrives according to Bayes' theorem
- **Decision tree** — the structure for mapping out sequential decisions and their probabilistic outcomes
- **Value of information** — the expected gain from acquiring additional information before a decision; determines when more analysis is worth the cost

## Behavior
```
Given: a planning decision with multiple options and uncertain outcomes
Apply: expected utility calculation — enumerate outcomes for each option, assign probabilities, calculate expected utility, choose maximum
Yield: a decision that is rational given stated probabilities and preferences, with explicit documentation of the reasoning
```

## Interactions
- **uncertainty** — decision theory is the formal framework for making decisions under uncertainty
- **risk** — decision theory quantifies the risk of each option through probability-weighted outcomes
- **estimate** — estimates provide the probability distributions that decision theory operates on
- **monte-carlo-simulation** — Monte Carlo simulation generates the probability distributions that decision theory requires
- **bounded-rationality** — the practical constraints on applying full decision theory; Simon's insight

## Failure Modes
- **Probability estimation failure** — garbage in, garbage out; poor probability estimates produce misleading expected values
- **Utility neglect** — calculating expected value without accounting for the planner's actual risk preferences; optimizes for the wrong criterion
- **Model certainty** — treating the decision model as perfectly specified; real decisions have model uncertainty in addition to outcome uncertainty
- **Omitted outcomes** — calculating expected value over a set of outcomes that is incomplete; missing black swans
- **Paralysis by analysis** — applying decision theory so thoroughly that decisions are never made; at some point, additional analysis has negative expected value

## Composes Into
- **bounded-rationality** — the practical constraint on applying decision theory
- **monte-carlo-simulation** — Monte Carlo provides the probability distributions for decision theory
- **scenario-planning** — scenarios provide the outcome space for expected value calculations
- **risk-register** — risk register entries include the probability and impact data that decision theory requires

## uncode.it Analog
**expected value calculation with Bayesian updating** — Decision theory is expected value with Bayesian updating: compute the expected value of each option given current probability estimates; as new evidence arrives, update probabilities using Bayes' theorem; recompute expected values. Just as a machine learning model updates its parameter estimates as new training data arrives, a Bayesian planner updates their probability estimates as new information arrives from plan execution.
