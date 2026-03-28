# Should I Hire This Candidate?

> Solved with `pipe(guard, clone, split, map, reduce, circuit-breaker, result)`

You've completed interviews. The candidate is in front of you. You need a hire/no-hire decision with a clear rationale.

---

## Step 1: guard — Kill it early if it should die early

Before any analysis, check the disqualifiers. These are conditions where the answer is no regardless of everything else:

- Did the candidate misrepresent their background?
- Did they fail the technical screen below the minimum bar?
- Is there a conflict of interest that makes hiring impossible?

```
guard([
  no_misrepresentation,
  above_minimum_technical_bar,
  no_conflict_of_interest
])
→ passes guard: continue to analysis
→ fails guard: Err("disqualified — minimum bar not met") — stop here
```

Guard saves you from complex analysis of a fundamentally unqualified candidate.

---

## Step 2: clone — Separate analysis from decision

Clone the candidate profile before analysis begins. You need two versions:
- One for the analytical process (will be operated on)
- One preserved as-is for reference (to check if analysis introduced bias)

```
clone(candidate_profile) → [analysis_copy, reference_copy]
```

This lets you verify at the end: did your analysis change your perception of the profile, or reflect it?

---

## Step 3: split — Evaluate through independent lenses

Assign independent evaluators or time-box independent analysis per dimension. No dimension should influence another during evaluation:

- **Technical skills**: Can they do the work?
- **Cultural contribution**: Do they add to the team's way of working?
- **Growth trajectory**: Are they still improving, or have they plateaued?
- **Role fit**: Is this the right level and scope for where they are?

```
split(candidate, [technical_eval, culture_eval, growth_eval, role_fit_eval])
```

---

## Step 4: map — Score each dimension consistently

Apply the same scoring function to each dimension output. Don't use different scales per dimension.

```
map(score_0_to_1, [technical_result, culture_result, growth_result, role_fit_result])
→ [0.85, 0.70, 0.90, 0.75]
```

---

## Step 5: reduce — Synthesize into a weighted recommendation

Combine the scores. The weights should be defined before you see the candidate — not tuned to fit a preferred outcome.

```
reduce(
  scores: [0.85, 0.70, 0.90, 0.75],
  weights: [0.40, 0.25, 0.20, 0.15],
  fn: weighted_average
)
→ 0.81
```

But don't stop at the number — the reducer synthesizes, not just averages:

> "Strong technical and growth trajectory; cultural contribution moderate — works best with structured collaboration. Role fit slightly below center: this is an L4 candidate applying for an L5 role. Recommend: hire at L4 with clear L5 criteria defined at 12 months."

---

## Step 6: circuit-breaker — Check against known anti-patterns

Before finalizing, match the candidate profile against known hiring failure modes:

- Brilliant but doesn't share knowledge → team bottleneck
- High cultural fit, low technical → promotes but can't grow technically
- Strong individual contributor, no leadership signal → wrong hire for a lead role

```
circuit-breaker(candidate_profile, known_failure_patterns)
→ no match: safe to proceed
→ match: "flag: strong IC, no evidence of leading others — verify role expectations"
```

---

## Step 7: result — Explicit decision with reasoning

The outcome is a Result, not a gut feeling. Carry the decision and the full reasoning.

```
result(hiring_decision)
→ Ok({
    decision: "hire",
    level: "L4",
    conditions: ["define L5 criteria at 12-month review"],
    rationale: "strong technical + growth; role adjusted to match current level",
    flag: "verify IC-to-lead transition expectations before offer"
  })
→ or Err({
    decision: "no hire",
    reason: "role fit gap too large — candidate is strong but the role requires lead experience they haven't demonstrated",
    recommendation: "re-engage in 12-18 months"
  })
```

---

## Key Insight

Guard + clone at the start do two different things that are easy to confuse. Guard eliminates unqualified candidates before you invest analysis time. Clone separates the analysis process from the candidate as they actually are — so you can verify that your analysis tracked reality rather than drifting from it.
