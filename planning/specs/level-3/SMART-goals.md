---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: type constraints on the goal atom
---

# SMART Goals — L3 Planning Primitive

## Primitive
A filter for goal precision: Specific, Measurable, Achievable, Relevant, Time-bound — five criteria that together ensure a goal is plannable rather than merely aspirational.

## Role
SMART is the most widely used operationalization of the Define operation. It provides a checklist that catches the most common ways goals fail to be plannable: vagueness (not Specific), subjectivity (not Measurable), impossibility (not Achievable), irrelevance (not Relevant), and openness (not Time-bound). A goal that passes all five criteria is not necessarily a good goal, but a goal that fails any criterion will almost certainly produce planning failures downstream.

## Properties
- **Specific** — the goal must state precisely what will be achieved; who, what, where, when, why
- **Measurable** — the goal must include a quantity or quality standard that allows verification; if it cannot be measured, it cannot be managed
- **Achievable** — the goal must be within the realm of possibility given available resources and constraints; stretch is fine, fantasy is not
- **Relevant** — the goal must align with broader objectives; a goal that is SMART but irrelevant is a well-specified distraction
- **Time-bound** — the goal must have a deadline or horizon; open-ended goals are never completed

## Behavior
```
Given: a goal statement in draft form
Apply: five-criteria test — evaluate each SMART criterion; identify which fail
Yield: either a SMART-compliant goal or a specific list of criteria violations that must be resolved
```

## Interactions
- **define** — SMART is the checklist version of the Define operation
- **goal** — SMART criteria are constraints on the goal atom; a SMART goal is a well-formed goal
- **OKRs** — Key Results should be SMART; OKRs and SMART work at different levels (inspiration vs. measurement)
- **estimate** — SMART goals that are Measurable and Time-bound provide the reference points for estimation
- **monitor** — SMART goals produce metrics that are naturally monitored

## Failure Modes
- **SMART theater** — reformatting a vague goal to look SMART without actually making it more specific or measurable
- **Measurable but wrong** — making goals measurable with the wrong metric; hitting the metric while missing the intent
- **Achievable as ceiling** — interpreting "Achievable" as "comfortable"; SMART does not preclude ambitious targets
- **Relevant box-checking** — marking "Relevant" without genuinely checking whether this goal contributes to strategic priorities
- **Time-bound without resource** — goals that are time-bound but have no resources allocated; the deadline is arbitrary

## Composes Into
- **goal** — every SMART goal is a well-formed instance of the goal atom
- **OKRs** — SMART criteria apply specifically to the Key Results component of OKRs
- **define** — SMART formalizes the Define operation
- **project-plan** — project goals should pass the SMART filter

## uncode.it Analog
**type constraints on the goal atom** — SMART criteria are type constraints: they define the type system that a valid goal must satisfy. Just as a type system rejects values that fail type constraints at compile time, the SMART filter rejects goals that fail precision constraints before planning begins. A goal that is not Measurable is like a function that returns `Any` — technically valid, but useless for reasoning about correctness.
