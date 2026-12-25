---
reviewed: 2026-11-23
---

# Guard — Reasoning Pattern

## Pattern
Validate all preconditions before proceeding, collecting every violation rather than stopping at the first.

## Structure
```
Given: [an input + a list of conditions it must satisfy]
Apply: [check ALL conditions, collecting any failures]
Yield: [either the validated input (if all pass) or a complete list of what's wrong]
```

## When to Use
- When proceeding with invalid input would waste effort or cause harm
- When you need comprehensive feedback, not just the first problem
- When reviewing: check all criteria before giving a verdict
- When quality control requires every defect to be identified in one pass

## How It Works
1. Define all the preconditions the input must satisfy
2. Evaluate every condition — do not short-circuit on the first failure
3. Collect all error messages from failed conditions
4. If all pass: the input is valid, proceed with confidence
5. If any fail: return the full list of problems, so they can all be addressed at once

## Example
Before submitting a grant proposal, guard it: Is the budget within limits? Is the methodology section complete? Are all co-investigators listed? Is the abstract under 300 words? Guard checks all four. It doesn't stop at "budget is too high" — it also tells you the abstract is 350 words and Dr. Chen is missing from the investigator list. One pass, all problems surfaced.

## Failure Modes
- Short-circuiting: stopping at the first failure and missing the rest
- Over-guarding: so many conditions that nothing ever passes
- Guarding the wrong things: validating format when you should validate substance
- Using guard to procrastinate: endlessly checking preconditions instead of starting

## Composes With
- **pipe**: Guard at the beginning of a pipeline to ensure clean input
- **and**: Each guard condition is an "and" — all must pass
- **if-then**: Guard succeeds? Proceed. Guard fails? Handle errors.
- **try-catch**: Wrap guarded operations so validation failures are caught cleanly

## Rules Proved (23 Nov 2026)
Proved in `proofs/lean/Uncode/Level1.lean` (`guard_*`) on a model; implementations are tested against them.
- **Check every condition, not just up to the first failure.** Report all that fail, in order, so they can be fixed in one pass.
- **It passes only when every condition passes**, and what passes goes on unchanged.
- **Each condition is judged once.**
- **A check that cannot even be carried out has not passed.** If asking the question breaks on this input, that is a failure of the input, to be reported, not a reason to stop checking.
- **Two sets of conditions, one after the other, are one set with all of them.**

## Antidote
**fallback** — When guard rejects everything, fallback provides alternative paths for imperfect inputs rather than blocking them entirely.
