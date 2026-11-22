---
reviewed: 2026-11-22
---

# Hash — Reasoning Pattern

## Pattern
Reduce a thing to a short fingerprint so that "is it the same as before?" can be answered without comparing the whole thing.

## Structure
```
Given: [a document, a decision, a state of affairs]
Apply: [one fixed way of summarising it that depends on every part]
Yield: [a short mark; any change to the thing changes the mark]
```

## When to Use
- When you must later show that something was not altered: minutes, a signed-off plan, an audit record
- When two parties need to confirm they hold the same version without exchanging it
- When each record should seal the one before it, so history cannot be rewritten quietly

## How It Works
1. Fix the method before looking at the thing, and never change it
2. Make sure equal things get equal marks (the same content in another order is still the same content)
3. Record the mark somewhere the thing's author cannot reach

## Example
A board approves a 40-page policy. The secretary records its fingerprint in the minutes. Six months later someone claims a clause was always there; recomputing the fingerprint of the version on file settles it.

## Failure Modes
- A fingerprint that ignores part of the thing: changes there go unseen
- Keeping the mark next to the thing, where both can be replaced together
- Treating a matching fingerprint as proof the content is right; it only proves it is unchanged

## Composes With
- **equals**: equal things must have equal fingerprints
- **pair**: a record plus the fingerprint of the previous record is a chain
