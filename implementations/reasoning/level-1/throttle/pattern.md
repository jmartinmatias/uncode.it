---
reviewed: 2026-11-24
---

# Throttle — Reasoning Pattern

## Pattern
Limit how often you act, ensuring you respond at most once per defined interval regardless of how many inputs arrive.

## Structure
```
Given: [a stream of inputs + a minimum interval between responses]
Apply: [respond to the first input; ignore subsequent inputs until the interval passes]
Yield: [regularly spaced responses, never exceeding the defined rate]
```

## When to Use
- When continuous inputs demand responses but you have limited capacity
- When stakeholders request updates: provide them at a sustainable cadence, not on every change
- When decision fatigue from too-frequent choices needs to be managed
- When "check in periodically" is better than "monitor constantly"

## How It Works
1. When the first input arrives, respond immediately
2. Start a cooldown timer for the defined interval
3. Ignore any inputs during the cooldown period (or queue the last one for trailing edge)
4. When the cooldown expires, the next input gets a response
5. This guarantees a maximum response rate, preventing overwhelm

## Example
A CEO gets real-time dashboards of every metric. Throttled approach: review metrics once per week, not every hour. Monday's review informs decisions. New data arriving Tuesday through Sunday is not ignored — it accumulates — but the response rate is throttled to weekly. This prevents whiplash from reacting to daily fluctuations while ensuring consistent attention.

## Failure Modes
- Throttling too aggressively: missing genuinely urgent inputs that needed immediate attention
- Not distinguishing between routine and critical inputs (critical should bypass the throttle)
- Interval too long: the world changes faster than you respond
- Interval too short: throttle provides no actual relief

## Composes With
- **debounce**: Debounce waits for calm; throttle ensures regularity — use both for different input types
- **filter**: Before throttling, filter out inputs that aren't worth responding to at all
- **guard**: Check if the input is critical enough to bypass the throttle
- **timeout**: If throttled responses are also time-bounded, you get regular, bounded check-ins

## Concurrent & Async Execution
Throttle enforces a rate limit on execution. In concurrent contexts:

- **Leading edge (default)**: The first input in a window executes immediately. Subsequent inputs during the cooldown are dropped (or queue the last one for trailing execution). This gives responsive first reactions with rate-limited follow-ups.
- **Trailing edge**: Only the last input in a window executes, at the end of the cooldown. This is debounce with a hard maximum wait — the response is always delayed by at most one interval.
- **Dropped inputs**: Unlike debounce (which always processes the latest), throttle may permanently drop inputs that arrive during cooldown. If no input can be safely dropped, throttle is the wrong primitive — use a queue instead.
- **Critical bypass**: Throttle should always allow a bypass mechanism for critical signals. An emergency that arrives during cooldown must not be silently dropped. Compose throttle with a guard that routes critical inputs directly, bypassing the rate limit.

## Rules Proved (24 Nov 2026)
Proved in `proofs/lean/Uncode/Level1.lean` (`throttle_*`) on a model; implementations are tested against them.
- **Never act twice within one interval.** This holds whatever arrives and in whatever order; it is the whole point.
- **Act on the first input at once**, then ignore the rest of the interval.
- **If you also act at the end of the interval, act on the last input that arrived, once**, and count that action as the start of the next interval.
- **Cancelling drops what was waiting. It does not let the next input through early.**
- **Never act more often than you were asked, and only on something that was actually sent.**
- **Unlike debounce, new inputs do not push the end of the interval back.** A steady stream still gets through once per interval; with debounce it would never get through.

## Antidote
**debounce** — When throttle's regular cadence misses the natural rhythm of the input, debounce adapts to the input's own settling pace.
