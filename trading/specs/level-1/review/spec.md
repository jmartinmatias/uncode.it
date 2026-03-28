---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: tap
---

# Review — L1 Trading Primitive

## Primitive
Post-trade analysis of what happened, why, and what the trade reveals about the strategy and the trader's process; distinguishes outcome quality from process quality.

## Role
Review is the learning mechanism of trading. Markets provide P&L as feedback, but P&L conflates process quality with randomness — a good process can produce a losing trade; a bad process can produce a winning trade. Review separates the two: was the setup valid? Was entry criteria satisfied? Was sizing correct? Was the stop appropriate? Was exit triggered by criteria or by emotion? By evaluating process independently of outcome, review enables improvement that is robust rather than driven by recent results.

## Properties
- **Process focus** — evaluates the decision process, not just the outcome; good process on a losing trade is a good review finding
- **Timeliness** — review should occur shortly after trade close, while details are fresh
- **Objectivity requirement** — review is invalidated by motivated reasoning; the goal is accurate assessment, not self-justification
- **Pattern identification** — individual trade reviews accumulate into pattern identification across many trades
- **Documentation** — review findings are only useful if documented; undocumented reviews disappear with the trade's emotional salience

## Behavior
```
Given: a completed trade with entry/exit prices, sizing, stop placement, and documented thesis
Apply: evaluate each phase (setup, entry, management, exit) against pre-defined criteria
       rate process quality independently of outcome
       identify specific process errors and specific process successes
Yield: documented assessment; process improvement actions; pattern data for aggregate analysis
```

## Interactions
- **thesis** — review evaluates whether the thesis was sound and whether the exit was appropriate relative to thesis state
- **trade** — review is the post-completion phase of the trade lifecycle
- **P&L** — P&L is one input to review but is not the primary evaluation criterion
- **expectancy** — accumulated reviews produce the data for expectancy calculation
- **edge** — systematic review patterns reveal whether stated edge is actually being executed

## Failure Modes
- **Outcome attribution** — attributing winning trades to skill and losing trades to bad luck without distinguishing process quality
- **Review avoidance** — not reviewing losing trades due to emotional discomfort; the most important reviews are avoided
- **Process-outcome confusion** — changing the process based on a single outcome rather than on a significant sample of process evaluations
- **Document neglect** — reviewing mentally without recording; the same errors recur because they are never documented

## Composes Into
- **trade-review** — the formalized pattern of per-trade review
- **research-pipeline** — systematic review feeds back into strategy improvement
- **performance-attribution** — aggregate review data enables attribution analysis

## uncode.it Analog
**tap** — Review is tap applied to the completed trade record: it observes the full trade history without modifying it, extracting information about process quality and outcome. Just as tap observes values flowing through a computation without changing them, review observes the trade that has already completed, extracting learning signals without retroactively changing the trade's outcome. The value of the tap is in what it reveals about the system, not in the individual observation.
