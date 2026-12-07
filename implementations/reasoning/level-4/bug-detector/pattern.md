---
reviewed: 2026-03-27
---

# Bug Detector — Reasoning Pattern

## Pattern
Continuously monitor an ongoing reasoning process for signs of error, degradation, or inconsistency, and raise alerts before conclusions are reached.

## Structure
```
Given: [an active reasoning process producing intermediate results]
Apply: [check each result against known error patterns and health rules]
Yield: [an alert if a flaw is detected, or a clean signal if reasoning is healthy]
```

## When to Use
- When engaged in long chains of reasoning where early errors compound
- When the stakes are high enough that catching mistakes mid-process matters
- When you suspect motivated reasoning or cognitive bias is creeping in
- When monitoring a group discussion for logical drift

## How It Works
1. Define the "health rules" — what does sound reasoning look like for this domain?
2. At each step, run the current output against those rules
3. If a rule is violated, classify severity: warning (possible issue), critical (definite flaw)
4. On critical detection, pause the reasoning process and surface the problem
5. After correction, resume monitoring — and check if the fix introduced new issues

## Example
You're building a business case with projections. Bug detector checks each step: "Revenue grows 20% year-over-year" — plausible, pass. "Customer acquisition cost stays flat as we scale" — warning: this contradicts typical scaling patterns. "We'll capture 30% market share in year one" — critical: this is an extraordinary claim with no supporting evidence. The reasoning process pauses to address the critical flaw before continuing.

## Failure Modes
- False positives — flagging sound reasoning as erroneous because the rules are too strict
- Alert fatigue — so many warnings that real problems get ignored
- Missing the novel — rejecting genuinely new ideas because they don't match historical patterns
- Only checking what's easy to check, missing deeper structural problems

## Composes With
- **data-pipeline**: Monitor data as it flows through transformation stages
- **event-bus**: Broadcast detected bugs to all interested reasoning processes
- **auth-system**: Verify that the bug detector's own rules are legitimate

## Antidote
**guard** — While bug-detector monitors continuously during execution, sometimes you need a hard gate that stops bad reasoning from even starting.

## Rules Proved (29 Nov 2026)
Proved in `proofs/lean/Uncode/Level4.lean` (`bd_*`) on a model; implementations are tested against them.
- **Raise the alarm only when the rule's condition is really met,** and not again before the quiet time is over.
- **Say the alarm is over only for an alarm that was on.**
- **The overall state is the worst of the alarms that are on.**
- **After enough failed attempts in a row, stop trying,** and wait the whole pause before trying once more.
- **Try once, whoever asks (7 Dec 2026).** After the pause one attempt is made, and while it is under way nobody starts a second one beside it: a person who asks in that moment is told to wait, the same as the routine check. Its outcome alone decides whether work resumes or the pause starts again. An answer that arrives from an attempt begun before the stop changes nothing.
