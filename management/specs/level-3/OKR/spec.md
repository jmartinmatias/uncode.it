---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: type_signature
---

# OKR — L3 Management Primitive

## Primitive
Objectives and Key Results — a goal-setting technique that decouples qualitative ambition (the Objective) from quantitative measurement (the Key Results), enabling high aspiration with honest accountability.

## Role
OKR (originated at Intel by Andy Grove, popularized by John Doerr) solves the problem of goals that are either too vague to evaluate (aspirational) or too narrow to inspire (purely metric-driven). The Objective captures the qualitative direction: "Become the most trusted payment platform in Europe." The Key Results capture measurable indicators that will show whether the objective was achieved: "Net Promoter Score > 65; fraud rate < 0.01%; uptime > 99.9%." The decoupling allows organizations to reach ambitiously while measuring honestly.

## Properties
- **Decoupled dimensions** — the objective can be aspirational because the key results carry the measurement burden
- **Timeboxed** — OKRs are set for a cycle (typically quarterly or annual); accountability is periodic
- **Graded** — key results are scored at cycle end; 0.7 is typically considered good; 1.0 means the result was not ambitious enough
- **Cascadable** — company OKRs cascade to team OKRs cascade to individual OKRs; alignment is structural
- **Aspirational by design** — OKRs should be set so that achieving all of them would mean the team exceeded what was comfortable

## Behavior
```
Given: a direction for a time period and a team with ownership of a domain
Apply: formulation of an inspiring qualitative objective + 3-5 measurable key results that indicate achievement
Yield: team knows what success looks like at two levels (aspirational and measurable); alignment across hierarchy; honest evaluation at cycle end
```

## Interactions
- **goal-framework** — OKR is the most widely used specific implementation of the goal-framework structure
- **direction** — the Objective carries the direction signal; it must connect to organizational direction or it drifts
- **planning-system** — OKR cycles typically drive the planning cadence
- **performance-review** — OKR achievement is often an input to performance review, though connecting them too tightly degrades honesty

## Failure Modes
- **OKR-compensation coupling** — connecting OKR scores directly to compensation creates sandbagging; people set easy key results
- **KR as output not outcome** — measuring activities ("ship 3 features") rather than outcomes ("increase activation by 20%")
- **Too many OKRs** — every team and individual has 10 objectives; prioritization is avoided rather than done
- **Cascade rigidity** — top-down cascade eliminates team autonomy; people optimize for the metric rather than the objective

## Composes Into
- **planning-system** — OKR cycles are the backbone of the planning system in many organizations
- **performance-management-system** — OKR achievement is typically an input to performance management (with caveats)
- **agile-management** — OKRs and agile sprints are complementary: OKRs define quarterly direction; sprints define weekly execution

## uncode.it Analog
**type signature** — An OKR is a type signature for organizational work: the Objective specifies what kind of value will be returned (the return type), and the Key Results specify the measurable constraints on that value (the type bounds). Just as a type signature defines what a function promises without specifying how it will deliver, an OKR defines what the team promises without specifying every implementation decision.
