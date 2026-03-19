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

## Antidote
**throttle** — When debouncing means you never respond because input never stops, throttle guarantees you respond at regular intervals.
