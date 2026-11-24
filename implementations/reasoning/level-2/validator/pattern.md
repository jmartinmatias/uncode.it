---
reviewed: 2026-11-24
---

# Validator — Reasoning Pattern

## Pattern
Checking whether something meets defined criteria before acting on it — composable verification that separates judgment from action.

## Structure
```
Given: An input, claim, or conclusion that needs to be verified before proceeding
Apply: Run it through a chain of validators, each checking one specific criterion
Yield: Either a validated input (safe to act on) or specific reasons why it fails
```

## When to Use
- When you need to verify multiple criteria before accepting an input
- When different criteria need to be checked independently and combined
- When you want to know exactly which checks failed, not just "invalid"
- When validation logic needs to be reusable across different contexts

## How It Works
1. Define individual validators: each checks one specific criterion
2. Compose validators with and (all must pass) or or (any can pass)
3. Run the input through the composed validator
4. On success: proceed with the validated input
5. On failure: collect specific errors for each failed check

## Example
You're hiring for a senior engineering role. Each candidate goes through validation:

1. **validator(has 5+ years experience, "insufficient experience")** — check resume
2. **validator(passed technical screen, "failed technical screen")** — check interview scores
3. **validator(culture fit assessment positive, "culture mismatch")** — check panel feedback
4. **validator(within salary budget, "exceeds budget")** — check expectations

Compose with and: all must pass. Run candidate through the chain.

- Candidate A: Ok(candidate A) — all checks pass, proceed to offer
- Candidate B: Err("failed technical screen") — short-circuit, specific feedback
- Candidate C: collecting all errors mode: Err(["culture mismatch", "exceeds budget"]) — two issues identified

The hiring manager doesn't need to remember all criteria. The composed validator does the checking.

## Failure Modes
- Validation theater: checking things that don't actually matter, creating false confidence
- Over-strict: rejecting valid inputs on technicalities that don't affect fitness
- Under-strict: validating superficially and letting bad inputs through
- Wrong mode: short-circuiting on first error when you need all errors (or vice versa)
- Validator drift: the criteria no longer match what actually matters, but nobody updates them

## Composes With
- **Result** — Validators return Result: Ok(validated) or Err(reasons)
- **Pipe** — Chain validators in a pipeline: validate then transform then validate again
- **And/Or** — Boolean composition of validators
- **Option** — Validate only if the value is present (Some); skip validation for None
- **Matcher** — Match the type first, then validate with type-specific validators

## Rules Proved (24 Nov 2026)
Proved in `proofs/lean/Uncode/Level2.lean` (`validator_*`, `validate_*`, `collect_*`) about a model; implementations are tested against them.
- **Decide first which answer you owe: the first thing wrong, or everything wrong.** The two always agree on whether something is wrong at all.
- **If you report everything, report one message per failed check, in the order of the checks.** Never a message for a check that passed, never a failed check without a message.
- **If you stop at the first failure, do none of the later checks**, and what you report is the first item the full list would have had.
- **"Either of these" keeps both reasons when both fail.** Do not replace them with "neither worked".
- **A value that passes comes back unchanged**, unless changing it is a named step.
- **A check that has not finished is not a pass.**

## Antidote
Validation is backward-looking: it checks what is against what should be. It doesn't help you discover what should be. Over-reliance on validation creates rigidity — you reject novel inputs that don't fit your existing criteria but might be exactly what you need. Leave room for inputs that fail validation but deserve consideration anyway.
