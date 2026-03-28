---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: select
---

# Judgment — L0 Assessment Primitive

## Primitive
The interpretive act of translating evidence into a conclusion about quality or fit.

## Role
Judgment is the distinctly human act at the center of assessment. Evidence does not speak for itself; someone must look at it and decide what it means. Judgment is the operation that converts a set of observations into an evaluation — this meets the standard; this does not; this is a strength; this is a gap. Judgment is irreducible: you can structure it, calibrate it, constrain it, and document it, but you cannot eliminate it. Even in fully automated assessments, a human being made the judgment about what the algorithm should optimize for. Judgment is where all the risk in assessment lives.

## Properties
- **Interpretive** — judgment interprets evidence; it is not the evidence itself
- **Choosy** — judgment selects among possible conclusions; it cannot output all conclusions simultaneously
- **Contextual** — the same evidence warrants different judgments in different contexts
- **Biasable** — judgment is susceptible to systematic distortion in ways that measurement is not
- **Accountable** — a well-formed judgment can be explained and defended with reference to evidence and criteria
- **Revisable** — in well-designed systems, judgments can be challenged and revised if new evidence is produced

## Behavior
```
Given: a body of evidence, a criterion, and a standard
Apply: interpret the evidence against the criterion; select the conclusion that best fits the evidence
Yield: a classified result (meets/does not meet standard) with a stated rationale
```

## Interactions
- **evidence** — judgment interprets evidence; judgment without evidence is pure opinion
- **bias** — bias systematically distorts judgment; calibration corrects for it
- **criterion** — judgment applies against a specific criterion
- **assessment-report** — judgment is documented in the report
- **appeal** — judgment is contestable when evidence is disputed or criteria were misapplied

## Failure Modes
- **Evidenceless judgment** — conclusion rendered without examining relevant evidence
- **Halo/horn effect** — a single strong impression (positive or negative) contaminates all criteria
- **Leniency/harshness bias** — systematic tendency to rate higher or lower than the evidence warrants
- **Proximity error** — recency effects cause recent evidence to dominate earlier evidence
- **Attribution error** — external circumstances attributed to internal character or capability

## Composes Into
- **score** — judgment translated into a rating or category
- **assessment-report** — judgment documented with evidence and rationale
- **decision** — judgment converted into action (hire/not hire, pass/fail, promote/hold)
- **appeal** — the challenge mechanism for disputed judgments

## uncode.it Analog
**select** — Judgment is `select` applied to a space of possible conclusions: given the evidence, which conclusion does the evidence best support? Just as `select` picks one value from a set based on a predicate, judgment picks one interpretation from a range of possibilities based on criteria and evidence. Both can be wrong. `select` can have a wrong predicate; judgment can have a wrong criterion, biased evidence evaluation, or distorted interpretation. In both cases, the operation itself is correct in form — it's the inputs that fail.
