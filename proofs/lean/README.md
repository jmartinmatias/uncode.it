# Level 0 in Lean

**Decision, 22 Nov 2026: NaN goes last** (as Java, Rust's `total_cmp`, NumPy, pandas and PostgreSQL do). Python and Go now follow it; TypeScript already did.

`Uncode/Level0.lean` writes the 19 level 0 primitives as Lean functions and proves the laws their specs state. Lean 4.33, core only (no Mathlib). 87 theorems, no `sorry`; the proofs use only Lean's standard axioms (`propext`, `Classical.choice`, `Quot.sound`), checked with `#print axioms`.

```sh
lake build        # or: lean Uncode/Level0.lean
```

## What is proved, and what is not

- **Proved exactly:** identity, compose, constant, apply, flip, curry, partial, not, and, or, pair, nothing. These are pure functions, so the Lean version is the spec.
- **Proved on a model:** tap (effects as a log beside the value), memoize (a cache of input and output pairs; the answer is always `f a`, and eviction keeps it so), clone (a copy equals the original), is-type (every value has exactly one of eight type names), noop (all such functions are the same), equals and compare (on numbers that include NaN).
- **Not provable here:** that a clone shares no memory with the original, and that each language's code follows these laws. Those need tests in each language.

## What the proofs found: NaN in compare

`spec_compare_inconsistent_with_nan` shows that the compare spec, read literally, breaks its own rule "if compare(a, b) = -1 then compare(b, a) = 1" once NaN is in play: NaN against 1 and 1 against NaN both answer 1. `the_two_fixes_disagree` shows there are two sound fixes (NaN before every number, or after) and that they differ, so the spec has to pick one.

Before the fix, the implementations disagreed (run on 22 Nov 2026):

| Language | compare(NaN, 1) | compare(1, NaN) | compare(NaN, NaN) | Verdict |
|---|---|---|---|---|
| TypeScript | 1 | -1 | 0 | NaN after every number: consistent |
| Go | -1 | 1 | 0 | NaN before every number: consistent |
| Python | 1 | 1 | 1 | inconsistent; `sorted([3, nan, 1, 2])` with it returns `[3, nan, 1, 2]` |

Python's result matches `ieee_compare_inconsistent_with_nan` and `ieee_compare_disagrees_with_equals`: it orders with the language's own `<` and `==`, under which NaN is not equal to itself, while the spec's `equals` says it is.
