---
reviewed: 2026-03-28
level: L9
type: philosophy
uncode_analog: fast feedback loops over perfect initial specification
---

# Adaptability Over Accuracy — L9 Planning Primitive

## Primitive
A plan that can be revised quickly is more valuable than a plan that is more accurate; responsiveness beats precision; the ability to course-correct fast is worth more than the ability to predict correctly.

## Role
Adaptability over accuracy is the philosophy that reorders the planning optimization target. Traditional planning optimizes for accuracy: spend more time upfront to produce a more accurate plan. Adaptability over accuracy says: given that plans will be wrong, invest in the ability to respond quickly to being wrong rather than in the ability to be less wrong initially. This is not a counsel of carelessness — it is a recognition that in uncertain environments, the cost of plan deviation depends not on how wrong the initial plan was but on how fast the deviation was detected and corrected.

## Properties
- **Feedback speed** — adaptable systems get feedback faster; short planning cycles, continuous monitoring, frequent review
- **Correction cost** — adaptability reduces the cost of being wrong by shortening the time from error to correction
- **Modularity** — adaptable plans are modular; when one component changes, others do not need to; monolithic plans are brittle
- **Revision infrastructure** — adaptability requires investment in the infrastructure for revision: monitoring systems, decision rights, communication protocols
- **Flexibility value** — options and flexibility have economic value under uncertainty; plans that preserve optionality are more valuable than plans that foreclose it

## Behavior
```
Given: a choice between a more accurate but rigid plan and a less accurate but adaptive plan
Apply: adaptability assessment — estimate the cost of being wrong (how long until you discover it, how expensive to correct) versus the cost of initial imprecision
Yield: a planning investment decision that values revision speed alongside initial accuracy
```

## Interactions
- **plan-as-hypothesis** — adaptability over accuracy is the systemic commitment that makes plan-as-hypothesis workable
- **adaptive-planning** — the operationalization of adaptability over accuracy in planning practice
- **revise** — the Revise operation is the mechanism through which adaptability is exercised
- **monitor** — fast feedback requires good monitoring; adaptability depends on detecting deviation quickly
- **commitment-under-uncertainty** — adaptability over accuracy is the companion philosophy to commitment under uncertainty

## Failure Modes
- **False adaptability** — claiming adaptability but punishing revision; the culture contradicts the stated philosophy
- **Accuracy abandonment** — using "adaptability over accuracy" to justify sloppy, unthought-through plans; adaptability is not an excuse for carelessness
- **Revision without learning** — adapting the plan without learning why it was wrong; prevents improvement in future initial accuracy
- **Flexibility fetish** — preserving optionality to the point of never committing; too much flexibility prevents execution
- **Short-term adaptability, long-term rigidity** — adapting tactical plans frequently while strategic commitments are never revised; optimizes at the wrong level

## Composes Into
- **adaptive-planning** — adaptability over accuracy is the philosophical foundation of adaptive planning
- **continuous-planning** — continuous planning is the organizational expression of valuing adaptability
- **plan-as-hypothesis** — the two philosophies are paired; plan-as-hypothesis justifies revision, adaptability-over-accuracy values revision speed
- **beyond-budgeting** — beyond budgeting is the financial expression of adaptability over accuracy

## uncode.it Analog
**fast feedback loops over perfect initial specification** — Adaptability over accuracy is fast feedback loops: the value of knowing quickly that you are wrong exceeds the value of being more likely to be right initially. Just as TDD advocates writing tests before code not to produce perfect code initially but to create a fast feedback loop that catches errors early, adaptability over accuracy advocates short planning cycles not to produce perfect initial plans but to create a fast revision loop that catches plan errors early.
