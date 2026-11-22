---
reviewed: 2026-11-22
---

# Record — Reasoning Pattern

## Pattern
Before acting, write down who is acting, what they are about to do, which rule allows it, and when. Add it to a log that shows edits. Then act.

## Structure
```
Given: [a log of decisions so far + an action about to be taken]
Apply: [state who, what, rule and when; refuse if any is missing or the time is before the last entry; append]
Yield: [a longer log, and a receipt: how many decisions, from when to when, and the log's fingerprint]
```

## When to Use
- An agent takes an action a person may later have to explain: a refund, a deletion, a message sent in someone's name.
- A rule says "X is allowed when Y": the record names that rule, so the reviewer can check Y.
- Work passes between agents or between an agent and a person: each hand-off is a record.

## Composition
- Built from level 1 `chain` (the log shows edits) and level 0 `hash` (the receipt's fingerprint).
- Feeds an approval step: an approval is a record whose `what` names the decision it approves.

## Failure Modes
- **No rule named.** "Because it seemed right" is not a rule. If no rule applies, the record cannot be written and the action should not happen.
- **Recording after acting.** If the action fails halfway, the log shows nothing. Record first.
- **Trusting the stated time or actor.** The record holds what the writer claimed. It stops back-dating before the previous entry, nothing more.
- **Detail as a dumping ground.** Put in what a reviewer needs to redo the decision, not everything at hand.

## Antidotes
- Make the rule id a required input of every acting step.
- Hand the receipt to a second party at each milestone.
- Have a different actor write the approval record than the one who wrote the request.
