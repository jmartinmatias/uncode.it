# How to Recover From a Losing Streak

> Solved with `pipe(pause, journal, review, expectancy, edge, discipline, size)`

Six consecutive losses have erased three weeks of gains — the account is down 6R, confidence is fractured, and the instinct to trade back aggressively is exactly what will make it worse.

---

## Step 1: pause — Stop trading immediately

Before analysis, before diagnosis, before any plan: stop. A compromised mental state produces compromised decisions, and compromised decisions compound losses. The pause is not weakness — it is the first risk management action of the recovery.

```
pause(
  trigger: consecutive_losses >= 5,
  duration: minimum 24 hours, ideally 48,
  constraint: no new positions until review complete
)
→ trading_halted: true
```

---

## Step 2: journal — Reconstruct each loss without editorializing

Pull the trade records. For each of the six losses, write down what you saw, what you decided, and what happened. Do not interpret yet. The journal captures raw facts before memory starts smoothing them into a narrative that protects your ego.

```
journal(
  trades: [loss_1, loss_2, loss_3, loss_4, loss_5, loss_6],
  fields_per_trade: [setup, entry_reason, stop_placement, exit_reason, P&L],
  rule: no_retrospective_justification
)
→ raw_record: 6 entries, unfiltered
```

---

## Step 3: review — Classify each loss by cause

Now interpret. Each loss belongs to exactly one of three categories: (A) valid setup, valid execution, bad outcome — this is variance; (B) valid setup, bad execution — this is a process error; (C) invalid setup — this is an edge error. The classification changes everything about what comes next.

```
review(
  loss_1: category_A — valid setup, thesis broke, stopped out correctly
  loss_2: category_A — valid setup, market gapped through stop
  loss_3: category_B — moved stop lower under emotional pressure
  loss_4: category_C — entered without clear signal, chasing
  loss_5: category_B — sized too large after prior loss, revenge trade
  loss_6: category_C — different market regime, old signal not valid
)
→ distribution: 2A (variance), 2B (execution errors), 2C (edge errors)
```

---

## Step 4: expectancy — Recalculate whether edge still exists

Two edge errors are significant. Run the expectancy calculation on your last 50 trades, not just these six. A losing streak built on variance is survivable. A losing streak built on a degraded edge requires a different response.

```
expectancy(
  sample: last_50_trades,
  win_rate: 0.54,
  avg_win: 1.8R,
  avg_loss: 1.0R
)
→ (0.54 * 1.8) - (0.46 * 1.0) = 0.972 - 0.460 = +0.51R
→ edge STILL POSITIVE on full sample
→ conclusion: streak is variance + two execution errors, not broken edge
```

---

## Step 5: edge — Verify the signal conditions have not shifted

Even with positive expectancy over 50 trades, check whether market conditions have changed. An edge that worked in a trending regime may not work in a range-bound one. If regime has shifted, the edge needs to be re-validated before resuming.

```
edge(
  original_conditions: "trending, high-ADV breakouts in growth names",
  current_conditions: review(market_internals, breadth, VIX, sector_rotation),
  match: partial — market rotated to value, growth names underperforming
)
→ edge: CONDITIONALLY VALID — reduce universe to names still trending
```

---

## Step 6: discipline — Address the execution errors directly

Two of the six losses were execution errors. These are not market problems — they are process problems. Name the rule that was broken for each and write the corrective action explicitly before trading resumes.

```
discipline(
  error_1: "moved stop lower on loss_3 — rule: stops are not negotiable once set",
  correction_1: add pre-trade checklist item confirming stop is firm,

  error_2: "oversized on loss_5 after a loss — rule: size is fixed per system, never reactive",
  correction_2: size is calculated before entry, not adjusted based on prior trade outcome
)
→ corrective_rules: written and committed
```

---

## Step 7: size — Return at reduced size to rebuild confidence

Resuming at full size after a losing streak is how traders turn a drawdown into a disaster. Reduced size is not timidity — it is the correct calibration for a period when execution confidence is not yet restored.

```
size(
  normal_risk_per_trade: 1.0%,
  return_size: 0.5%,         // half-size until 3 consecutive wins at process level
  escalation_rule: "return to full size after 3 wins where execution rules were followed"
)
→ position_sizing: 0.5% until escalation criteria met
```

---

Six losses feel like a verdict. They are usually a sample. The critical work here is in Step 3 — the classification. Two losses to variance, two to execution errors, two to a shifted regime is not a crisis; it is a map. The streak ends not when the next trade wins, but when execution is clean and edge conditions are confirmed. Win or lose, a clean trade at half-size after this process is a recovery. A lucky full-size win after nothing changes is just the next chapter of the same streak.
