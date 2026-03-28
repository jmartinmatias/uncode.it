---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: result Ok target
---

# Goal — L0 Planning Primitive

## Primitive
A desired future state defined precisely enough to know both when it has been reached and when it has not.

## Role
The goal is the organizing principle of all planning. Without a goal, there is no plan — only activity. Every other primitive in planning derives its meaning relative to the goal: actions are steps toward it, constraints limit which paths are valid, resources are what it consumes, and the horizon determines whether it is achievable. The quality of a goal determines the quality of everything derived from it.

## Properties
- **Precision** — the goal must be stated specifically enough that two different people would agree on whether it has been achieved; vagueness is not a goal, it is an aspiration
- **Testability** — a goal that cannot be confirmed as achieved or not achieved is not a goal; it is a direction
- **Boundedness** — goals must be scoped; an unbounded goal cannot be planned toward because the finish line keeps moving
- **Alignment** — goals must be consistent with each other and with the values of the planner; conflicting goals produce paralysis
- **Ownership** — a goal without a clear owner is a wish; ownership determines accountability

## Behavior
```
Given: a desired future state expressed in natural language
Apply: precision filter — does it specify what, by when, to what degree, and how you'll know?
Yield: a goal statement that is unambiguous, testable, and owned
```

## Interactions
- **constraint** — constraints bound the space of valid paths to the goal without changing the goal itself
- **horizon** — the horizon determines whether a goal is achievable within the planning window
- **priority** — when multiple goals compete for resources, priority determines which is pursued first
- **assumption** — every goal rests on assumptions about what is achievable; unstated assumptions are the most dangerous
- **action** — actions are the means; goals are the end; confusing them produces activity without progress

## Failure Modes
- **Vague goals** — "improve performance" is not a goal; "reduce API p99 latency from 800ms to 200ms by June 30" is
- **Outcome-activity confusion** — "hold weekly meetings" is not a goal; meetings are actions toward goals
- **Goalpost shifting** — redefining the goal after progress is made, so it can never be achieved
- **Goal proliferation** — too many goals fragments attention; when everything is a priority, nothing is
- **Proxy goal substitution** — optimizing for a measurable proxy (revenue) that drifts from the actual goal (customer value)

## Composes Into
- **plan** — the complete artifact organized around achieving one or more goals
- **OKRs** — the technique that structures goals as objectives with measurable key results
- **milestone** — checkpoints that confirm progress toward the goal
- **priority** — the ranking of goals when resources are insufficient for all

## uncode.it Analog
**result Ok target** — A goal is the `Ok` value in the `Result` type of a plan: the state you are trying to reach. Just as `Ok(value)` represents successful completion with a specific value, a goal represents the specific future state that counts as success. The `Err` variant — failure to reach goal — is always possible and must be handled.
