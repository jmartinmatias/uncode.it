---
reviewed: 2026-11-24
---

# Debounce — Reasoning Pattern

## Pattern
Wait for input to settle before committing to a response — only react to the final signal in a burst of changes, not every intermediate one.

## Structure
```
Given: [a stream of rapidly changing inputs + a waiting period]
Apply: [reset the timer with each new input; only process the last one after silence]
Yield: [a response to the final, settled input — not to every fluctuation]
```

## When to Use
- When reacting to every change would be wasteful or destabilizing (every new email doesn't warrant a priority shift)
- When inputs are noisy and you need the signal to stabilize before responding
- When premature reaction to partial information causes more harm than waiting
- When "sleeping on it" is the right strategy because the situation is still evolving

## How It Works
1. An input arrives — start a mental timer
2. If another input arrives before the timer expires, restart the timer
3. Only when no new input has arrived for the full waiting period do you act
4. You act on the most recent input, ignoring all the intermediate ones

## Example
Your team is debating a feature's scope in a Slack thread. Messages are flying: "Add X!" "No, remove Y!" "What about Z?" Debouncing means: wait until the thread goes quiet for an hour. Then read the final state of the discussion and respond to that — not to each individual message. The settled position after discussion is more valuable than any mid-debate opinion.

## Failure Modes
- Waiting so long that opportunities expire (timer too long)
- Never acting because input never fully settles (need a maximum wait, like timeout)
- Debouncing when immediate response is critical (emergency situations)
- Confusing debounce with procrastination — debounce is active waiting with a trigger, not avoidance

## Composes With
- **throttle**: Debounce waits for calm; throttle limits frequency — different rhythm controls
- **timeout**: Put a maximum cap on how long you'll wait for input to settle
- **tap**: Log each input as it arrives (even though you won't act on most of them)
- **pipe**: Debounce is an input-conditioning step before the main pipeline

## Concurrent & Async Execution
Debounce manages a timer that resets with each incoming signal. In concurrent contexts this has specific implications:

- **Timer ownership**: The debounce holds a single pending execution. Each new input cancels the previous pending execution and schedules a new one. There is never more than one pending execution at a time.
- **The executed value is always the most recent input** — not an aggregate, not the first, not a random one. The intermediate inputs are permanently discarded.
- **Maximum wait cap**: In practice, debounce should be composed with a timeout that sets an upper bound on how long any input can be delayed. Without a cap, a continuously arriving stream means the debounced action never fires.
- **Leading vs trailing edge**: Two variants exist. Trailing-edge (default): fire after the quiet period ends. Leading-edge: fire immediately on the first input, then suppress subsequent inputs for the quiet period. Leading-edge debounce gives immediate feedback on the first signal while still preventing floods.

## Rules Proved (24 Nov 2026)
Proved in `proofs/lean/Uncode/Level1.lean` (`debounce_*`) on a model; implementations are tested against them.
- **Act once per burst, on the last input.** Earlier inputs of the same burst are replaced, not queued.
- **Wait the full quiet period after the last input**, not after the first. Each new input restarts the wait.
- **Never act more often than you were asked.** One input gives at most one action.
- **Never act on something nobody sent.** What you act on is exactly one of the inputs.
- **Cancelled means nothing happens.** Flushed means it happens now, once, and not again later.
- **If you answer the first input at once (leading), still answer the last one when the burst ends**, and skip the ones between.
- **Inputs far enough apart are separate bursts**: each one gets its own action.

## Antidote
**throttle** — When debouncing means you never respond because input never stops, throttle guarantees you respond at regular intervals.
