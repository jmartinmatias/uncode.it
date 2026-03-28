---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: Err probability
---

# Uncertainty — L0 Planning Primitive

## Primitive
The gap between what is known and what must be assumed to plan; the fundamental condition of all planning because the future is always partially unknown.

## Role
Uncertainty is not a planning failure — it is the reason planning exists. If the future were known with certainty, planning would be mere scheduling. The planner's task is not to eliminate uncertainty (impossible) but to manage it: identify where it is greatest, make assumptions explicit, build contingencies, and create plans that remain valid across a range of outcomes. A plan that fails when any assumption is wrong is brittle. A plan that survives reasonable variation is robust.

## Properties
- **Irreducibility** — some uncertainty cannot be resolved before action must begin; waiting for certainty is often impossible
- **Asymmetry** — uncertainty about negative outcomes (risks) is usually more important than uncertainty about positive ones; losses compound more than gains
- **Knowable vs. unknowable** — some uncertainty can be reduced through analysis and research; some (Knightian uncertainty) cannot be quantified at all
- **Propagation** — uncertainty in early-stage estimates compounds through the plan; small errors in assumptions produce large errors in outcomes
- **Temporal structure** — uncertainty typically decreases as time passes and information accumulates; plans should be structured to take advantage of this

## Behavior
```
Given: a plan built on assumptions about the future
Apply: uncertainty mapping — identify which assumptions are most likely wrong, by how much, and with what consequence
Yield: a risk-adjusted plan with explicit contingencies for high-consequence uncertainties
```

## Interactions
- **assumption** — assumptions are the formal acknowledgment of uncertainty; they name what is not known but treated as true
- **risk** — risks are the portion of uncertainty with negative consequences if materialized
- **buffer** — explicit slack built to absorb uncertainty in duration and resource estimates
- **scenario-planning** — the technique that manages uncertainty by preparing for multiple possible futures
- **pre-mortem** — the technique that forces planners to imagine uncertainty materializing

## Failure Modes
- **False precision** — expressing uncertain estimates with decimal places to create an illusion of knowledge
- **Uncertainty hiding** — not acknowledging what is unknown, causing the plan to appear more solid than it is
- **Analysis paralysis** — refusing to commit because uncertainty has not been eliminated; uncertainty cannot be eliminated
- **Single point estimates** — planning with best-guess single numbers rather than ranges; disguises the true spread of outcomes
- **Uncertainty transfer** — pushing uncertainty downstream to executors without equipping them to handle it

## Composes Into
- **assumption-log** — the documented list of the plan's key assumptions about uncertain conditions
- **risk-register** — the documented list of risks arising from uncertainty
- **scenario-planning** — the technique of preparing for multiple possible futures
- **monte-carlo-simulation** — the technique that quantifies uncertainty by sampling distributions

## uncode.it Analog
**Err probability** — Uncertainty is the `Err` probability in the plan's execution path: not all inputs are knowable, and not all outcomes are predictable. Just as good code must handle `Err` variants gracefully rather than assuming `Ok`, good plans must handle uncertainty explicitly rather than assuming the best case. The `?` operator that propagates errors in Rust is the planning equivalent of acknowledging that uncertainty in any assumption can invalidate the whole plan.
