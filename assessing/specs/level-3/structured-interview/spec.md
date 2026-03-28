---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: apply
---

# Structured Interview — L3 Assessment Primitive

## Primitive
Standardized questions asked in the same order to all candidates; enables valid comparison.

## Role
The structured interview is the most validated improvement available to hiring practice. Meta-analytic research (Schmidt & Hunter, 1998) shows that structured interviews predict job performance roughly twice as well as unstructured ones. The mechanism is simple: structure reduces the influence of irrelevant factors (how much the interviewer liked the candidate, how fluent the candidate was in small talk) and increases the influence of relevant evidence. Every candidate is asked the same questions in the same order; every answer is scored against the same criteria; every assessment is aggregated by the same formula. Structure does not eliminate judgment — it channels judgment toward the evidence that actually predicts performance.

## Properties
- **Standardized questions** — all candidates receive identical questions in identical sequence
- **Behavioral or situational** — behavioral questions ask about past behavior; situational questions ask about hypothetical response
- **Criterion-anchored** — each question maps to a specific competency criterion
- **Scored against rubric** — answers are scored against defined behavioral anchors, not overall impression
- **Interviewer-trained** — structured interviews require trained interviewers; without training, structure erodes

## Behavior
```
Given: defined competency criteria and a candidate
Apply: ask the same questions in the same order; score each answer against defined rubric anchors; aggregate scores
Yield: a comparable, defensible evaluation of candidate capabilities against defined criteria
```

## Interactions
- **rubric** — rubrics define the scoring anchors for each question
- **calibration** — interviewers must be calibrated to apply rubrics consistently
- **bias** — structure significantly reduces interview bias by removing unstructured impression formation
- **competency-framework** — structured interviews are built from competency frameworks

## Failure Modes
- **Structure decay** — interviewers deviate from the structure in practice; structure exists on paper but not in execution
- **Coaching-vulnerable questions** — questions easily anticipated and prepared for lose discriminant validity
- **Rapport-structure tension** — interviewers sacrifice structure for comfort; introduces bias
- **Mechanical application** — structure so rigid it prevents the interviewer from following up on significant evidence

## Composes Into
- **hiring-assessment** — structured interviews are the core of valid hiring assessment
- **competency-framework** — competency frameworks define what structured interviews assess
- **scorecard** — structured interview scores aggregate into a hiring scorecard
- **bias-reduction** — structured interviewing is one of the highest-impact bias reduction techniques

## uncode.it Analog
**apply** (standardized) — A structured interview is `apply(assessment_function, candidate)` where the `assessment_function` is the same for all candidates — same questions, same rubric, same order. An unstructured interview is `apply(improvised_function, candidate)` — a different function for each candidate, making comparison invalid. Standardizing the function is what enables valid comparison: `compare(apply(f, candidate_A), apply(f, candidate_B))` is only meaningful if `f` is the same function.
