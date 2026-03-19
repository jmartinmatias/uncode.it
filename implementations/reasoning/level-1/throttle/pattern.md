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

## Antidote
**debounce** — When throttle's regular cadence misses the natural rhythm of the input, debounce adapts to the input's own settling pace.
