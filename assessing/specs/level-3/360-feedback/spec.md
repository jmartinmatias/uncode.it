---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: reduce
---

# 360-Degree Feedback — L3 Assessment Primitive

## Primitive
Multi-source assessment from peers, direct reports, manager, and self; reduces single-point distortion.

## Role
360-degree feedback addresses a fundamental limitation of single-source assessment: any one assessor has a partial and potentially distorted view of performance. A manager sees some contexts; peers see others; direct reports see yet others; the person sees themselves. Aggregating across these perspectives reduces the distortion of any single viewpoint and produces a richer, more complete picture of how someone actually shows up across relationships and contexts. The technique is most valuable for leadership and interpersonal effectiveness dimensions, where behaviors differ dramatically across the hierarchy. A leader who is deferential to their manager and aggressive with their team cannot be assessed by either alone. 360 is also a powerful developmental tool: the gap between self-assessment and others' perceptions is often the most revealing developmental signal.

## Properties
- **Multi-source** — explicitly collects input from multiple rater categories
- **Rater-category distinguished** — results are presented by source category, not just averaged
- **Anonymized** — raters (except manager) are typically anonymized to enable honest feedback
- **Criterion-anchored** — 360 instruments assess specific behavioral criteria, not general impressions
- **Developmental by design** — most 360s are designed for development, not performance evaluation; mixing these purposes degrades both

## Behavior
```
Given: a person being assessed and a defined set of rater categories
Apply: collect criterion-anchored ratings from multiple sources; aggregate by source category; compare to self-ratings
Yield: a multi-perspective assessment revealing behavioral patterns and self-awareness gaps
```

## Interactions
- **feedback** — 360 is a specific multi-source feedback structure
- **calibration** — different rater populations have different rating tendencies; this must be interpreted carefully
- **bias** — 360 does not eliminate bias; peer and subordinate bias are real
- **self-assessment** — self-assessment is one of the four rater categories in 360

## Failure Modes
- **Evaluation-development confusion** — using 360 for formal performance ratings; produces gaming and rater retaliation risk
- **Anonymity breach** — perceived or actual identification of raters; shuts down honest feedback
- **Aggregate-only reporting** — presenting only averages; hides the pattern differences across rater categories
- **Action-less results** — delivering 360 results without facilitated debrief and development planning

## Composes Into
- **performance-review** — 360 can inform (but should not directly constitute) formal performance reviews
- **organizational-health** — aggregate 360 data reveals organizational patterns
- **coaching** — 360 results are a primary input to executive coaching engagements
- **multi-rater** — 360 is the organizational implementation of the multi-rater assessment pattern

## uncode.it Analog
**reduce** (over observer perspectives) — 360 is `reduce(rater_perspectives, combine_fn)` → `multi_source_picture`. But unlike a simple `reduce` that flattens to a single value, a well-designed 360 preserves the per-category values: `{manager: score, peer_avg: score, report_avg: score, self: score}`. The developmental value comes not from the reduced composite but from the pattern across perspectives — the diff between self and others is often more informative than any individual score.
