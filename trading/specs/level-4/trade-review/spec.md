---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: tap
---

# Trade-Review — L4 Trading Primitive

## Primitive
The systematic post-trade analysis pattern that evaluates process quality independently of outcome quality; the feedback mechanism that enables trading improvement.

## Role
Trade-review is the learning system of trading. Markets provide P&L as feedback, but P&L confounds process quality with randomness. Review separates them: a trade can have good process and bad outcome (ran a valid stop; the thesis was right but timing was off); or bad process and good outcome (violated the entry criteria; the trade won anyway). By evaluating process independently, review enables improvement that is robust rather than driven by recency bias. Without systematic review, traders repeat mistakes and attribute randomness to skill.

## Properties
- **Process-outcome separation** — the primary analytical distinction: evaluate the decision process separately from the trade's P&L outcome
- **Systematic structure** — review follows the same structure for every trade: setup, entry, management, exit; each phase is evaluated
- **Timeliness** — review should occur within 24 hours of trade close; emotional salience is still high, details are fresh
- **Written documentation** — unwritten reviews disappear; written reviews accumulate into a learning database
- **Sample aggregation** — individual reviews are valuable; patterns across many reviews are more valuable; review enables sample-level analysis

## Behavior
```
Given: a completed trade with full record (thesis, entry data, management actions, exit data, P&L)
Apply: evaluate each phase against pre-defined criteria:
       setup: was the setup fully formed? context appropriate?
       entry: did entry criteria all satisfy? size and stop correct?
       management: were all management decisions thesis-driven?
       exit: was exit triggered by correct criterion? was thesis assessment accurate?
Yield: process quality rating for each phase; specific improvement actions identified; trade record updated
```

## Interactions
- **thesis** — review evaluates whether the thesis was sound and whether thesis-break was identified correctly
- **trade** — trade-review is the terminal phase of the trade lifecycle
- **expectancy** — accumulated trade reviews produce the data for expectancy calculation
- **research-pipeline** — systematic review patterns feed back into strategy development

## Failure Modes
- **P&L-driven evaluation** — grading winning trades as "good process" and losing trades as "bad process" without genuine analysis
- **Review avoidance** — not reviewing losing trades; the most important reviews are the most frequently avoided
- **Criteria consistency** — applying different standards to winners and losers; a biased grading system produces biased learning
- **Documentation neglect** — reviewing verbally or mentally without writing; the learning evaporates with the trade's emotional salience

## Composes Into
- **performance-attribution** — aggregate review data enables attribution analysis
- **research-pipeline** — review findings drive strategy refinement and signal identification
- **process-over-outcome** — trade-review is the operational practice of the process-over-outcome philosophy

## uncode.it Analog
**tap** — Trade-review is a tap on the completed trade record: it observes the entire trade after completion, extracting information about process quality without changing the trade's outcome. Just as a tap on a computation's result can observe the output without modifying it, trade-review observes the trade's process and outcome without changing either, using the observation to improve future computations.
