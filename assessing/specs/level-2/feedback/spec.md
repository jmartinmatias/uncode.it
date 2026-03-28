---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: tap
---

# Feedback — L2 Assessment Primitive

## Primitive
Specific information about the gap between current and desired performance.

## Role
Feedback is assessment in service of development. Where a rating tells the assessed person where they stand, feedback tells them what would change if they moved. This gap signal is the developmental core of assessment: specific, criterion-referenced information about what is working and what is not, delivered in a way that enables the recipient to act on it. The research on feedback effectiveness (Hattie, Timperley) shows that feedback is most powerful when it addresses the task level (what is done), the process level (how it is done), and the self-regulation level (how the learner monitors their own performance). Feedback that only addresses the self level ("you're talented") is the least effective; feedback that specifies the gap at task and process levels is the most effective.

## Properties
- **Gap-specific** — effective feedback specifies the distance between current and desired performance
- **Criterion-referenced** — feedback makes meaning only against defined criteria
- **Actionable** — feedback that the recipient cannot act on is not useful
- **Timely** — feedback loses effectiveness as time passes from the performance being evaluated
- **Specific** — vague feedback ("needs improvement") is less effective than specific feedback ("the argument structure needs a claim before evidence in each paragraph")

## Behavior
```
Given: observed performance and defined criteria
Apply: identify the gap between current and desired performance; specify it in observable, actionable terms
Yield: specific information the recipient can use to adjust their approach
```

## Interactions
- **evidence** — feedback must be evidence-based; impressionistic feedback lacks credibility and actionability
- **criterion** — feedback is criterion-referenced; the gap only makes sense against a defined criterion
- **assessment-for-learning** — the theoretical framework that places feedback at the center of learning
- **360-feedback** — multi-source feedback structure
- **developmental** — feedback is the core tool of developmental assessment patterns

## Failure Modes
- **Feedback without specificity** — "do better" without specifying what better looks like
- **Feedback as verdict** — delivering feedback as judgment without a forward-looking component
- **Feedback timing** — feedback delivered so late that the performance is no longer relevant
- **Feedback overload** — so many feedback points that none can be acted on
- **Defensive recipient** — feedback delivered without psychological safety; recipient cannot receive it

## Composes Into
- **360-feedback** — structured multi-source feedback
- **formative-vs-summative** — formative assessment is constituted by ongoing feedback loops
- **assessment-for-learning** — the framework that makes feedback the central mechanism
- **performance-management-system** — feedback systems are the developmental component of PM

## uncode.it Analog
**tap** (with gap signal) — Feedback is `tap` with a difference signal: it observes current performance (`tap`) and then computes the delta against the target (`gap = target - current`). A pure `tap` just shows what is there; feedback shows what is there and what is missing — the gap that constitutes actionable developmental information. Like a `tap`, feedback should not change the performance being observed; like a diff, it should make the distance to the target visible.
