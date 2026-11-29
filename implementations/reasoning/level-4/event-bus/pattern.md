---
reviewed: 2026-03-27
---

# Event Bus — Reasoning Pattern

## Pattern
Broadcast significant reasoning events so that multiple independent thinking processes can react without being directly coupled to each other.

## Structure
```
Given: [a significant development, conclusion, or change in one reasoning process]
Apply: [publish it as an event that any interested process can subscribe to]
Yield: [decoupled coordination — each subscriber reacts in its own way]
```

## When to Use
- When one insight should trigger multiple independent lines of thought
- When you want to avoid tightly coupling different reasoning processes together
- When building a thinking system where new analytical capabilities can be added without rewiring existing ones
- When coordinating group reasoning without a central controller

## How It Works
1. Define the event — a named signal carrying relevant context ("hypothesis.formed", "contradiction.found")
2. Publish the event to the bus — the publisher doesn't need to know who's listening
3. Subscribers that match the event pattern receive it and act independently
4. Each subscriber processes the event in its own way — one might validate, another might extend, another might archive
5. Responses can be collected via request-reply when coordination is needed

## Example
During a product strategy session, someone identifies a new competitor. This event — "competitor.identified" — broadcasts to multiple processes simultaneously: the market analysis process updates its landscape model, the product team reviews feature differentiation, legal checks for IP conflicts, and finance re-runs pricing models. No single process needs to know about the others. Each reacts to the same event independently, and the organization's response is richer because of it.

## Failure Modes
- Event storms — too many events overwhelm subscribers and nothing gets processed well
- Hidden coupling — subscribers that secretly depend on each other's reactions to the same event
- Lost events — critical signals that no one subscribes to go unnoticed
- Ordering assumptions — subscribers assuming events arrive in a particular sequence when they don't

## Composes With
- **api-gateway**: Route events to appropriate handlers based on type
- **notification-system**: Translate important events into notifications for human attention
- **bug-detector**: Subscribe to events looking for patterns that indicate errors

## Antidote
**pipe** — When decoupled broadcast creates confusion about what happens in what order, switch to explicit sequential processing where each step directly feeds the next.

## Rules Proved (29 Nov 2026)
Proved in `proofs/lean/Uncode/Level4.lean` (`bus_*`) on a model; implementations are tested against them.
- **Say exactly what you listen for:** one star is one word, two stars are one word or more, and nothing else is a wildcard.
- **Everyone who listens hears every message for them, in the order sent;** someone who asked for one message hears one.
- **A message that cannot be handled is retried a set number of times, then set aside where it can be found.**

