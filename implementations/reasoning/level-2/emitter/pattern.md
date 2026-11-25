---
reviewed: 2026-11-24
---

# Emitter — Reasoning Pattern

## Pattern
Broadcasting a conclusion to all interested parties — decoupling the act of concluding from the act of responding to conclusions.

## Structure
```
Given: A conclusion, observation, or state change that multiple downstream processes care about
Apply: Emit the event to all registered listeners without knowing or caring what they do with it
Yield: Decoupled communication where the source of insight doesn't need to manage every consequence
```

## When to Use
- When a single insight triggers multiple independent responses
- When the producer of information shouldn't need to know all its consumers
- When you want to add new responses to an event without modifying the source
- When different aspects of a problem need to react to the same trigger independently

## How It Works
1. Identify the event: something happened or was concluded
2. Emit it with relevant context — broadcast, don't target
3. Listeners independently decide how to respond — the emitter doesn't orchestrate
4. New listeners can be added or removed without changing the emission logic

## Example
You're a team lead and you just learned the project deadline moved up by two weeks.

- **Without emitter-thinking:** You personally go to the designer, then the backend engineer, then the QA lead, then the PM, tailoring each conversation, managing each response.
- **With emitter-thinking:** You announce the change once in the team channel with all relevant context. The designer independently adjusts their design timeline. The backend engineer re-prioritizes their backlog. QA starts planning compressed test cycles. Each responds based on their own expertise. You don't micromanage each reaction.

The "once" variant: a new team member asks to be notified when the next deployment happens. You register them for that event once — after it fires, they're automatically unsubscribed.

## Failure Modes
- No listeners: emitting into the void — the conclusion goes nowhere because nobody is listening
- Listener explosion: too many reactions to every event, causing cascading complexity
- Order dependence: assuming listeners fire in a specific order when they shouldn't
- Feedback loops: listener A emits an event that triggers listener B, which emits an event that triggers listener A

## Composes With
- **Stream** — A series of emissions becomes a stream that can be filtered, mapped, and consumed
- **Filter** — Listeners can filter which events they actually respond to
- **Circuit breaker** — If listeners keep failing, stop emitting to them temporarily
- **Batch** — Accumulate emissions and process them as a group instead of one at a time

## Rules Proved (24 Nov 2026)
Proved in `proofs/lean/Uncode/Level2.lean` (`emitter_*`) about a model; implementations are tested against them.
- **Everyone who asked is told, in the order they asked.** Nobody else is.
- **"Tell me once" means once.** Not twice, even if being told makes the same thing happen again.
- **"Stop telling me" holds from then on**, whatever happens later, and affects no one else.
- **"Tell me everything" means every event, once each.** Not skipped on one path, not doubled on another.
- **One listener who fails does not silence the rest.**
- **Announcing to an empty room is harmless.**

## Antidote
When everything becomes an event, nothing is a decision. Emitter-thinking can diffuse responsibility — if everyone is merely reacting to events, nobody is directing. For situations that need coordinated, sequential action, use pipeline or state-machine instead.
