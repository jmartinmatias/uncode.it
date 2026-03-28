# How to Give a Performance Review

> Solved with `pipe(rubric, evidence, pattern, calibrate, feedback, rating, growth)`

It is annual review time for a mid-level engineer who had a mixed year: strong technical delivery, recurring collaboration friction, and one high-visibility project failure they partly caused and partly inherited.

---

## Step 1: rubric — Load the shared definition of performance levels

Before looking at any evidence, establish what the levels mean for this role. The rubric is the shared scoring contract — not the manager's private mental model. Using the rubric first prevents the rating from being set by gut feeling and then justified by evidence selection.

```
rubric(role: "mid_level_engineer", dimensions: ["delivery", "collaboration", "growth"]) → {
  exceeds:   "consistently delivers beyond scope; proactively unblocks others; grows without prompting",
  meets:     "delivers commitments at expected quality; works well with team; develops with support",
  below:     "misses commitments or quality bar; creates friction that slows others; growth stalled"
}
```

---

## Step 2: evidence — Collect the observable record for the full year

Evidence is what actually happened, not what you remember from the last two months. Pull from commit history, incident records, peer feedback, documents authored, decisions made, and calendar data. Recency bias is a systematic error — the review should cover the review period.

```
evidence(period: "full_year", engineer: "alex") → [
  "shipped auth service refactor 2 weeks early with zero post-deploy incidents",
  "missed two sprint commitments in Q2 — both flagged in retro as scope underestimation",
  "three peers cited communication gaps in async feedback survey",
  "led incident response for payments outage in October — root cause found in 40 minutes",
  "Q4 data pipeline project: delayed 6 weeks, partially due to inherited design debt"
]
```

---

## Step 3: pattern — Find the signal in the evidence

A pattern is what the evidence says when read as a whole rather than case by case. Individual data points are anecdotes; patterns are the assessment. Name what recurs — both strengths and failure modes — without rationalizing outliers away.

```
pattern(evidence: alex_full_year) → {
  strength:      "high technical execution when scope is clear and dependencies are owned",
  friction_source: "recurring async communication gaps surface under cross-team pressure",
  failure_mode:  "scope estimation breaks down when requirements are ambiguous at start",
  trajectory:    "Q3-Q4 delivery improving; collaboration friction persisting without resolution"
}
```

---

## Step 4: calibrate — Check your ratings against the panel before they are final

A manager's ratings are a `compare` function that can drift. Calibration sessions `map` over the manager population to surface inconsistencies before they become final ratings. Bring the evidence and the patterns — not just the number — so the panel can verify the reasoning, not just the outcome.

```
calibrate(
  manager: "jamie",
  ratings: {delivery: "meets", collaboration: "below", overall: "meets"},
  evidence: alex_evidence_summary,
  panel: [eng_director, peer_managers],
  check: "does the evidence support the ratings at this level?"
) → Ok("delivery 'meets' confirmed; collaboration challenged — panel says 'meets' with documented flag, not 'below'")
```

---

## Step 5: feedback — Translate evidence and patterns into actionable language

Feedback is not the rating — it is the mechanism for the person to understand and act on the assessment. Feedback anchored in specific evidence is actionable. Feedback anchored in impressions is demoralizing and unactionable.

```
feedback(
  recipient: "alex",
  anchored_in: [specific_evidence_items],
  structure: ["what_is_working", "what_is_not", "what_specifically_to_change"]
) → {
  working: "Your technical execution on the auth refactor and incident response shows you can operate at the next level when you own the problem end to end.",
  not_working: "The async communication gaps — specifically the three instances where downstream teams were blocked waiting on your design decisions — created real cost.",
  change: "Before starting any cross-team work: write a one-paragraph scope and communication plan, share it on day one, and keep it updated weekly."
}
```

---

## Step 6: rating — Assign the level the evidence supports, not the one that feels kind

The rating is a summary, not a conclusion independent of evidence. It should be derivable from the evidence by anyone reading the same record. A rating that requires knowing the manager's private interpretation has failed the audit test.

```
rating(
  dimensions: {delivery: "meets", collaboration: "meets_with_flag", growth: "meets"},
  overall: "meets",
  rationale: "strong technical delivery; collaboration pattern documented and flagged for explicit development goal",
  evidence_ids: [auth_refactor, q2_retros, peer_survey, payments_incident, pipeline_delay]
) → rating_is_reproducible_from_evidence
```

---

## Step 7: growth — Define the specific next-level delta

A review without a growth path is a verdict, not a development conversation. Name the exact behaviors that separate the current level from the next, and tie them to evidence gaps in the record. Growth targets should be falsifiable — observable evidence will either exist or not at the next review.

```
growth(
  current_level: "mid",
  next_level: "senior",
  gap_from_evidence: "cross-team influence without friction; scoping accuracy on ambiguous projects",
  targets: [
    "lead one cross-team initiative with documented communication plan — measure by no blocked-team retro items",
    "scope accuracy within 20% on two consecutive projects with ambiguous initial requirements"
  ],
  review_in: "6_months"
)
```

---

The most common failure in performance reviews is the rating that cannot be reconstructed from the evidence. When a review is done correctly, the engineer should be able to read the evidence record and arrive at the same rating independently. If they cannot, the problem is not the engineer's disagreement — it is the review's missing chain of reasoning.
