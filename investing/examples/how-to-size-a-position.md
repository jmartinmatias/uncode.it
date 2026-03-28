# How to Size a Position

> Solved with `pipe(conviction, margin-of-safety, risk, Kelly, concentration, diversification)`

You have a high-conviction idea and have completed your analysis. Now you must decide how much capital to allocate.

---

## Step 1: conviction — Quantify your edge before sizing anything

Position size should be proportional to edge, not to enthusiasm. Conviction is a probability estimate: how confident are you that the thesis is correct, and how differentiated is your view from the market? A position you rate at 55% confidence deserves very different sizing than one at 80%. If you cannot estimate your conviction numerically, you cannot size rationally.

```
conviction(thesis) →
  estimate([
    p_thesis_correct: 0.72,          // 72% you are right about the business
    p_market_agrees_in_3_years: 0.65, // 65% the price reflects it in your horizon
    edge_vs_consensus: "material"     // your variant view has specific basis
  ])
  → conviction_score: 0.72 * 0.65 = 0.47 // combined probability of full thesis playing out
```

---

## Step 2: margin-of-safety — Confirm the price creates a buffer before sizing up

Conviction about a business is not the same as conviction about an investment. The investment includes the price you pay. A high-conviction business at a full valuation deserves smaller sizing than the same business at a 30% discount to intrinsic value. The margin of safety amplifies the quality of your entry — it is a direct input to position size.

```
margin-of-safety(intrinsic_value=100, current_price=68) →
  discount = (100 - 68) / 100 = 32%
  → discount > 20%: meaningful buffer exists
  → discount > 30%: strong buffer — supports larger position
  → if discount < 10%: reduce position size regardless of conviction
```

---

## Step 3: risk — Bound the loss before calculating the gain

Before sizing up, model the loss. What is the worst realistic outcome if you are wrong? Not the tail scenario — the base-case failure mode. If you invest 15% of the portfolio and the thesis fails completely, the position loses 100% — a 15% portfolio impairment. Is that recoverable? Does it threaten the portfolio's ability to compound? Risk is the gate through which all sizing decisions must pass.

```
risk(position) →
  worst_case_loss = 100%  // permanent impairment if thesis wrong
  max_tolerable_portfolio_impact = 10%
  → max_position_size = 10% / 1.0 = 10% of portfolio
  → further constrain by: time_to_recovery, liquidity, correlation
```

---

## Step 4: Kelly — Calculate the mathematically optimal bet size

The Kelly Criterion gives the position size that maximizes long-term portfolio growth given your edge and odds. Full Kelly is theoretically optimal but practically dangerous — it assumes perfect probability estimates, which no investor has. Half-Kelly is the standard professional adjustment: it sacrifices some theoretical return in exchange for dramatically reduced drawdown risk.

```
Kelly(p=0.72, b=2.0) →
  // b = profit multiple if right (thesis plays out → 2x)
  // p = probability of being right
  full_Kelly = (p * b - (1 - p)) / b
             = (0.72 * 2.0 - 0.28) / 2.0
             = (1.44 - 0.28) / 2.0
             = 0.58  // 58% of portfolio — theoretically optimal, practically reckless
  half_Kelly = 0.58 / 2 = 0.29  // 29% — still high
  → practical_Kelly = cap at risk_constraint: 10%
```

---

## Step 5: concentration — Decide how concentrated you are willing to be

Kelly produces a mathematical answer; concentration is a philosophical one. Concentrated portfolios (10-20 positions) demand high-quality analysis and strong conviction on each position. Diversified portfolios (50+ positions) tolerate lower individual conviction by relying on breadth. Neither is universally superior — but you must decide which game you are playing before sizing individual positions.

```
concentration(portfolio_style) →
  if concentrated_portfolio (10-20 positions):
    → max_single_position: 10-15%
    → require: deep_analysis + high_conviction + margin_of_safety
  if diversified_portfolio (40+ positions):
    → max_single_position: 3-5%
    → accept: shallower analysis, rely on mean reversion and breadth
  → this_portfolio: concentrated
  → position_ceiling: 12%
```

---

## Step 6: diversification — Ensure the position does not create hidden correlation

A 10% position in a high-conviction name may be appropriate in isolation, but if you already hold 20% in the same sector, 10% in a correlated macro bet, and the position itself has high leverage — you have constructed a much larger effective exposure than the nominal weight suggests. Diversification is not about counting positions; it is about managing correlation.

```
diversification(portfolio, new_position) →
  check_correlations([
    existing_sector_exposure: 22%,
    macro_correlation (rate_sensitive): medium,
    new_position_characteristics: growth + rate_sensitive
  ])
  → effective_exposure_if_rates_rise: 35% correlated drawdown
  → reduce_position: from 10% to 6% to manage correlation
  → final_size: 6%
```

---

The final position size is not the output of any single step — it is the minimum of all the constraints the steps produce. Kelly says 29%; risk says 10%; concentration policy says 12%; correlation says 6%. The position is 6%. Sizing discipline is the art of letting the most conservative rational constraint win, not the most optimistic one. The investor who sizes by conviction alone will eventually be right about the business and still lose the portfolio.
