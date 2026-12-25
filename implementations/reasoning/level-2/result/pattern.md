---
reviewed: 2026-11-24
---

# Result — Reasoning Pattern

## Pattern
Success-or-failure reasoning: every conclusion is either valid with a value or invalid with a specific reason.

## Structure
```
Given: An attempt to derive, validate, or compute something that can fail
Apply: Represent the outcome as either Ok(conclusion) or Err(reason) — never silently drop the failure
Yield: A conclusion that carries either the answer or an explicit explanation of what went wrong
```

## When to Use
- When a reasoning step can fail and you need to know why
- When you want to chain operations where each can go wrong in different ways
- When "it didn't work" isn't informative enough — you need the specific error
- When downstream reasoning depends on whether the previous step succeeded

## How It Works
1. Attempt the operation or derivation
2. If it succeeds, wrap the outcome as Ok(value)
3. If it fails, wrap the reason as Err(specific-reason) — not just "error"
4. When chaining: Ok values flow forward; Err values short-circuit the chain
5. At the end, fold the Result into a final action — handle both cases explicitly

## Example
You're evaluating whether a startup idea is viable:

1. **Market size check:** Is the market large enough? Ok("$2B TAM") or Err("market too small — estimated $5M TAM")
2. **Competition check:** flatMap from step 1 — Are there beatable competitors? Ok("3 incumbents, all have poor UX") or Err("dominated by Google, no angle of attack")
3. **Team check:** flatMap from step 2 — Does the team have relevant expertise? Ok("CTO built similar system at Scale") or Err("no one on team has domain experience")

If step 2 returns Err, you skip step 3 entirely and carry forward: Err("dominated by Google, no angle of attack"). The final assessment knows exactly which check failed and why.

## Failure Modes
- Losing the error: converting Err into a generic "something went wrong" instead of preserving the reason
- Not short-circuiting: continuing to reason on the Ok path when an Err already occurred
- Confusing absence with failure: using Err when Option/None is more appropriate (nothing went wrong, the thing just doesn't exist)
- Error accumulation blindness: short-circuiting on first error when you actually need to collect all errors (use validator pattern instead)

## Composes With
- **Option** — Result says "it worked or here's why it failed"; Option says "it exists or it doesn't." Use Result when the reason for failure matters.
- **Pipe** — Chain results through a pipeline where each step can fail
- **Try-catch** — Convert exception-throwing operations into Result values
- **Validator** — Validators produce Results; combine them with all() to check everything

## Relationship to Other Error Models
Result is one of three common ways to represent failure. Each has a distinct role:

| Model | What it expresses | When to use |
|-------|------------------|-------------|
| **Result(Ok/Err)** | Operation attempted, succeeded or failed with a specific reason | When failure is a normal, expected outcome and the reason matters |
| **Option(Some/None)** | Value exists or doesn't — no failure semantics | When absence is not an error, just the absence of a thing |
| **Exception (thrown)** | Something unexpected interrupted execution | For programmer errors and truly exceptional conditions — not for expected failures |

The distinction matters for composition: Result values are first-class and composable — they can be stored, passed, mapped, and chained. Exceptions break normal control flow and are harder to compose.

In languages with error-return conventions (Go's `(value, error)` tuple pattern), the error tuple is semantically equivalent to `Result` — the same behavioral contract, different syntax. The chain short-circuits when the error is non-nil, exactly as Err short-circuits a Result chain.

## Rules Proved (24 Nov 2026)
Proved in `proofs/lean/Uncode/Level2.lean` (`result_*`) on a model; implementations are tested against them.
- **Every step ends as a success or a failure, never both, never neither.** Say which.
- **After the first failure, do none of the later steps.** Carry that failure forward exactly as it was.
- **Do not change a failure while passing it on**, unless changing it is the step's whole job.
- **How you group the steps does not change the outcome.** Three checks in a row give the same result whether you think of them as (1, 2) then 3, or 1 then (2, 3).
- **Recovering is the mirror image:** a success passes through a recovery step untouched.
- **When many things must all succeed, report every value in order, or the first failure.** Never a partial list presented as a success.
- **Reading a result out must not lose the reason it failed.**

## Antidote
When error handling becomes the majority of your reasoning, step back and ask whether you're solving the right problem. Excessive Err paths may indicate that the approach itself is flawed rather than the individual steps — sometimes you need to re-frame, not just handle errors better.
