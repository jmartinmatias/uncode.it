# How to Evaluate Vendor Proposals

> Solved with `pipe(criterion, weight, score, normalize, rank, risk, recommendation)`

Five vendors responded to your RFP for a data infrastructure platform — you must select one, justify the choice to stakeholders with different priorities, and live with the decision for at least three years.

---

## Step 1: criterion — Define what you are buying, not what vendors are selling

Criteria are your requirements, not the feature lists vendors will present. Define them from your operational needs before reading any proposals. Criteria set after reading proposals will unconsciously favor the vendor who wrote best.

```
criterion(purchase: "data_infrastructure_platform") → [
  data_reliability,      // SLA, durability guarantees, historical incident record
  integration_depth,     // compatibility with existing stack without custom middleware
  total_cost_of_ownership, // licensing + implementation + ongoing ops overhead
  vendor_stability,      // company health, funding, roadmap credibility
  support_quality        // response SLA, escalation path, dedicated account coverage
]
```

---

## Step 2: weight — Distribute importance before scoring begins

Weight assignment is a stakeholder alignment exercise, not a technical one. Engineering, finance, and operations will disagree about what matters most. Surface and resolve that disagreement now — not after scores are calculated, when changing weights would be motivated reasoning.

```
weight(criteria, stakeholders: [eng_lead, cfo, ops_director]) → {
  data_reliability:          0.30,  // non-negotiable — failure here is visible to customers
  integration_depth:         0.25,  // affects delivery velocity for next 12+ months
  total_cost_of_ownership:   0.20,  // 3-year budget commitment requires scrutiny
  vendor_stability:          0.15,  // risk of mid-contract failure is real at this scale
  support_quality:           0.10   // important but recoverable if other dimensions hold
}
→ weights agreed and signed off before any proposal is opened
```

---

## Step 3: score — Rate each vendor per criterion on a common scale

Assign scores using only verifiable evidence from the proposals, references, and vendor interviews. Each score requires a one-sentence rationale naming the evidence. Scores without rationale cannot be defended and cannot be audited when stakeholders challenge the outcome.

```
score(vendors: [alpha, beta, gamma, delta, epsilon], scale: 1..5) → {
  alpha:   {reliability: 5, integration: 3, tco: 2, stability: 5, support: 4},
  beta:    {reliability: 4, integration: 5, tco: 3, stability: 3, support: 3},
  gamma:   {reliability: 3, integration: 4, tco: 5, stability: 2, support: 2},
  delta:   {reliability: 4, integration: 3, tco: 4, stability: 4, support: 5},
  epsilon: {reliability: 2, integration: 4, tco: 4, stability: 3, support: 3}
}
```

---

## Step 4: normalize — Apply weights to produce comparable aggregates

Normalize each vendor's raw scores by multiplying against criterion weights and summing. This is `reduce` over the scored criteria with weights as the accumulator function. Normalization makes different scoring profiles comparable on a single axis.

```
normalize(scores, weights) → {
  alpha:   (5*0.30) + (3*0.25) + (2*0.20) + (5*0.15) + (4*0.10) = 3.80,
  beta:    (4*0.30) + (5*0.25) + (3*0.20) + (3*0.15) + (3*0.10) = 3.80,
  gamma:   (3*0.30) + (4*0.25) + (5*0.20) + (2*0.15) + (2*0.10) = 3.20,
  delta:   (4*0.30) + (3*0.25) + (4*0.20) + (4*0.15) + (5*0.10) = 3.85,
  epsilon: (2*0.30) + (4*0.25) + (4*0.20) + (3*0.15) + (3*0.10) = 3.05
}
```

---

## Step 5: rank — Order by normalized score; flag ties for further scrutiny

Rank the vendors by weighted aggregate. When two vendors produce nearly identical scores from very different profiles — as alpha and beta do here — the tie requires explicit analysis, not a coin flip. Profile differences reveal different risk structures.

```
rank(normalized_scores) → [
  1. delta:   3.85
  2. alpha:   3.80  // tied numerically with beta — high reliability, high TCO risk
  3. beta:    3.80  // tied numerically with alpha — high integration, lower stability
  4. gamma:   3.20
  5. epsilon: 3.05
]
→ flag: alpha/beta tie requires risk analysis before recommendation
```

---

## Step 6: risk — Stress-test the top candidates' weak dimensions

Risk analysis targets each leading vendor's lowest scores and asks: if that dimension gets worse, does it change the outcome? A low-weight criterion with catastrophic failure modes deserves a veto regardless of aggregate rank.

```
risk(candidates: [delta, alpha, beta]) → {
  delta:  {
    weak_dimension: "integration_depth (score: 3)",
    scenario: "custom middleware required — adds 3 months to implementation",
    verdict: "manageable — delayed delivery, not delivery failure"
  },
  alpha:  {
    weak_dimension: "total_cost_of_ownership (score: 2)",
    scenario: "year-2 licensing expansion triggers 40% price increase",
    verdict: "serious — revisit TCO projection with alpha before deciding"
  },
  beta:   {
    weak_dimension: "vendor_stability (score: 3)",
    scenario: "Series B-funded, no path to profitability visible",
    verdict: "elevated — 3-year commitment to a vendor with runway risk"
  }
}
```

---

## Step 7: recommendation — Produce a decision with rationale, not just a ranking

The recommendation is the output of the full assessment pipeline. It names the choice, cites the evidence, acknowledges what was traded away, and specifies what would need to change to revisit it. A recommendation without those components is a preference, not a conclusion.

```
recommendation(
  selected: delta,
  rationale: "highest weighted score with manageable risk profile; integration delay is recoverable; vendor stability is strong",
  tradeoffs_accepted: "lower integration score means implementation overhead in Q1",
  conditions: "contract must include integration support SLA to mitigate integration_depth risk",
  would_reconsider_if: "alpha resolves TCO concern with capped pricing — reassess if they offer a 3-year price lock"
) → Ok("select delta — proceed to contract negotiation with integration SLA clause")
```

---

Weighted scoring does not eliminate judgment — it disciplines it. The value of this process is not the final number; it is that every stakeholder can trace the recommendation back through the weights they agreed to, the scores that were justified, and the risks that were named. When the CFO challenges the decision in six months, the answer is in the record.
