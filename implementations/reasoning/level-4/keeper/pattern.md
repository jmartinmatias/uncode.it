---
reviewed: 2026-11-23
---

# Keeper — Reasoning Pattern

## Pattern
Give a shared record one home and one way in. Whoever wants to add to it loads it, checks it has not been cut, adds one step, and puts it back, while nobody else writes.

## Structure
```
Given: [a record kept somewhere durable + several parties who add to it at different times]
Apply: [take the pen; load and check; add one step under the rules; put it back whole; hand the pen on]
Yield: [one record everyone can read and continue, with no step lost or half written]
```

## When to Use
- A decision process outlives any one session: a request today, an approval tomorrow, the action the day after.
- Several agents, or agents and people, write to the same record.
- An action on the outside world must not be repeated after an interruption.

## Composition
- Built from level 3 `gate` (which steps are allowed) and the level −1 clock, files and signing key.
- Used by tools that put a real action behind a gate, and by agents that pause for a person.

## Failure Modes
- **Two pens.** Two writers each load, each add, each save: one step is lost. Take turns.
- **Acting before writing.** If the action runs before "start" is saved, an interruption leaves no trace and the action is repeated.
- **Breaking a lock to get on with it.** A lock left behind means a writer died mid-step. Look at the record first.
- **One copy.** A record kept in one place can be cut by whoever keeps it. Give the head to someone else.
- **Two records of the same thing.** When two parties far apart each keep their own copy and add to it, the copies cannot be put back together. Let one keep the record; the others hand in slips.

## Rules Proved (24 Nov 2026)
Proved in `proofs/lean/Uncode/Level4.lean` (`keeper_*`) on small models; implementations are tested against them.
- **The book's dates never go backwards,** even if the clock on the wall does.
- **Every note handed in is copied into the book once, at the end.** Handing the same note in again changes nothing.
- **A thing is done to the outside world at most once.** If you were interrupted in the middle, you do not try again: you go and look.
- **If you say a failed try leaves no mark, you may try a few times,** and never more than you said.
- **One pen.** With it, nobody's line is lost; without it, two people writing at once lose one.

## Antidotes
- Write "start", save, then act; write the outcome after.
- When a step was started and nobody knows how it ended, ask a person; never retry on a guess.
- Push the record somewhere its keeper cannot rewrite.
