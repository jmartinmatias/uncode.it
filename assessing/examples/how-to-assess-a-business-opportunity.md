# How to Assess a Business Opportunity

> Solved with `pipe(criterion, evidence, weight, score, threshold, risk, decision)`

Your company is considering entering a new market segment — you need a structured assessment that produces a defensible go/no-go recommendation, not a slide deck that argues for whatever the team already wants to do.

---

## Step 1: criterion — Name the dimensions that define a viable opportunity

Criteria are the things that must be true for the opportunity to work. Define them before gathering evidence, or you will gather evidence that confirms your prior instead of testing it.

```
criterion(opportunity: "enter SMB fintech segment") → [
  market_size,           // is there enough addressable demand?
  competitive_moat,      // can we defend a position once we enter?
  unit_economics,        // does the math work at achievable scale?
  time_to_revenue,       // how long until the bet pays off?
  capability_fit         // do we already have what this requires?
]
```

---

## Step 2: evidence — Gather what actually happened, not what people believe

Evidence is the observable record. For each criterion, identify what data would confirm or disconfirm it. Opinions are not evidence. Market projections from vendors selling you the projection are not evidence. Sales calls with five interested prospects are weak evidence.

```
evidence(criterion: market_size) → [
  source: "third_party_market_research_report_2024",
  source: "competitor_public_filings_revenue_breakdown",
  source: "customer_interviews_n=32_with_pain_validation",
  NOT: "our_sales_team_feels_strongly_about_this"
]
```

---

## Step 3: weight — Assign relative importance to each criterion

Not all criteria are equal. A fatal flaw in unit economics is disqualifying even if market size is enormous. Weighting forces explicit prioritization and prevents an opportunity from passing on the strength of attractive-but-secondary dimensions.

```
weight(criteria) → {
  unit_economics:    0.30,   // fatal if wrong — highest weight
  market_size:       0.25,   // necessary condition for meaningful return
  competitive_moat:  0.20,   // determines long-term defensibility
  capability_fit:    0.15,   // affects execution risk, not opportunity size
  time_to_revenue:   0.10    // matters for capital allocation, not viability
}
→ sum(weights) == 1.0
```

---

## Step 4: score — Rate each criterion against evidence

Score each criterion on a consistent scale using only the evidence gathered. Scores without evidence attached are opinions. Document which evidence drove each score so the reasoning can be audited and revisited when new evidence arrives.

```
score(criteria, evidence, scale: 1..5) → {
  unit_economics:   3  // evidence: CAC/LTV ratio borderline at current pricing
  market_size:      4  // evidence: $2.1B TAM confirmed across 3 independent sources
  competitive_moat: 2  // evidence: 4 well-funded competitors already in segment
  capability_fit:   4  // evidence: 70% of required stack already in production
  time_to_revenue:  3  // evidence: comparable launches took 14-18 months
}
```

---

## Step 5: threshold — Define passing before you see the aggregate score

Set the minimum acceptable score before computing the weighted total. Setting the threshold after you see the score is not assessment — it is rationalization.

```
threshold(
  aggregate_pass: weighted_score >= 3.2,
  veto_criteria: [unit_economics, competitive_moat],  // any veto below 2 → reject
  veto_threshold: score < 2
) → thresholds locked before aggregation
```

---

## Step 6: risk — Identify what could make the scores wrong

Risk is not a modifier on the final score — it is a stress test on the evidence quality. For each high-weight criterion, name the assumption that would have to break for the score to drop by 1 or more.

```
risk(criterion: unit_economics) → [
  assumption: "pricing power holds in a competitive segment",
  break_condition: "competitor drops price 20% post-entry",
  probability: medium,
  impact: "score drops from 3 to 1 — opportunity fails threshold"
] → flag for scenario analysis before decision
```

---

## Step 7: decision — Apply threshold and carry explicit rationale

The decision is the output of the assessment, not the input. Compute the weighted score, apply the threshold, check veto criteria, and produce a result that carries the rationale, not just the verdict.

```
decision(
  weighted_score: sum(score * weight) → 3.05,
  threshold_pass: 3.05 < 3.2 → FAIL,
  veto_check: competitive_moat scored 2 → no veto triggered,
  primary_failure: "below aggregate threshold, driven by moat weakness"
) → Err("do not enter: insufficient competitive differentiation at acceptable unit economics")
   with rationale: [score_breakdown, risk_flags, conditions_that_would_change_verdict]
```

---

Structured assessment does not make hard decisions easy — it makes them honest. The weighted score in this case narrowly failed, which means the real output is not "no" but "here is exactly what would need to change for the answer to become yes." That clarity is more valuable than a confident recommendation built on unexamined assumptions.
