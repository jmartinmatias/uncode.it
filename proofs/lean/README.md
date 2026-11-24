# The Lean proofs: notes and history

**Start with `LIBRARY.md`** in this folder: what the library is, how to import it, and an index of every definition and theorem. This file keeps the decisions, the gaps and the history.

**Decision, 22 Nov 2026: NaN goes last** (as Java, Rust's `total_cmp`, NumPy, pandas and PostgreSQL do). Python and Go now follow it; TypeScript already did.

`Uncode/Level0.lean` writes the 19 level 0 primitives as Lean functions and proves the laws their specs state: 97 theorems. `Uncode/Level1.lean` proves level 1 (22 of its 23 bricks): tap, memo, chain, timeout, retry, fallback, try-catch, race, map, filter, reduce, pipe, select, split, merge, join, if-then, guard, loop, debounce, throttle and defer: 211 theorems. That is all of level 1 except signature, which is checked against official test vectors instead. Debounce and throttle are small machines with a timer and one waiting call, driven by calls, cancels and flushes in time order; for throttle the main theorem is that two firings are never closer than the interval. Deep merge is proved for records two levels deep, with a proof that it is not associative. Map, filter and reduce are stated for Lean's own list functions. Race is modelled by when each piece of work finishes: the plain race, and the settled one that waits for the first success. Fallback and try-catch are modelled by outcomes, as retry is; one theorem shows retry is a fallback onto the same work again. The retry proofs model the work as the outcome of each attempt and show the first success wins, the error that comes out is the last attempt's, the attempts stay between one and the limit, and the waits are one fewer than the attempts. The timeout proofs use two models: by the clock (the work finishes at a time, or never) and by arrival (the first of work and timer wins, later arrivals change nothing). They do not model the real clock, and the abandoned work is not stopped. The chain proofs model the seal as any function; `chain_tamper_needs_collision` assumes nothing about it, the others state the property of the hash they rely on as a hypothesis (SHA-256 cannot be proved collision-free). `Uncode/Level2.lean` starts level 2 with record, result, option, validator, circuit-breaker, fetcher and pool: 108 theorems (only well-formed records get in, time never goes backwards; for result and option, the functor and monad laws; for result the same on the error side, and `all` is every value in order or the first error; for option the filter laws, and a proof that treating null as "nothing" would break the left identity law; for validator, the two ways of running rules, stop at the first failure and collect them all, never disagree on pass or fail; for circuit-breaker, enough failures in a row always open it and an open breaker refuses without calling, for calls made one at a time; fetcher is the first section proved from the level below: its theorems use the level 1 retry and timeout theorems, and one pair shows that a limit per attempt and a limit over the whole chain give different answers on the same run; for pool, there are never more resources than the size and nobody waits while one lies idle, through every acquire, release and give-up). `Uncode/Level3.lean` starts level 3 with gate: 22 theorems (a guarded action starts or ends up done only if as many different people as its rule asks for approved it, none of them the requester; an action starts at most once; and under a rule that wants a check, nothing opens before someone else recorded a passing one). `Uncode/LevelNeg3.lean` checks the five law files of level −3 (boolean algebra, category theory, lambda calculus, set theory, relations): 60 theorems, two of which show a stated law false. Lean 4.33, core only (no Mathlib), no `sorry`; the proofs use only Lean's standard axioms (`propext`, `Classical.choice`, `Quot.sound`), checked with `#print axioms`.

```sh
lake build        # builds both files
```

## Changes of 22 Nov 2026

- **Relations added to level −3.** `specs/level-neg3/relations/LAWS.md` states what equals and compare must be: equals and deepEquals are equivalence relations, compare is a total order that agrees with equals. Proved in `LevelNeg3.lean`, section relations.
- **Level −1 made real.** `specs/level-neg1/SUBSTRATE.md` lists 10 contracts and the facts where TypeScript, Python and Go differ; probe tests in each language check them. Not in Lean: these are facts about runtimes, measured, not proved. One finding is open: compare on strings sorts "😀" before "｡" in TypeScript (UTF-16 code units) and after it in Python and Go (code points), which is why strings are not modelled here.

- **Level −3 checked.** Every law in `specs/level-neg3/*/LAWS.md` is a theorem about the real level 0 and level 1 blocks. Two were false and are corrected in the specs: "pipe(f, g) ≡ compose(g, f)" (level 0's compose runs left to right, so pipe is compose itself), and "there exists a fixed point where f(x) = x" (`not` has none). The `implementations/*/level-neg3/*proof*` files only try laws on sample values; the Python ones define their own compose, right to left, so they test a different function from level 0's, and none of them tested the pipe law.

- **converge added (the S combinator).** Level 0 had I (identity) and K (constant) but not S, the third block of the base every function can be built from. `converge(combine, f, g)(x) = combine(f(x), g(x))`; `SKK_is_identity` and `SK_builds_compose` show the base at work. New spec and implementations in TypeScript, Python, Go and reasoning.
- **deepEquals proved.** On a model of JSON data (null, undefined, numbers with NaN, strings, booleans, lists, objects), `deepEq_iff_eq` proves deepEquals is exactly "the same data", so it is reflexive, symmetric and transitive; NaN inside a list is equal; null is not undefined; a list is not an object; an extra key on either side is not equal. Objects are modelled with keys in a fixed order, which is what comparing them regardless of order amounts to. Circular references cannot be built in Lean and are left to each language's tests.
- **deepEquals and equals must agree on single values** (`deepEq_agrees_with_equals`). Python broke this: `equals(1, 1.0)` was true but `deep_equals(1, 1.0)` false, and `equals(True, 1)` was true but `deep_equals(True, 1)` false. Both now share one rule: 1 equals 1.0 (both are numbers), True does not equal 1 (a boolean is not a number), as in TypeScript and Go.
- **tap and memoize moved to level 1.** Level 0's constraints forbid side effects and hidden state, which are what tap and memoize are for; `specs/LEVELS.md` already listed 17 axioms without them, and level 1 already had tap and memo covering everything they did. Their level 0 folders are removed; their proofs are in `Level1.lean`.

## What is proved, and what is not

- **Proved exactly:** identity, constant, converge, compose, apply, flip, curry, partial, not, and, or, pair, nothing.
- **Proved on a model:** clone (a copy equals the original), is-type (every value has exactly one of eight type names), noop (all such functions are the same), equals, deepEquals and compare (on numbers that include NaN, and on JSON-like data). In level 1: tap (effects as a log beside the value) and memo (a cache of input and output pairs; the answer is always `f a`, and eviction keeps it so).
- **Not proved yet:** `applyAll`, `equalsTo`, compare on strings, curry and partial beyond two arguments.
- **Not provable here:** that a clone shares no memory with the original, and that each language's code follows these laws. Those are checked by tests in each language, which now include the deepEquals rules above.

## What the proofs found: NaN in compare

`spec_compare_inconsistent_with_nan` shows that the compare spec, read literally, breaks its own rule "if compare(a, b) = -1 then compare(b, a) = 1" once NaN is in play: NaN against 1 and 1 against NaN both answer 1. `the_two_fixes_disagree` shows there are two sound fixes (NaN before every number, or after) and that they differ, so the spec has to pick one.

Before the fix, the implementations disagreed (run on 22 Nov 2026):

| Language | compare(NaN, 1) | compare(1, NaN) | compare(NaN, NaN) | Verdict |
|---|---|---|---|---|
| TypeScript | 1 | -1 | 0 | NaN after every number: consistent |
| Go | -1 | 1 | 0 | NaN before every number: consistent |
| Python | 1 | 1 | 1 | inconsistent; `sorted([3, nan, 1, 2])` with it returns `[3, nan, 1, 2]` |

Python's result matches `ieee_compare_inconsistent_with_nan` and `ieee_compare_disagrees_with_equals`: it orders with the language's own `<` and `==`, under which NaN is not equal to itself, while the spec's `equals` says it is.
