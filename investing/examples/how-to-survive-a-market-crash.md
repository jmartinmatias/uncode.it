# How to Survive a Market Crash

> Solved with `pipe(thesis, conviction, rebalance, cash, opportunity, horizon, discipline)`

Your portfolio is down 40% in three months. Headlines are catastrophic. Everyone around you is selling.

---

## Step 1: thesis — Return to what you originally believed

The first move in a crash is not to look at the portfolio — it is to re-read your original thesis for each position. Has anything actually changed about the underlying business? A 40% price decline is not evidence that the thesis is wrong. Price and value diverge most violently during panics. Ask the only question that matters: is the thesis intact?

```
thesis(each_position) →
  re-evaluate([
    "Does the competitive moat still exist?",
    "Is the long-term earnings power impaired?",
    "Has the management team changed?"
  ])
  → filter(thesis_intact: true)
  → filter(thesis_broken: true) → sell_these_only
```

---

## Step 2: conviction — Test whether your beliefs were real

A crash is a diagnostic. It reveals whether your pre-crash conviction was genuine or merely comfortable. If you are tempted to sell positions where the thesis is intact, you either never had real conviction or you sized them beyond your actual risk tolerance. Use the pain as information. Adjust sizing for the future; do not let panic override analysis in the present.

```
conviction(thesis_intact_positions) →
  if selling_urge is strong:
    check: "Am I selling because the thesis changed or because I am afraid?"
    → if thesis_intact: do_not_sell
    → if position_too_large_for_tolerance: note_for_future_sizing
  → hold(thesis_intact_positions)
```

---

## Step 3: rebalance — The crash has done your rebalancing work for you

A 40% drawdown has dramatically shifted your allocation. Equities now represent a smaller share of the portfolio than intended. Rebalancing into a falling market feels wrong — it is the correct action. You are mechanically enforcing the discipline of buying low. The portfolio that rebalances during crashes compounds significantly better over full cycles than one that does not.

```
rebalance(portfolio_post_crash) →
  current_allocation: {equities: 55%, bonds: 30%, cash: 15%}  // drifted from 80/15/5
  target_allocation:  {equities: 80%, bonds: 15%, cash: 5%}
  → sell(bonds_and_cash) → buy(equities)
  → restore(target_allocation)
  → note: you are buying 40% cheaper than 3 months ago
```

---

## Step 4: cash — Treat cash as ammunition, not as safety

Most investors hold cash during crashes as a refuge from pain. The long-term investor holds cash as deployable capital — a reserve fund for exactly this moment. If you built cash reserves during normal markets, you now have the ability to buy the assets you wanted at prices you never expected to see. Cash is not safety; cash is optionality.

```
cash(reserve=5-10%) →
  deploy(into_crash) →
  prioritize([
    highest_conviction_positions_at_largest_discounts,
    new_positions_in_quality_businesses_that_were_too_expensive_before
  ])
  → do_not_wait_for_bottom  // no one catches the bottom
```

---

## Step 5: opportunity — Crashes create the best entry points of a decade

Bear markets are not problems for long-term investors — they are the primary mechanism by which long-term investors build wealth. Every great investor's best purchases were made during crashes: Buffett buying in 2008-2009, index investors dollar-cost-averaging through 2020. The opportunity is only available to investors who did not panic-sell in Step 2.

```
opportunity(crash) →
  scan([
    quality_businesses_down_40-60%_with_intact_thesis,
    sector_leaders_sold_off_indiscriminately_with_peers,
    positions_you_always_wanted_but_found_expensive
  ])
  → rank(by: conviction × discount_to_intrinsic_value)
  → buy(top_ranked, within_allocation_limits)
```

---

## Step 6: horizon — Zoom out until the crash becomes a footnote

Every major market crash looks small on a 30-year chart. The 2008-2009 crisis, the 2020 COVID crash, the dot-com collapse — each felt permanent during the event and became irrelevant to long-term returns. The investor with a 30-year horizon is not experiencing the same event as the trader with a 30-day horizon. They are in different games entirely.

```
horizon(investor, years=30) →
  plot(portfolio_value, time_scale=30_years)
  → current_crash appears as: small_dip_in_long_uptrend
  → reframe: "This is year 8 of 30. How does this look in year 30?"
  → answer: "It does not matter unless I sell."
```

---

## Step 7: discipline — Do nothing unless your analysis tells you to

The most important action during a crash is usually inaction. Not paralysis — discipline. The investor who executes the first six steps and then holds has done their job. The investor who panics, sells, waits for "clarity," and re-enters higher has destroyed the compounding that decades of patience built. Discipline means acting on analysis, not on fear.

```
discipline(crash_period) →
  permitted_actions: [rebalance, deploy_cash, add_to_high_conviction]
  forbidden_actions: [sell_on_price_alone, wait_for_bottom, flee_to_cash_entirely]
  → log(every_decision_and_rationale)
  → review_in_12_months
```

---

The investor who survives a crash does not do so by predicting the bottom or by being unafraid. They survive by having done the work before the crash — building a thesis-driven portfolio, sizing positions to tolerable levels, and holding reserves for exactly this moment. The crash does not test your market knowledge; it tests the quality of your process. Run the process.
