---
reviewed: 2026-11-24
---

# State Machine — Reasoning Pattern

## Pattern
Structured progression through phases of understanding — only defined transitions are allowed, with guards and side effects at each boundary.

## Structure
```
Given: A process that moves through distinct phases, where only certain transitions are valid
Apply: Define states, valid transitions, guard conditions, and effects on entry/exit
Yield: Disciplined progression that prevents impossible states and makes the current phase explicit
```

## When to Use
- When a process has distinct phases that must occur in a controlled order
- When certain transitions are invalid and should be prevented (not just discouraged)
- When you need to know exactly what phase you're in at any moment
- When context (accumulated data) travels with the process through its phases

## How It Works
1. Define the states: what are the distinct phases of this process?
2. Define transitions: for each state, what events move you to which other states?
3. Define guards: conditions that must be true for a transition to be allowed
4. Define entry/exit effects: what happens when you enter or leave a state?
5. Carry context: mutable data that accumulates as you move through states
6. Send events: attempt transitions by sending events; invalid ones are rejected

## Example
You're managing a hiring process for a candidate:

**States:** applied, phone-screen, technical-interview, onsite, offer, hired, rejected

**Transitions:**
- applied + "schedule_screen" -> phone-screen (guard: resume reviewed)
- phone-screen + "pass" -> technical-interview (guard: screener recommends)
- phone-screen + "fail" -> rejected
- technical-interview + "pass" -> onsite (guard: score above threshold)
- technical-interview + "fail" -> rejected
- onsite + "pass" -> offer (guard: all interviewers approve)
- offer + "accept" -> hired (effect: trigger onboarding)
- offer + "decline" -> rejected (effect: send feedback request)
- offer + "negotiate" -> offer (self-transition, update context with new terms)

**Invalid transitions that are prevented:**
- You cannot go from "applied" directly to "offer" — skipping interviews is structurally impossible
- You cannot send "accept" when in "phone-screen" — that event isn't defined for that state
- machine.can("pass") returns false if the guard fails (score below threshold)

**Context travels with the machine:** { candidateName, scores: [], interviewerFeedback: [], salaryOffer: null }

## Failure Modes
- State explosion: too many states making the machine unmanageable
- Missing transitions: valid paths that weren't defined, trapping the process in a dead state
- Guard too strict: preventing valid transitions due to overly conservative conditions
- Context mutation bugs: effects that corrupt the traveling context
- Implicit states: real phases that exist in practice but aren't modeled, leading to workarounds

## Composes With
- **Matcher** — Events are matched to transitions based on current state
- **Result** — Transitions return Ok(newState) or Err(invalid transition)
- **Emitter** — Emit events on every transition for monitoring and logging
- **Validator** — Guards are validators that check whether a transition is allowed
- **Store** — The machine's context is a mini-store that updates through transitions

## Rules Proved (24 Nov 2026)
Proved in `proofs/lean/Uncode/Level3.lean` (`machine_*`) about a model; implementations are tested against them.
- **Only the moves on the map happen.** Anything else is refused, and a refusal changes nothing.
- **"May I?" and "do it" never disagree.**
- **Leave, act, arrive: in that order.**
- **Start somewhere on the map and you stay on the map.**
- **You can stop anywhere, write down where you are, and carry on later to the same end.**
- **A place with no way out is the end.**

## Antidote
State machines work when the process is truly sequential and the states are truly discrete. But many real processes are concurrent (multiple phases active simultaneously), continuous (gradual transitions, not discrete jumps), or emergent (the states aren't known in advance). Forcing a state machine on a fluid process creates artificial rigidity. If you find yourself adding states like "sort-of-in-review" or "between-phases," the process might not be a state machine.
