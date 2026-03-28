# How to Design a Fair Interview

> Solved with `pipe(criterion, signal, rubric, bias, calibrate, reliability, validity)`

You need to hire a senior engineer: design a structured interview process that actually measures what it claims to measure, rather than measuring how well candidates perform under arbitrary pressure.

---

## Step 1: criterion — Define what you are actually measuring

Before building any question, name the constructs you need to assess. A criterion is the thing that matters — not the proxy for it. "System design skill" is a criterion. "How polished their whiteboard diagram looks" is not.

```
criterion(role: "senior_engineer") → [
  technical_depth,        // can reason about tradeoffs, not just name patterns
  scoping_under_ambiguity, // can drive clarity from a vague problem
  communication_precision, // can transfer understanding to non-experts
  ownership_behavior       // has evidence of driving outcomes, not just tasks
]
```

---

## Step 2: signal — Identify observable evidence for each criterion

A signal is what you can actually observe during an interview. For each criterion, enumerate what a candidate could say or do that would count as evidence. Signals make abstract criteria legible to interviewers.

```
signal(criterion: technical_depth) → [
  "names tradeoffs unprompted, not just options",
  "asks clarifying questions about scale before proposing architecture",
  "identifies failure modes in their own proposal",
  "revises design when given new constraint"
]
```

---

## Step 3: rubric — Define graduated response levels

A rubric converts signals into a scoring scale. Without levels, every interviewer draws the line differently. The rubric is the shared definition of what "strong" means versus "acceptable" versus "not yet."

```
rubric(criterion: scoping_under_ambiguity, levels: 4) → {
  4 (exceptional): "drives to explicit constraints without prompting; reframes the problem when framing is wrong",
  3 (strong):      "asks clarifying questions when prompted; adjusts scope when ambiguity is named",
  2 (developing):  "works with whatever framing is given; does not surface assumptions",
  1 (insufficient):"becomes stuck or guesses without seeking clarification"
}
```

---

## Step 4: bias — Audit for systematic distortion

Bias is a structural error in the compare function — a factor that shifts scores in ways unrelated to the criterion. Name each likely bias before the interview runs, not after a pattern emerges.

```
bias(interview_design) → [
  affinity_bias:      "interviewers rate candidates similar to themselves higher",
  prestige_bias:      "FAANG experience treated as signal for technical_depth",
  fluency_bias:       "verbal polish scored as communication_precision",
  recency_bias:       "final interview round weighted more heavily in memory"
] → mitigations: [blind_resume_review, structured_scoring, separate_rubric_dimensions]
```

---

## Step 5: calibrate — Normalize the assessors, not just the instrument

Even a well-designed rubric produces inconsistent results if different interviewers interpret levels differently. Calibration is `map` over the interviewer population to align their `compare` functions before the interview panel runs.

```
calibrate(
  interviewers: [alice, bob, carol, dan],
  method: score_same_candidate_recording_independently,
  then: discuss_divergences_over_2_points
) → normalized_rubric_interpretation_across_panel
```

---

## Step 6: reliability — Test for consistent measurement

Reliability asks: if the same candidate took this interview twice with different interviewers, would the scores be similar? Run a reliability check by having two interviewers score the same session independently. Low agreement signals rubric ambiguity, not candidate inconsistency.

```
reliability(
  method: interrater,
  sample: five_recent_completed_interviews,
  threshold: correlation > 0.75
) → Ok("rubric is producing consistent signal")
   | Err("levels 2 and 3 on ownership_behavior have < 0.5 agreement — rewrite them")
```

---

## Step 7: validity — Verify the instrument measures what it claims to

Validity is the identity check: does your interview actually measure the criteria it names? Track new-hire performance at 6 months and check whether interview scores predicted it. An interview that feels rigorous but doesn't predict job performance has failed the only test that matters.

```
validity(
  instrument: senior_engineer_interview,
  predicted: [technical_depth, scoping, communication, ownership],
  actual: sixmonth_performance_reviews,
  check: correlation(interview_score, performance_score)
) → Ok("r=0.68, instrument is predictive")
   | Err("r=0.12 on scoping_under_ambiguity — the question is testing something else")
```

---

An interview is not valid because it feels thorough. It is valid because its scores predict the thing you designed it to predict. Every step before validity is preparation; validity is the verdict. Most interview processes skip this check entirely — which is why most interviews are organized guesswork dressed as rigor.
