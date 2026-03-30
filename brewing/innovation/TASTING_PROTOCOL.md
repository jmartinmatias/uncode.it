# Tasting Protocol — Brewing Innovation Algebra

**Version:** 1.0 — 2026-03-29
**Applies to:** All sensory evaluation sections in derivation logs

---

## 1. Purpose

Sensory data in derivation logs is only comparable across logs if it is collected consistently. This document defines the minimum protocol for all tasting sessions connected to the innovation program. Deviation from this protocol must be noted in the Operator Notes section of the log.

---

## 2. Panel Composition

| Session type | Minimum panelists | Recommended |
|---|---|---|
| Informal assessment (hypothesis → brewed) | 1 (brewer) | 3 |
| Comparison evaluation (two variants, same base) | 3 | 5 |
| Triangle test (terroir, substitute, dilute) | 5 | 8 |
| Confirmation (brewed → confirmed) | 3, at least 1 independent | 5 |

**Independent** means the taster did not brew the beer and does not know which sample is the experimental vs. control. At least one independent panelist is required for any assessment at the `assessed` or `confirmed` stage.

---

## 3. Blind Pour Procedure

1. Prepare samples in identical vessels (clear tulip glass, 60–80 mL pour).
2. Serve at identical temperature (8°C ± 1°C unless the experiment involves temperature as a variable — see unfold experiments).
3. Label glasses with random 3-digit codes from `/dev/urandom` or a dice roll. Do not use A/B, 1/2, or any label that implies position or preference.
4. The brewer who prepared the samples does not pour — have a non-tasting third party pour and record the key.
5. Reveal key only after all tasters have recorded scores.

---

## 4. Scoring Dimensions and Scale

Use the table defined in the log template. The scale is 1–5, where:

| Score | Meaning |
|---|---|
| 1 | Defective — a flaw that would cause the beer to be rejected in commercial context |
| 2 | Below target — detectable shortfall from the stated style or experimental target |
| 3 | On target — meets the target specification for this stage of development |
| 4 | Above target — exceeds the target specification; a positive departure |
| 5 | Exceptional — a result that changes what the target should be |

**Do not use half-points.** Integer scoring reduces inter-taster variation in what counts as a 3.5 vs. a 4.

---

## 5. Triangle Test Protocol

Triangle tests apply when the experiment involves small-magnitude differences (`terroir`, `dilute`, low-ratio `substitute`).

1. Present 3 glasses: 2 of one sample, 1 of the other (randomly assigned).
2. Ask: "Which glass is the odd one out?"
3. If correct, ask: "What is different about it?"
4. Record: correct/incorrect, and the description provided on correct identification.

**Significance threshold:**

| Panel size | Minimum correct for significance (p < 0.05) |
|---|---|
| 5 | 4/5 |
| 8 | 5/8 |
| 12 | 7/12 |
| 20 | 9/20 |

Source: ISO 4120:2021 triangle test significance table. If the triangle test fails to reach significance, the result is: "Panelists could not reliably distinguish samples." This is a valid and useful result — record it as such in the Hypothesis evaluation section.

---

## 6. Evaluation Timepoints

### Standard (Layer 1, product experiments)
| Timepoint | When | Notes |
|---|---|---|
| Day 0 | At packaging | Before any conditioning |
| Week 2 | 14 days post-packaging | After initial conditioning |
| Week 4 | 28 days post-packaging | Stable character reference |
| *Additional* | As required by hypothesis | Note in Parameters section |

### Extended (for `age` and `unfold` experiments)
| Timepoint | When | Notes |
|---|---|---|
| Month 1 | 30 days post-packaging | Early development |
| Month 3 | 90 days post-packaging | First major character change expected |
| Month 6 | 180 days | Mid-arc assessment |
| Month 12 | 365 days | Full-year reference |
| Month 18 | 545 days | Long-arc result |
| Final | At defined end of experiment | Record disposition |

For `age` experiments: the evaluation arc must be specified in the Parameters section before brewing begins. The hypothesis should state at which timepoint the primary result is expected.

---

## 7. Recording

Scores are entered in the Sensory evaluations tables in the log. For multi-taster sessions:

- Record **median score** for each dimension across all panelists.
- Record **range** (min–max) in the Notes column if range spans 2+ points.
- If a panelist identifies a specific flaw (e.g., "diacetyl," "acetaldehyde," "band-aid"), record the flaw name in Notes regardless of their overall score.

---

## 8. Reference Beers

When establishing a new reference for a derivation chain (using the `fix` operator), taste the reference beer against a commercially available example of the style before logging the assessment. The comparison result (better than / equivalent to / below commercial benchmark) belongs in the Assessment section under "Delta from base."

For Belgian golden strong: Duvel (current production, from a Belgian-market bottle, within 3 months of bottling date) is the primary commercial benchmark.

---

## 9. Protocol Deviations

If you cannot meet the minimum panel or blind pour requirements, note it explicitly:
```
Tasting protocol: single-taster, unblinded (no comparison sample available)
```

This makes the data usable rather than misleading — a known-biased assessment is better than an unacknowledged one.
