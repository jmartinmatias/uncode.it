# How to Build a Trading System

> Solved with `pipe(edge, journal, signal, rule, backtest, risk, size, expectancy)`

A discretionary trader has been profitable for two years, but results are inconsistent — some months are excellent and some are inexplicably bad — and they cannot yet tell the difference between skill and luck.

---

## Step 1: edge — Articulate the source of your advantage in plain language

Systematization starts with honesty about what you actually do. Write down, in one paragraph, why you make money — not what patterns you trade, but why the market pays you to trade them. If you cannot write this paragraph, you do not yet have a system; you have a series of incidents.

```
edge(
  hypothesis: "I profit by entering momentum breakouts in large-cap tech after earnings compression, when short interest is elevated and volume confirms",
  mechanism: "forced short covering amplifies the breakout move",
  precondition: "only works in risk-on regimes with positive market breadth"
)
→ edge: STATED — now needs validation
```

---

## Step 2: journal — Mine past trades for the real pattern

Pull every trade from the past two years. For each, record the setup conditions, the entry, the outcome, and — critically — whether the edge conditions you stated in Step 1 were actually present. This is where the inconsistency gets explained.

```
journal(
  trades: all_trades_last_24_months,
  tag_each: {
    edge_conditions_met: boolean,
    regime: risk_on | risk_off | neutral,
    short_interest: high | medium | low,
    volume_confirmation: true | false
  }
)
→ dataset: 148 trades tagged
```

---

## Step 3: signal — Extract the precise observable conditions that precede wins

Split the tagged dataset by outcome. What observable conditions were present before the winning trades that were absent before the losing ones? The signal is the intersection of "edge conditions met" and "observable at time of entry."

```
signal(
  winning_trades: 84,
  losing_trades: 64,
  common_conditions_in_winners: [
    short_interest > 15%,
    breakout_volume > 2x_average,
    SPY_above_50d,
    earnings_compression >= 3_weeks
  ]
)
→ signal_definition: all 4 conditions required for valid entry
```

---

## Step 4: rule — Translate each signal condition into a binary rule

A rule is a signal with a threshold. Discretionary traders make money when they follow their instincts and lose when those instincts drift. Rules codify the instincts so they cannot drift. Every rule must be statable as: "IF [observable condition] THEN [action]."

```
rule([
  "IF short_interest > 15% AND breakout_volume > 2x AND SPY > 50d AND compression >= 3w → VALID_SETUP",
  "IF any condition fails → NO_TRADE",
  "IF regime = risk_off (VIX > 25 AND breadth < 40%) → PAUSE_SYSTEM",
  "IF stop hit → EXIT_NO_OVERRIDE",
  "IF target reached → EXIT_OR_TRAIL per position management rules"
])
→ ruleset: 5 rules, each binary, each testable
```

---

## Step 5: backtest — Test the rules against historical data, not memory

Memory is a poor backtest engine. It overweights recent wins, smooths over the painful losses, and cannot calculate expectancy. Run the rules mechanically against historical data and accept what the data says, not what you remember.

```
backtest(
  rules: ruleset_v1,
  dataset: historical_prices_2020_2024,
  universe: SP500_large_cap_tech,
  method: walk_forward               // avoid look-ahead bias
)
→ trades_generated: 112
→ win_rate: 0.58
→ avg_win: 2.1R
→ avg_loss: 1.0R
→ max_drawdown: 8.4R over 14 trades
→ regime_off_performance: -0.3R expectancy  // regime filter confirmed necessary
```

---

## Step 6: risk — Define the system-level risk constraints

A trading system without risk constraints is a strategy waiting to blow up. Set the conditions under which the system pauses, reduces size, or shuts down entirely — before those conditions occur.

```
risk(
  max_daily_loss: 2R,              // halt trading for the day if hit
  max_weekly_loss: 4R,             // reduce to half-size for remainder of week
  max_drawdown_pause: 8R,          // full stop — review before resuming
  regime_filter: "pause when VIX > 25 AND SPY breadth < 40%"
)
→ risk_constraints: encoded into system rules
```

---

## Step 7: size — Encode position sizing as a formula, not a judgment

The discretionary trader's inconsistency often lives here — some positions are large because of conviction, others small because of recent losses. The system fixes this. Size is a function of account equity and stop distance, applied identically every time.

```
size(
  formula: "risk 0.75% of account equity per trade",
  account: 100_000,
  risk_per_trade: $750,
  stop_distance: variable_per_setup,
  shares: floor(750 / stop_distance_in_dollars)
)
→ sizing: deterministic, conviction-independent
```

---

## Step 8: expectancy — Validate the system before committing real capital

Run the final expectancy calculation on the backtest results and confirm it survives the regime filter, the risk constraints, and realistic slippage. If it does not, go back to Step 3. If it does, the system is ready for live paper trading before full deployment.

```
expectancy(
  win_rate: 0.58,
  avg_win: 2.1R,
  avg_loss: 1.0R,
  slippage_adjustment: -0.05R per trade
)
→ (0.58 * 2.1) - (0.42 * 1.0) - 0.05 = 1.218 - 0.420 - 0.050 = +0.748R per trade
→ system: VALID — proceed to paper trading for 30 days minimum
```

---

The transition from discretionary to systematic is not a loss of craft — it is the encoding of craft. The edge was already there; the journal proved it. The rules are not constraints on intuition; they are intuition made durable. A system built this way will underperform the trader's best months and outperform their worst — and across a full year, that asymmetry is the entire game.
