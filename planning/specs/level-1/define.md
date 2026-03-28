---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: constant
---

# Define — L1 Planning Primitive

## Primitive
State a goal with enough precision that both achievement and non-achievement are unambiguous; the operation that transforms vague aspiration into plannable target.

## Role
Define is the first planning operation and the one most often skipped. Without a precisely defined goal, every subsequent operation — decomposing, estimating, scheduling — operates on a moving target. The planner who skips definition and jumps to action substitutes activity for direction. Define is hard because precise definition forces commitment and makes failure visible; vague goals can never be failed. The discipline of forcing precision before action is what separates planning from wishful thinking.

## Properties
- **Precision requirement** — the output of Define must pass the "two strangers test": two people with no shared context should independently agree on whether the goal has been achieved
- **Scope boundary** — Define includes scope exclusions; what is not included is as important as what is
- **Success criteria** — Define must produce testable success criteria; outcomes, not activities
- **Timeboxing** — Define includes a deadline or horizon; open-ended goals are not defined
- **Stakeholder alignment** — Define must produce agreement among all parties with authority over the goal; a definition only the planner agrees with is a wish

## Behavior
```
Given: a vague desired outcome ("improve customer satisfaction")
Apply: precision filter — specify what will be measured, by how much, by when, and using what method
Yield: a defined goal ("increase NPS from 32 to 45 by December 31, measured by quarterly survey")
```

## Interactions
- **goal** — Define operates on goals; its output is a well-formed goal atom
- **SMART-goals** — the technique that formalizes the Define operation as a checklist
- **OKRs** — a technique that structures Define by separating objective (aspiration) from key results (operationalization)
- **commit** — Define must precede Commit; you cannot commit to something undefined
- **decompose** — decomposition requires a defined goal to decompose from

## Failure Modes
- **Definition avoidance** — deliberately keeping goals vague to preserve flexibility (read: to avoid accountability)
- **Activity definition** — defining what will be done rather than what will be achieved; confuses output with outcome
- **Over-specification** — defining the solution within the goal definition, preventing better solutions from being found
- **Unilateral definition** — one party defines the goal without involving others who have authority over success criteria
- **Definition without measurement** — stating success criteria that cannot be measured in practice

## Composes Into
- **goal** — the output of Define is a well-formed goal atom
- **SMART-goals** — the technique that formalizes the Define operation
- **plan** — a plan can only be built on defined goals
- **OKRs** — objectives are the aspirational statement; key results are the product of Define applied to that aspiration

## uncode.it Analog
**constant** — Define creates a `constant`: it stabilizes the target. Just as defining a constant in code prevents a value from changing during execution, the Define operation in planning creates a stable reference point for all subsequent operations. A plan that repeatedly redefines its goal is code that changes its constants at runtime — guaranteed to produce unpredictable results.
