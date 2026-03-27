---
reviewed: 2026-03-27
---

# Tap — Reasoning Pattern (Level 1)

## Pattern
Observe and record an intermediate result within a reasoning pipeline without altering the result that flows to the next step.

## Structure
```
Given: [a value flowing through a pipeline + an observation function]
Apply: [observe/record the value; discard the observation's output]
Yield: [the original value, unchanged, continuing downstream]
```

## When to Use
- When debugging a reasoning chain: "What's the state at this point?"
- When creating an audit trail of how a decision was reached
- When monitoring for anomalies without disturbing the flow
- When teaching: narrate each step of the process as it happens

## How It Works
1. Insert a tap at the desired point in a pipeline
2. The tap receives the current value and performs a side-channel operation (log, record, alert)
3. The tap's own output is ignored
4. The original value continues to the next pipeline step as if the tap weren't there

## Example
An investment committee reviews a deal. Pipeline: Gather data, tap (record the raw data for compliance), Analyze risk, tap (log the risk score for the audit trail), Make recommendation. The taps create a verifiable record at each stage without influencing the analysis. If the deal is later questioned, the audit trail shows exactly what information was available at each decision point.

## Failure Modes
- Observer effect: the act of recording changes how people reason (knowing you're being audited changes your answers)
- Over-tapping: so much logging that the signal is buried in meta-data
- Tapping without reviewing: creating records nobody reads
- Letting tap results leak into the main flow (tap returns the value unchanged — always)

## Composes With
- **pipe**: Tap is designed for insertion between pipeline stages
- **guard**: Tap to observe, then guard to validate
- **try-catch**: If a tap's side effect fails, catch it so it doesn't break the pipeline
- **identity**: Tap is identity with a side channel

## Antidote
**not** — When tap reveals comfortable patterns, not challenges you to question what you're observing instead of just recording it.
