# Build vs Buy vs Partner

> Solved with `pipe(identity, split, map, reduce, fallback, result)`

You need a capability your team doesn't have. Three paths: build it yourself, buy an existing solution, or partner with someone who has it. The wrong choice compounds for years.

---

## Step 1: identity — State the need without pre-deciding

State exactly what capability you need, without framing it as build/buy/partner from the start. Pre-framing biases the analysis.

Wrong: "We need to decide whether to build our own auth system."
Right: "We need: user authentication, session management, OAuth2 support, MFA, audit logging, and SOC2 compliance. Required in 6 weeks. Team size: 8 engineers."

```
identity(capability_need)
→ {
    capabilities_required: [auth, session, oauth2, mfa, audit_log, soc2],
    timeline: "6 weeks",
    team_capacity: "8 engineers",
    strategic_importance: "high — this is the front door to our product"
  }
```

---

## Step 2: split — Evaluate all three paths independently

Each path must be evaluated fully before comparison. Don't let the comparison contaminate the individual evaluations.

**Build analysis**:
- Time to implement to spec: estimated 14 weeks
- Ongoing maintenance cost: 0.5 FTE/year
- Risk: security vulnerabilities in custom auth are company-ending
- Strategic value: low — auth is undifferentiated infrastructure

**Buy analysis**:
- Shortlisted: Auth0, Clerk, Supabase Auth
- Time to integrate: 2–4 weeks
- Cost: $400–$1,200/month at current scale
- Risk: vendor lock-in, pricing changes at scale
- Strategic value: none needed — this is infrastructure, not differentiation

**Partner analysis**:
- Potential partners: identity provider already used by customers (SSO integration)
- Time to negotiate and integrate: 8–12 weeks
- Cost: revenue share or API fees
- Risk: partner's priorities may diverge; integration complexity high
- Strategic value: medium — could unlock existing customer base

```
split(capability_need, [build_analysis, buy_analysis, partner_analysis])
```

---

## Step 3: map — Score each path on the same dimensions

Apply the same evaluation framework to each path:

```
map(
  evaluate(timeline_fit, cost_over_3yr, risk_level, strategic_value, reversibility),
  [build_result, buy_result, partner_result]
)
→ [
    build:   {timeline: 0.2, cost: 0.6, risk: 0.2, strategic: 0.3, reversibility: 0.9} → 0.44,
    buy:     {timeline: 0.9, cost: 0.7, risk: 0.6, strategic: 0.1, reversibility: 0.5} → 0.64,
    partner: {timeline: 0.4, cost: 0.8, risk: 0.4, strategic: 0.7, reversibility: 0.3} → 0.52
  ]
```

---

## Step 4: reduce — Synthesize with explicit trade-off narrative

The scores inform the synthesis, but the reducer must produce a narrative, not just pick the highest number:

```
reduce(path_scores, synthesize_with_tradeoffs)
→ "Buy wins on timeline and risk (security is undifferentiated; custom auth risk is company-ending).
   Partner wins on strategic value but 8-12 week timeline misses the 6-week window.
   Build is eliminated — 14 weeks and high security risk for zero differentiation.

   Recommendation: Buy (Auth0) now; revisit Partner in 12 months when timeline pressure is removed."
```

---

## Step 5: fallback — Handle "none of the above"

Sometimes the analysis reveals that none of the three options is acceptable. Define the fallback before the analysis, not after:

```
fallback(
  primary: buy_auth0,
  condition: "if buy options all exceed $2000/month at projected scale within 18 months",
  alternative: build_minimal_auth_with_migration_path
)
```

The fallback isn't a consolation prize — it's the pre-committed response to a specific failure condition.

---

## Step 6: result — Explicit decision with reversibility note

```
result(build_vs_buy_decision)
→ Ok({
    decision: "buy",
    vendor: "Auth0",
    timeline: "2-3 weeks to integrate",
    cost: "$500/month at current scale",
    reversibility: "medium — migration to another vendor requires re-integration but data is exportable",
    revisit_trigger: "when MRR exceeds $500K, re-evaluate cost vs build"
  })
```

---

## Key Insight

The identity step is the most important one, and the most often skipped. Teams jump to build vs buy before they've clearly stated what they need. The result: build decisions that scope too broadly ("we'll build everything"), buy decisions that evaluate vendors against implicit criteria, and partner decisions that confuse "they have the thing" with "we can actually integrate it."

State the need precisely. Then evaluate paths against that need, not against each other.
