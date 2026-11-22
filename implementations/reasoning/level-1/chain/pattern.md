---
reviewed: 2026-11-22
---

# Chain — Reasoning Pattern

## Pattern
Record each step of a piece of reasoning so that it carries a fingerprint of everything before it. A later reader can then tell whether any earlier step was changed after the fact.

## Structure
```
Given: [a history so far, summed up in one fingerprint + a new step]
Apply: [write the step down together with the fingerprint of the history before it; fingerprint the two]
Yield: [a longer history and its new fingerprint]
```

## When to Use
- A conclusion will be audited, and the auditor must see the steps in the order they were taken.
- Several agents add to one record and none of them should be able to quietly rewrite another's part.
- A decision depends on what was known at the time, not on what was learned later.

## Composition
- Built from level 0 `hash`: the seal of a link is the hash of the previous seal and the entry.
- Feeds the levels above: a decision record is an entry; an approval is an entry that names the head it approves.

## Failure Modes
- **Trusting a cut history.** A history with its newest steps removed still checks out. Compare its fingerprint with one kept elsewhere.
- **Reading validity as truth.** A valid chain says nobody edited the record. It does not say the entries were right when written.
- **Logging after the fact.** Steps written at the end, from memory, form a valid chain of a story, not of what happened.

## Antidotes
- Hand the head to a second party at each milestone.
- Write the entry before acting on it.
- Put who and when inside the entry; the chain does not add them.
