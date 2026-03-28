---
reviewed: 2026-03-27
---

# Tap — Reasoning Pattern

## Pattern
Observe your reasoning process at a specific point without altering the thought that flows through.

## Structure
```
Given: [a thought or conclusion moving through a reasoning chain]
Apply: [observe, note, or record it — without changing it]
Yield: [the original thought, unchanged, continuing downstream]
```

## When to Use
- When you want to check your reasoning at an intermediate step without disrupting the chain
- When journaling or rubber-duck debugging: articulate a thought to understand it, then continue
- When you need an audit trail of how a conclusion was reached
- When teaching: narrate the reasoning process without altering it

## How It Works
1. At a specific point in your reasoning chain, pause
2. Observe and record the current state (write it down, say it aloud, note the intermediate conclusion)
3. Do not modify the thought based on the observation
4. Let the original thought continue to the next reasoning step

## Example
Debugging a business decision: "Revenue is down 10%." Tap: write that down. "Possible causes: churn, seasonality, pricing." Tap: write those down too. "Most likely: seasonality based on last year's pattern." Tap: record the conclusion and the evidence. At each step you observed without changing the reasoning. Later, you can review the trail to check for errors.

## Failure Modes
- Letting observation alter the thought (the observer effect in reasoning)
- Tapping so frequently that the meta-cognition overwhelms the actual thinking
- Using tap to procrastinate: endlessly monitoring without progressing
- Mistaking observation for validation — "I noticed this thought" does not mean "this thought is correct"

## Composes With
- **pipe**: Tap is most powerful inside a pipeline, providing visibility at each stage
- **identity**: Tap is identity plus a side-channel observation
- **compose**: Insert taps between composed steps for debugging

## Antidote
**not** — When tap reveals you've been observing without challenging, not forces you to question what you see instead of just recording it.
