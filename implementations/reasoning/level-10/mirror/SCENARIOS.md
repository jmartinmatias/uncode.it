# Mirror — Scenarios

Behavioral scenarios that any use of the mirror pattern must satisfy. Rewritten on 7 Dec 2026 to the brick as it is (`specs/level-10/mirror/SPEC.md`).

---

## S1: A decision is recorded as it was given
Input/Given: A decision with its outcome, its chain of steps with a confidence for each, and the alternatives.
Expected: The record holds all of it, in order, with the time. Later changes to the notes it was made from change nothing recorded.
Must NOT: Shorten, reorder or reword what was given; record a decision that was not handed over.

---

## S2: A decision without reasoning is refused
Input/Given: A decision with no steps, or with a confidence outside 0 to 1.
Expected: It is refused and leaves no trace.
Must NOT: Record it with the missing part filled in.

---

## S3: No bias is named before there are enough decisions
Input/Given: Two decisions, with a threshold of three.
Expected: No bias of any kind.
Must NOT: Name a pattern from one or two cases.

---

## S4: The three biases are counted, not judged
Input/Given: Decisions where one outcome, one first step, or one piece of evidence keeps coming back.
Expected: Confirmation for the outcome, anchoring for the first step, recency for evidence shared by at least two of the last three decisions, each with the decisions it rests on.
Must NOT: Say the decisions were wrong; list the same bias twice.

---

## S5: The three blind spots
Input/Given: A step with low confidence and no evidence; an alternative never once chosen; a step of the earlier half of the decisions that the later half no longer takes.
Expected: Assumed, unexplored and neglected, in that order of severity.
Must NOT: Call an alternative unexplored when it was chosen even once.

---

## S6: What is found follows the decisions as they are now
Input/Given: A recency bias, then three more decisions that share no evidence.
Expected: The recency bias is gone at the next look. A bias reported once is not reported again when it grows.
Must NOT: Keep reporting what the decisions no longer show.

---

## S7: The journal holds what was last found
Input/Given: A journal entry written after a look for biases and blind spots.
Expected: The entry holds those findings, with a title and a time. Writing it looks for nothing itself.
Must NOT: Present findings that were never looked for; claim the journal keeps every entry for ever (it keeps the newest, 100 by default).
