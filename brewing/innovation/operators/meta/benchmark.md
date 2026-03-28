---
type: operator
symbol: benchmark
arity: 2
layer: 4
---

# benchmark — Brewing Algebra Operator

## Signature
```
benchmark(beer: recipe | batch, reference: target_profile | competitor | style_standard | prior_batch) → gap_analysis
```

## What It Does

Compares a beer systematically against a reference point to identify gaps, strengths, and directions for improvement. The comparison is structured and repeatable — not a casual impression, but a documented evaluation against defined criteria.

`benchmark` converts the subjective impression "this is good" or "something is off" into a specific, actionable finding: "this beer scores 3.5/5 on hop aroma vs. the target of 4.5; the deficit is in the tropical dimension specifically; the bitter dimension is adequate." The specificity enables an `iterate` response.

**Key question before applying:** Is the reference point appropriate? Benchmarking a session IPA against a barleywine is noise. The reference must be a meaningful comparison: the style archetype, the direct competitor, the brewery's own prior batch of the same recipe, or the target specification the recipe was designed to meet.

---

## Parameters

| Parameter | What to specify |
|---|---|
| `beer` | The beer being evaluated |
| `reference` | The comparison point |
| `dimensions` | The specific quality dimensions being compared |
| `method` | How the comparison is performed (sensory panel, instrument, BJCP scoresheet, market comparison) |

---

## Reference Types

### Style standard benchmark
Compare against a defined style archetype to evaluate style accuracy.

- Reference: BJCP or Brewers Association style guideline for the target style
- Dimensions: color (SRM), bitterness (IBU), OG/FG range, flavor descriptors, off-flavor absence
- Method: structured sensory panel using BJCP scoresheet; instrument measurements for objective parameters
- Output: style score (1–50 BJCP scale); specific deviation notes; qualification for competition or not

### Internal prior-batch benchmark
Compare a new batch against the previous batch of the same recipe. The purpose is consistency verification, not improvement.

- Reference: the prior batch (or the target specification derived from the best prior batch)
- Dimensions: full sensory profile; instrument measurements; fermentation curve comparison
- Method: triangle test (can panelists distinguish them?); scored comparison if distinction is detected
- Output: production consistency score; drift identification if any dimension has shifted

### Competitor benchmark
Compare against a commercially available competitor product to identify differentiation gaps and positioning opportunities.

- Reference: a specific named competitor beer; the category leader; a target the brewery aspires to compete with
- Dimensions: the dimensions most important to the target consumer segment
- Method: blind sensory comparison (triangle test to detect difference; direction-of-difference test; descriptive panel)
- Output: dimension-by-dimension comparison; map of where the brewery's beer exceeds, matches, or falls short of the competitor

### Internal target specification benchmark
Compare against the recipe's own written specification — the OG, FG, IBU, SRM, sensory descriptor targets that were defined when the recipe was created.

- Reference: the recipe specification document
- Dimensions: all measurable parameters in the specification
- Method: instrument readings + sensory evaluation against the specification's sensory descriptors
- Output: pass/fail on each parameter; overall quality release decision (hold and rebrew vs. release)

---

## Benchmark Methods

### Triangle test (difference detection)
Three samples: two identical, one different. The panelist identifies the odd one. If the panelist can identify the different sample at a statistically significant rate, a detectable difference exists.

Use: consistency benchmarking (does this batch differ from the last?); competitor comparison (can panelists tell this beer from the competitor's?).

### Descriptive analysis (sensory profiling)
A trained panel rates each beer on defined sensory dimensions (e.g., hop aroma intensity, tropical character, piney character, bitterness, body, carbonation, finish length) on a defined scale (1–10 or 1–5).

Output: a radar chart or table showing the profile of the evaluated beer vs. the reference on each dimension.

Use: gap analysis (which specific dimensions fall short of the reference?); style compliance evaluation.

### BJCP scoresheet evaluation
Structured evaluation against the BJCP style guideline for the target category. Produces a score (1–50) and written feedback on aroma, appearance, flavor, mouthfeel, and overall impression.

Use: pre-competition evaluation; style accuracy assessment; training for new brewers.

### Instrument-based comparison
Measure objective parameters: SRM (spectrophotometry), IBU (spectrophotometry at 275 nm), ABV (distillation + hydrometer or NIR), pH, dissolved CO₂, turbidity (NTU). Compare against target ranges.

Use: production specification verification; regulatory compliance (ABV labeling); packaging QC.

---

## Documented Benchmark Applications

### Forced fermentation test as a benchmark
A forced fermentation test (ferment a small wort sample at 30–35°C for 24 hours) produces the minimum achievable FG for this wort/yeast combination. This is the benchmark: if the production fermentation does not reach within 0.002 SG of the forced FG target within the expected timeline, fermentation is stalled and intervention is required.

### Pre-competition internal judging
Before submitting a beer to a competition, the brewery runs an internal BJCP-style evaluation to identify obvious faults and confirm style accuracy. This is a benchmark against the competition's judging criteria.

### Consumer preference benchmark (market research)
A consumer panel (not trained; representative of the target market segment) evaluates the brewery's beer alongside competitors in a blinded preference test. The output is purchase preference, not sensory accuracy — a different benchmark than a trained panel evaluation.

---

## Limits

**Sensory panel calibration:** A benchmark is only reliable if the panelists are calibrated — if they agree on what each score point on each dimension means, and if their scores are reproducible across sessions. An uncalibrated panel produces noisy data that cannot be meaningfully compared across sessions or reviewers.

**Reference sample management:** The reference beer must be in the same condition as the evaluated beer. A stale reference produces a misleading comparison. Refrigerated storage and consistent handling of reference samples are prerequisites.

**The BJCP scoresheet is a style tool, not a quality tool:** A beer that scores 45/50 on a BJCP scoresheet is an excellent example of its style. A beer that scores 30/50 but is the most commercially successful beer in its market is commercially excellent and stylistically ordinary. Style accuracy and commercial quality are different benchmarks that measure different things.

---

## Composes With

- `iterate` — `benchmark` generates the gap analysis that drives the next `iterate` cycle; they form the evaluation-improvement loop
- `model` — `benchmark` results can be used to validate and calibrate models; if the model predicts a score of 4.2 and the panel awards 3.8, the model has a systematic error that needs correction
- `document` — benchmark results must be documented with the batch they reference; the benchmark record is part of the derivation log
- `optimize` — the benchmark defines the target metric for `optimize`; they are the objective-definition and search pair
