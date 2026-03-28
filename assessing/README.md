# unassess.it — Universal Assessment Primitive Library

unassess.it is a universal library of assessment primitives. Assessment is the discipline of rendering judgment about quality, capability, risk, or fit — and every assessment, from a hiring interview to an organizational health survey, is composed from the same universal primitives.

This is not an assessment methodology. It is a knowledge system.

## What unassess.it is

Every assessment ever conducted is a composition of a small set of universal primitives. Performance reviews, hiring decisions, learning certifications, risk registers, product launches, organizational health surveys — different contexts, different stakes, different instruments — but the same underlying operations: criteria defining what matters, evidence recording what occurred, judgment translating evidence into conclusions, and outcomes making those conclusions consequential.

unassess.it names and specifies those primitives precisely. Each one has a definition, properties, failure modes, and a set of things it composes into. Together, 85 primitives at 10 levels describe the complete space of assessment reasoning.

## The fundamental claim

All assessment is composition of universal primitives. A rubric is a structured `guard` — graduated conditions through which evidence must pass. Aggregating weighted criteria is `reduce` over a collection of criterion scores. Calibrating assessors is `map` over a population of evaluators to normalize their `compare` functions. An assessment report is `result` — Ok or Err with reasons, evidence, and rationale. Validity is the `identity` check: does this instrument actually measure what it claims to?

The foundational tension: assessment must be efficient enough to be used and rigorous enough to be valid. Most assessment failures come from sacrificing validity for speed — from unstructured interviews that feel informative but predict nothing, from annual reviews based on year-old memory, from credentials substituted for demonstrated capability. The primitives reveal this failure pattern at each level.

## Level structure

| Level | Type | Count | Description |
|-------|------|-------|-------------|
| L0 | Atoms | 12 | Irreducible fundamentals. Nothing in assessment exists without these. |
| L1 | Operations | 13 | What assessors DO. The verbs of assessment practice. |
| L2 | Structures | 10 | The artifacts and tools that organize assessment. |
| L3 | Techniques | 10 | Systematic methods with known validity and reliability properties. |
| L4 | Assessment Patterns | 8 | Design choices that define assessment architecture. |
| L5 | Assessment Types | 7 | Named, fully specified assessment contexts with distinct purposes. |
| L6 | Assessment Systems | 7 | How assessment is organized and deployed at organizational scale. |
| L7 | Theoretical Frameworks | 7 | The scientific and philosophical foundations of principled assessment. |
| L8 | Evolution Patterns | 6 | How assessment practice changes in response to evidence and context. |
| L9 | Philosophies | 5 | The meta-level. Why assessment exists and what makes it good. |

**Total: 85 primitives.**

## Relationship to uncode.it

unassess.it and uncode.it are **analogous in structure but independent in content**. They share an architecture — levels, specs, cross-references — but operate on different ontological domains. One maps computation; the other maps assessment.

The analogy is genuine, not decorative. Both domains involve:
- Atoms that are irreducible (criterion / guard; evidence / tap; validity / identity)
- Operations that transform (observe / tap; score / map; aggregate / reduce)
- Emergent structures with properties their parts lack (rubric / structured guard; scorecard / reduce with visible accumulator)
- Failure modes that are terminal (bias / systematic Err; invalid assessment / wrong type)
- Philosophies that ask why any of it matters

Every assessment primitive carries an `uncode_analog` field pointing to its closest uncode.it counterpart. This cross-reference reveals that evaluative and computational reasoning share deep structural logic: both are about defining conditions, gathering evidence, applying transformations, and producing defensible results.

## The cross-reference system

Each spec contains:

```
## uncode.it Analog
**{primitive name}** — {explanation of the structural parallel}
```

Some analogies are direct: `criterion → guard`, `evidence → tap`, `validity → identity`, `reliability → memoize`. Others are revealing: bias as systematic `Err` in the `compare` function; calibration as `map` over assessors to normalize their `compare` functions; the annual performance review as a `result` whose quality depends entirely on what happened upstream in the evidence pipeline.

## How to use this library

**Load a level:** Start at L0 for foundational understanding of what assessment is built from. Start at L3 for technique reference. Start at L7 for theoretical orientation. Start at L9 when the question is why any of this matters.

**Invoke a primitive:** Each spec defines exact inputs, transformations, and outputs in a `Behavior` block. Use this to reason about what a primitive does in a specific assessment context.

**Compose up:** Every spec lists what it composes into. Follow the chain from atom to philosophy to understand how a single criterion becomes an organizational assessment system.

**Diagnose failures:** The failure modes in each spec are the most practically valuable content. Most assessment failures are recognizable — evidenceless judgment, calibration-skipping, criterion drift, post-hoc standard-setting — and this library names them precisely so they can be recognized and corrected.

**Cross-reference:** Use the uncode.it analog to import a computational concept into assessment reasoning — or to discover what an assessment primitive reveals about computation.

## For practitioners

The library is a reference, not a recipe. A practitioner who has mastered the L0 atoms will design assessments differently — with more precision about what they are doing and why — than one who only knows L3 techniques. The atoms do not go away when you use techniques; they are what the techniques are made of.

The most important diagnostic question an assessment practitioner can ask: at what level is this problem? Is the assessment failing because the criteria are wrong (L0)? Because the scoring operation is uncalibrated (L1)? Because the rubric levels are vague (L2)? Because the wrong technique is being used (L3)? Because the assessment pattern doesn't fit the purpose (L4)?

## For LLMs

The library provides a vocabulary for reasoning about assessment problems with precision. When analyzing an assessment design: which L0 atoms are present or absent? Which L1 operations are being skipped? Which L3 techniques are being used, and do their validity properties match the decision stakes? Which L4 patterns are in play, and is the pattern right for the purpose?

The uncode.it analogs are particularly useful for LLM reasoning: they translate assessment concepts into computational structures that enable more precise analysis. An assessment that skips calibration is deploying `map` with a non-normalized function over a population — the mathematical structure of the error makes it more legible.

## The predictive validity test

Assessment without predictive validity is not assessment — it is organized guesswork. Every assessment, at every level, is ultimately tested by whether its outputs predict what they claim to predict. A hiring assessment that doesn't predict job performance has failed, regardless of how structured, calibrated, and documented it was. A learning assessment that doesn't detect genuine knowledge acquisition has failed. A risk assessment that doesn't identify risks that materialize has failed.

This test is harsh. It means that most assessment practice — unstructured interviews, annual review ratings, credential-based screening — has failed by this standard. The library is a map toward the practices that pass it.
