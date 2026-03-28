# How to Manage an Open Position

> Solved with `pipe(stop, target, trail, size, thesis, exit, discipline)`

A trade entered three days ago is up 1.8R, but the last two candles are showing a bearish reversal pattern on elevated volume — the question is no longer whether to hold, but how to hold and when to let go.

---

## Step 1: stop — Reassess invalidation at the current price

The original stop was set at entry. The market has moved. The thesis has either strengthened or it has not — either way, the stop belongs where the thesis is now false, not where it was false three days ago.

```
stop(
  original: 47.20,
  current_price: 52.40,       // +1.8R from entry at 49.50
  thesis_invalidation: below_breakout_base,
  new_stop: 50.10             // just below prior support formed during the move
)
→ stop raised: original risk eliminated, position now risk-free minimum
```

---

## Step 2: target — Identify where the thesis completes

A trade without a target is a position without an endpoint. The target is not wishful thinking — it is the price at which the thesis has been fully expressed. Holding past it is a different trade with a different thesis.

```
target(
  thesis_completion: measured_move_from_breakout + prior_resistance_level,
  price: 56.80,
  distance_from_current: +4.40 or +2.0R remaining
)
→ target_set: 56.80
```

---

## Step 3: trail — Tighten the stop as the position extends

A trail is a moving stop that locks in profit as the trade works. It is not set to maximize gain — it is set to prevent a winner from becoming a loser. The trail rules should be defined before the trade is in motion, not invented in real time.

```
trail(
  method: "move stop to breakeven +0.5R once trade hits +1R; step to +1R once trade hits +2R",
  current_gain: 1.8R,
  trail_stop: 50.70           // locking in +0.6R
)
→ minimum outcome: +0.6R regardless of what happens next
```

---

## Step 4: size — Consider trimming into strength

Full size is appropriate when the thesis is fully intact. Partial size is appropriate when the thesis is intact but price is extended or showing early reversal signals. Trimming is not defeat — it is calibration.

```
size(
  current: 400 shares,
  signal: bearish_reversal_pattern + elevated_volume,
  action: trim 50% at market,
  remaining: 200 shares on trail
)
→ partial_exit: 200 shares at 52.40 = +$1,160 realized
→ runner: 200 shares targeting 56.80 with stop at 50.70
```

---

## Step 5: thesis — Check whether the thesis is still intact

Price action showing reversal is not the same as thesis invalidation. The question is precise: is the original belief that drove the entry still operative? If yes, the reversal is noise. If no, the remaining position should be exited regardless of P&L.

```
thesis(
  original: "buyers accumulating above 200-day, breakout confirmed by volume",
  current_check: {
    price_above_200d: true,
    volume_trend: declining,
    reversal_pattern: bearish_engulfing_day_2
  }
)
→ thesis: INTACT but weakening — maintain runner, do not add
```

---

## Step 6: exit — Know the exact conditions that trigger full exit

An exit is not a feeling. It is a condition. Define the exact event that closes the remaining position: trail hit, thesis break, or target reached. Ambiguity here is where profits leak.

```
exit(
  conditions: [
    trail_stop_hit(50.70) → close_all,
    thesis_break(price_below_200d) → close_all,
    target_reached(56.80) → close_all
  ],
  current_status: HOLDING — none triggered
)
→ exit: PENDING
```

---

## Step 7: discipline — Do not override the rules you set

The hardest moment in position management is when the trade is going against you and you want to give it "just a little more room." Discipline is the commitment to the rules made when thinking was clearest — before P&L had an emotional charge.

```
discipline(
  rule: "trail stop is not negotiable once set",
  temptation: "the stock might recover — it's only a two-day pullback",
  action: hold_rules → do_not_move_stop_lower
)
→ if trail_stop hit: exit executed without override
```

---

The most important decision in this scenario was made before the stock moved — the trailing stop rules set in Step 3. Everything after that is mechanical. The trim in Step 4 reduces emotional exposure so the runner can be held without distress. A position managed this way has a defined floor, a defined ceiling, and a decision tree that runs itself. The trader's job is not to be clever; it is to not interfere.
