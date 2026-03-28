---
reviewed: 2026-03-28
level: L8
type: evolution
uncode_analog: from batch processing to streaming with incremental delivery
---

# Waterfall to Agile — L8 Planning Primitive

## Primitive
The dominant methodological transition of the last 30 years: from fixed-scope sequential planning (define everything, then build everything, then test everything) to iterative adaptive planning (define a little, build a little, test a little, learn, repeat).

## Role
The waterfall-to-agile transition represents a paradigm shift in how planning relates to uncertainty. Waterfall treats planning as a problem to be solved upfront — define all requirements, create a complete design, build, test, deploy. This works when requirements are stable and the domain is well-understood. Agile treats planning as an ongoing adaptation to feedback — plan one iteration, execute, learn, replan. The transition was driven by the failure rate of large waterfall software projects when requirements were uncertain or changing, which is most of the time.

## Properties
- **Uncertainty handling** — waterfall treats uncertainty as a planning failure; agile treats uncertainty as the normal condition that planning must adapt to
- **Delivery cadence** — waterfall delivers once at the end; agile delivers continuously in small increments
- **Feedback loop** — waterfall feedback comes at the end (too late to affect most decisions); agile feedback comes after every iteration
- **Requirements stability assumption** — waterfall requires stable requirements; agile assumes requirements will evolve
- **Documentation emphasis** — waterfall documents extensively before building; agile documents just enough to enable execution

## Behavior
```
Given: a planning practice dominated by fixed-scope sequential planning
Apply: agile principles — short iterations, continuous delivery, working software over documentation, customer collaboration, responding to change
Yield: a planning practice that embraces change and delivers value continuously rather than in single large batches
```

## Interactions
- **adaptive-planning** — agile is the operationalization of adaptive planning in software development
- **rolling-wave** — rolling-wave planning is the scheduling technique native to the agile world
- **plan-as-hypothesis** — agile operationalizes plan-as-hypothesis at the sprint level
- **continuous-planning** — agile is the precursor to fully continuous planning
- **complexity-theory** — complexity theory provides the theoretical justification for agile's adaptive approach

## Failure Modes
- **False agility** — adopting agile ceremonies (standups, sprints) without adopting agile principles (responding to change, customer collaboration)
- **Waterfall agile** — running sprints but having fixed scope, fixed architecture, and infrequent delivery; waterfall with shorter phases
- **Agile-everywhere** — applying agile methods to work that is genuinely better-suited to sequential planning (regulatory compliance, infrastructure projects with known requirements)
- **Estimation abandonment** — using agile as an excuse not to estimate; organizations need forward planning even in agile environments
- **Planning abandonment** — "we're agile" as justification for no planning; agile requires more planning discipline, not less

## Composes Into
- **adaptive-planning** — agile is the most common instantiation of adaptive planning
- **continuous-planning** — agile is the foundation from which continuous planning evolves
- **planning-toolchain** — the agile movement drove the development of much of the modern planning toolchain
- **data-driven-planning** — agile practices produce the execution data that data-driven planning requires

## uncode.it Analog
**from batch processing to streaming with incremental delivery** — Waterfall is batch processing: accumulate all inputs, process everything, deliver output. Agile is streaming: process inputs incrementally, deliver partial results continuously, incorporate feedback. The performance and responsiveness properties are different. Just as streaming architectures outperform batch processing for low-latency, high-variability workloads, agile outperforms waterfall for high-uncertainty, rapidly-changing requirements.
