# How to Evaluate a Trade Setup

> Solved with `pipe(edge, thesis, signal, stop, size, risk, entry, expectancy)`

A liquid equity is compressing near a multi-week resistance level with rising volume — it looks like a breakout setup, but looking and being are different things.

---

## Step 1: edge — Identify what gives you the advantage

Before asking "should I trade this?", ask "why would this trade pay me?" Edge is the structural reason outcomes are non-random. Without naming it, you are gambling with extra steps.

```
edge(setup) → "compression breakouts in high-ADV names after 3+ weeks of range tend to follow through 60% of the time with 2:1 average R"
```

---

## Step 2: thesis — State the single belief the trade depends on

A thesis is the one thing that must be true for the trade to work. If you cannot state it in one sentence, you do not have a thesis — you have a hope.

```
thesis("buyers are accumulating above the 200-day and will push through resistance when volume confirms")
→ invariant held until market falsifies it
```

---

## Step 3: signal — Wait for the observable trigger

The thesis describes why. The signal describes when. A setup without a signal is a thesis without a trigger — you enter too early, absorb noise, and stop out before the move.

```
signal(
  observe(price, volume, time),
  condition: close > resistance_level AND volume > 1.5x_average
)
→ trigger: ACTIVE | INACTIVE
```

---

## Step 4: stop — Define invalidation before entry

The stop is not a loss limit. It is the price at which the thesis is false. Place it where the market tells you the setup is broken, not where your account tells you it hurts.

```
stop(
  invalidation_price: below_compression_low,
  reason: "thesis broken — buyers did not hold the range"
)
→ stop_price: 47.20
```

---

## Step 5: size — Derive position size from the stop, not from conviction

Conviction is not capital. Size is derived from the distance to the stop and the maximum acceptable risk per trade. This is the only variable you fully control.

```
size(
  account: 100_000,
  risk_per_trade: 0.01,        // 1% of account = $1,000 at risk
  entry: 49.50,
  stop: 47.20                  // distance = $2.30
)
→ shares: floor(1000 / 2.30) = 434 shares
```

---

## Step 6: risk — Verify the position fits your portfolio risk

A trade that passes individual sizing can still fail portfolio-level risk constraints. Check gross exposure, correlation to existing positions, and sector concentration before entry.

```
risk(
  new_position: 434 * 49.50,
  portfolio_gross: 340_000,
  correlated_positions: [XLK_long, NVDA_long]
)
→ total_tech_exposure: 42% — WARNING: above 30% sector cap
→ reduce size or defer entry
```

---

## Step 7: entry — Execute at the signal, not before it

Entry is the mechanical consequence of signal. Once signal fires and risk passes, the entry is not a decision — it is an execution. Hesitating here is second-guessing the process.

```
entry(
  trigger: signal.ACTIVE,
  type: limit,
  price: 49.60,               // slight buffer above resistance
  size: 400                   // adjusted for sector cap
)
→ order_submitted
```

---

## Step 8: expectancy — Confirm the trade has positive expected value

Expectancy is the final check. A real edge produces positive expected value when you multiply win rate by average win and subtract loss rate by average loss. If it does not, the setup is not worth taking regardless of how it looks.

```
expectancy(
  win_rate: 0.60,
  avg_win: 2.0R,
  loss_rate: 0.40,
  avg_loss: 1.0R
)
→ (0.60 * 2.0) - (0.40 * 1.0) = 1.20 - 0.40 = +0.80R per trade
→ TAKE THE TRADE
```

---

The signal is the last thing you look at, not the first. Most setups fail at Step 1 — there is no articulable edge — or at Step 6 — the portfolio cannot absorb it cleanly. Expectancy is the check that keeps you honest about whether your intuition matches the math. When all eight steps pass, execution becomes mechanical. That is exactly the point.
