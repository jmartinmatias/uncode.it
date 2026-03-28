# How to Evaluate a New Investment

> Solved with `pipe(thesis, moat, DCF-valuation, margin-of-safety, risk, downside, conviction)`

A founder pitches you on their Series A. You have one week to decide whether to write a check.

---

## Step 1: thesis — Articulate why this could be a great business

Before any numbers, state the thesis in one sentence: what has to be true about the world for this investment to work? A thesis is not a prediction — it is a falsifiable belief. Write it down before you see the financials. If you cannot state it clearly, you do not understand the investment.

```
thesis("Series A pitch") →
  "If vertical SaaS with embedded payments captures 30% of SMB market in logistics,
   this company becomes a toll road on every shipment."
```

---

## Step 2: moat — Assess the durability of competitive advantage

A thesis about current performance is not enough. Ask what prevents a better-funded competitor from doing the same thing in 18 months. A moat is a structural feature — network effects, switching costs, proprietary data, scale economies — not a product advantage, which is temporary.

```
moat(company) →
  check([network_effects, switching_costs, data_advantage, scale_economies])
  → {network_effects: weak, switching_costs: high, data_advantage: medium, scale_economies: none}
  → verdict: "narrow moat — dependent on switching costs holding"
```

---

## Step 3: DCF-valuation — Estimate intrinsic value independently

Build your own model before accepting the founder's narrative. Discount future free cash flows at a rate that reflects both time value and business-specific risk. The model will be wrong — all models are wrong — but the act of building it forces you to make your assumptions explicit and testable.

```
DCF-valuation(company, assumptions) →
  reduce(
    project_cash_flows(revenue_growth=35%, margin_expansion=true, years=10),
    discount(rate=12%)
  )
  → intrinsic_value: $180M
  → founder_ask: $240M pre-money
```

---

## Step 4: margin-of-safety — Only proceed if price is sufficiently below value

The DCF output is not a fact; it is a point estimate on a distribution of futures. Apply a margin of safety: require price to be meaningfully below your estimated value to absorb model error, optimism bias, and unforeseen risks. At Series A, where uncertainty is high, the margin must be wide.

```
margin-of-safety(intrinsic_value=180M, ask=240M, required_discount=30%) →
  actual_discount = (180 - 240) / 180 = -33%
  → FAILS: you are being asked to pay a 33% premium to intrinsic value
  → do not proceed unless thesis upside justifies it
```

---

## Step 5: risk — Enumerate what can go wrong

List every way this investment fails. Not the tail risks — the base case failure modes. Which of your thesis assumptions are most likely wrong? The goal is not pessimism but calibration: you need to know the shape of the loss distribution before you can decide whether the upside is worth it.

```
risk(thesis, moat, DCF-valuation) →
  enumerate([
    "market size assumption is 3x too large",
    "switching costs erode as API alternatives emerge",
    "burn rate at current growth requires bridge in 14 months",
    "founder has never managed a team >20 people"
  ])
  → risk_profile: high
```

---

## Step 6: downside — Model the specific loss scenario

Risk enumeration tells you what can go wrong. Downside modeling tells you how much you lose if it does. For each major risk, estimate the outcome: total loss, partial recovery, or long delay. The weighted downside is what you are actually paying to avoid.

```
downside(risks) →
  map(each_risk, estimate_loss_scenario) →
  [
    (market_miss → 80% capital loss, p=0.35),
    (bridge_needed → 40% dilution, p=0.25),
    (founder_scaling → slow growth, IRR halved, p=0.20)
  ]
  → expected_downside: -52% weighted capital at risk
```

---

## Step 7: conviction — Decide, then commit fully or not at all

Conviction is not confidence. It is the willingness to act on your analysis under uncertainty and hold that position when the world disagrees. If your thesis holds, moat is real, and you have found a price where margin of safety is adequate — invest with full position size. Half-conviction produces half-sized positions that cannot move the portfolio.

```
conviction(thesis, moat, margin-of-safety, risk, downside) →
  if margin-of-safety.PASSES and downside.acceptable:
    → invest(full_position)
  else:
    → pass("valuation does not compensate for risk profile")
    → track(company, revisit_at_next_round)
```

---

Evaluation is not a checklist — it is a compression. Seven primitives reduce a week of due diligence into one binary decision: in or out. The discipline is to let the framework produce the answer even when your gut wants a different one. The investor who passes on a deal they cannot justify is practicing the same skill as the one who writes a check they can justify. Both are exercises in conviction.
