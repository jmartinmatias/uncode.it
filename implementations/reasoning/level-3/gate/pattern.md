---
reviewed: 2026-11-22
---

# Gate — Reasoning Pattern

## Pattern
Before acting, name the rule that covers the action and ask whether it allows it now. If the rule wants a second person, stop and wait for them. Act only on "allowed", and write down that you did.

## Structure
```
Given: [a set of rules + the log so far + an action someone wants to take]
Apply: [record the request under its rule; if the rule needs approval, wait for a record from a permitted other actor; then record done]
Yield: [a log in which every completed action is preceded by its request and, where the rule asks, an approval by someone else]
```

## When to Use
- The action is hard to undo or spends something: money, data, a message in someone's name.
- The actor is an agent and a person must stay answerable for a class of actions.
- A regulator or customer may later ask "who allowed this".

## Composition
- Built from level 2 `record`: every request, approval, denial and completion is a record.
- Feeds agents: a tool call becomes request, then (if needed) approval, then done.

## Failure Modes
- **Acting first, asking after.** The log then shows the approval after the action, or no request at all.
- **Approving yourself under another name.** The gate compares names. Two names for one actor defeat it; signatures do not have this hole.
- **One rule for everything.** A rule so broad that it never asks for approval is no gate.
- **Taking a copy for the log.** The start of one log, copied into a new empty log with its approvals, reads "allowed" there too: every log starts from the same place. A signature does not show it.
- **A yes that never ends.** Given once and used weeks later, it stands for something the person no longer sees.
- **Reading "allowed" as "wise".** The gate checks that the rule was followed, not that the rule is good.

## Antidotes
- Make the gate the only path to the tool, not a step the actor remembers.
- Give each actor one identity and sign with it.
- Name in the rules the one log they are for, have every request carry the stamp of its rule, and give every new log a new name. Get the name from whoever promised you the log, not from the log. Rules with another name then refuse the copy, where the request or its approval is signed. Under the same name only the head of the log, kept elsewhere, tells the two apart, and only once the log has gone on past the copy.
- Give a yes an end, signed with it, and let a no take it back until the action starts.
- Replay old logs against new rules when rules change, to see what would no longer pass.
