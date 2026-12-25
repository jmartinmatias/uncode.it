---
reviewed: 2026-11-23
---

# Loop — Reasoning Pattern

## Pattern
Repeatedly apply a reasoning step until a termination condition is met, evolving the state with each iteration.

## Structure
```
Given: [an initial state + a step function + a done condition]
Apply: [repeatedly apply the step to evolve the state until done]
Yield: [the final state when the termination condition is met]
```

## When to Use
- When a problem requires iterative refinement rather than a single-pass solution
- When you need to converge on an answer through successive approximation
- When "keep going until good enough" is the strategy
- When the number of steps isn't known in advance

## How It Works
1. Start with an initial state
2. Apply the step function to produce a new state
3. Check the termination condition: is the new state "done"?
4. If done, return the state. If not, go back to step 2
5. Safety limit: stop after a maximum number of iterations to prevent infinite loops

## Example
Writing an essay. Initial state: a rough draft. Step: revise one section for clarity. Done condition: every section reads clearly, or you've done 5 revision passes. Each iteration improves the draft. You don't know in advance how many passes you'll need, but you know when to stop — either quality is met or effort is capped.

## Failure Modes
- No termination condition: iterating forever without converging
- Step function that doesn't actually improve the state (going in circles)
- Too tight a safety limit: stopping before meaningful convergence
- Not tracking iteration count: unable to tell if you're converging or diverging

## Composes With
- **guard**: Check that the state is valid after each iteration
- **tap**: Log each iteration for debugging and convergence tracking
- **timeout**: Bound the total time spent looping
- **reduce**: Loop is reduce over an implicit collection of iterations

## Rules Proved (23 Nov 2026)
Proved in `proofs/lean/Uncode/Level1.lean` (`iterate_*`) on a model; implementations are tested against them.
- **Set a limit before you start.** With one, repeating always ends.
- **Stop at the first point where the goal is met.** Do not take one more step "to be sure".
- **If the goal is already met, do nothing.**
- **Stopping because the limit ran out is not finishing.** Say which of the two happened: a result reached at the limit is unfinished work, not an answer.
- **Once it finishes within a limit, a more generous limit would not have changed the result.**

## Antidote
**pipe** — When looping creates an open-ended spiral, pipe forces a fixed sequence of steps with a definite end.
