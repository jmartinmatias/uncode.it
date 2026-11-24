# Uncode: a Lean library of small, proved models of software bricks

`Uncode` is a Lean 4 library. It holds 192 definitions and 510 theorems: small models of common building blocks (compose, retry, timeout, a tamper-evident log, an approval gate, result, option, a circuit breaker and so on) and the rules proved about them. It needs nothing but Lean itself: no Mathlib, no other package.

## What it is for

- **To build on.** Import a model and prove something about your own design with its theorems. The fetcher section does exactly this: it is proved from the retry and timeout theorems of the level below.
- **To check code against.** Each theorem is a rule in plain words plus an exact statement. The TypeScript, Python, Go, Rust and lunna code in this repository is tested against these rules.
- **To read.** Every theorem has one plain sentence above it saying what it means. The index below lists them all.

## What it is not

- **It does not prove any code.** These are theorems about hand-written models. No proof here reads TypeScript, Python, Go or Rust. Whether code follows a rule is shown by tests, elsewhere in the repository.
- **Time, threads and networks are outside the models.** Where a brick depends on them, time is a number that only goes up and one thing happens at a time. Each section says so at its top.
- **Not every brick's every corner is covered.** Known gaps are listed in `README.md` in this folder.
- **Cryptography is assumed, not proved.** The hash is "any function"; a signature is "a check that passes".

## Use it

Lean version: the one in `lean-toolchain` (4.33.0). In your project's `lakefile.toml`:

```toml
[[require]]
name = "uncode"
git = "https://github.com/jmartinmatias/uncode.it"
rev = "main"
subDir = "proofs/lean"
```

Then:

```lean
import Uncode

open Uncode.L1 in
/-- Our policy is three attempts. Whatever the work does, it is never tried a fourth time. -/
theorem three_attempts_at_most {α ε : Type} (outs : Nat → Except ε α) :
    (retryRun 3 (fun _ _ => true) outs).2 ≤ 3 :=
  (retry_attempts_bounds 3 _ outs).2 (by decide)
```

`examples/using-uncode` is a complete small project that does this, with the library required by path. It is built on every push, so the library is known to be importable from outside.

The repository is private today, so the `git` line works only for people with access; that form has not been tried from a machine outside. A copy of the `proofs/lean` folder works the same with `path = "..."` in place of `git`, `rev` and `subDir`.

## How it is kept honest

On every push, `scripts/test_all.sh lean` runs these checks and fails if any does:

1. **It builds, with no warning.**
2. **No proof is skipped**: no `sorry`, no `admit`, no `native_decide`, no added axiom in the source.
3. **The axiom audit** (`Audit.lean`): Lean itself is asked what every theorem in the library depends on. Only Lean's three standard axioms are allowed (`propext`, `Classical.choice`, `Quot.sound`). A skipped proof would show up here as `sorryAx` even if the text search missed it.
4. **The documents agree with the files**: the theorem counts in `README.md`, and this index.
5. **The example project builds** against the library.

## Layout

- `Uncode.lean`: imports everything.
- `Uncode/LevelNeg3.lean`, `Level0.lean` … `Level3.lean`: one file per level. Inside a file, one section per brick, each opening with a note on what the model covers.
- Namespaces: `Uncode.LNeg3`, `Uncode.L0`, `Uncode.L1`, `Uncode.L2`, `Uncode.L3`.
- Theorem names start with the brick's name: `retry_…`, `timeout_…`, `chain_…`, `result_…`, `option_…`, `validator_…`, `breaker_…`, `fetcher_…`. Older level 0 names are shorter.
- A theorem with no sentence above it is a helper step towards a named rule, or an early one stated without a sentence.

## Naming and stability

This is version 0.1.0. Names may still change; the plain-language rules are meant to stay.

# Index

Generated from the Lean files by `scripts/build_lean_index.py`. Do not edit below this line by hand.

## Level −3: the mathematics under the bricks

`import Uncode.LevelNeg3`, namespace `Uncode.LNeg3`. 5 definitions, 60 theorems.


### Boolean algebra, on level 0's not, and, or


Theorems:

- Without a sentence (the name says it, or it is a helper step): `and_identity`, `or_identity`, `and_annihilation`, `or_annihilation`, `and_idempotent`, `or_idempotent`, `and_complement`, `or_complement`, `double_negation`, `and_commutative`, `or_commutative`, `and_associative`, `or_associative`, `and_distributes`, `or_distributes`, `de_morgan_and`, `de_morgan_or`, `and_absorption`, `or_absorption`

### Level 1 blocks the laws use, as their specs define them


Definitions:

- `map`
- `filter`
- `reduce`
- `merge`
- `pipe`: pipe(f, g)(x) = g(f(x)): left to right, as level 1's spec says.

### Category theory


Theorems:

- `map_identity`: Functor law 1: map preserves identity.
- `map_compose`: Functor law 2: map preserves composition.
- `map_preserves_length`: map preserves structure: the length stays the same.
- `pipe_is_not_reversed_compose`: The law as written is FALSE: with level 0's left-to-right compose, pipe(f, g) is compose(f, g), not compose(g, f).
- `pipe_is_compose`: The corrected law: pipe is compose (both run left to right).
- `pipe_is_reversed_math_composition`: And pipe is the reverse of the mathematical composition, `∘`.
- Without a sentence (the name says it, or it is a helper step): `left_identity`, `right_identity`, `associativity`

### Lambda calculus


Theorems:

- `alpha`: Alpha equivalence: the name of the variable does not matter.
- `beta`: Beta reduction: applying a function substitutes its argument.
- `eta`: Eta conversion: wrapping a function in a lambda changes nothing.
- `compose_then_apply`: Confluence, as the law states it: compose then apply always gives g(f(x)).
- `curry_keeps_meaning`: Curry-Howard, as the law states it (currying and partial application keep the meaning).
- `not_every_function_has_a_fixed_point`: The law as written is FALSE: not every function has a fixed point.
- `constant_has_a_fixed_point`: What does hold: every function that is identity on some point has that point as a fixed point, and every constant function has a fixed point (its value).
- Without a sentence (the name says it, or it is a helper step): `beta_example`, `eta_identity`, `partial_keeps_meaning`, `identity_is_its_own_fixed_point`

### Set theory, on level 1's filter, map, reduce, merge


Theorems:

- `merge_contains_union`: Union: every element kept by p or q is in merge(filter p, filter q).
- `filter_not_is_complement`: Complement: an element is kept by not(p) exactly when it is in A and not kept by p.
- Without a sentence (the name says it, or it is a helper step): `filter_and_is_intersection`, `filter_true_is_everything`, `filter_false_is_empty`, `filter_idempotent`, `map_cardinality`, `map_identity_on_sets`, `map_distributes_over_compose`, `reduce_empty`, `reduce_singleton`, `merge_total`, `merge_empty_right`, `merge_empty_left`

### Relations: what equals and compare must be


Theorems:

- `equals_is_equivalence`: equals is an equivalence relation, NaN included.
- `deepEquals_is_equivalence`: deepEquals is an equivalence relation on nested data.
- `compare_total`: L0.compare always answers -1, 0 or 1.
- `compare_is_total_order`: compare is a total order: it answers for every pair, is reflexive, consistent and transitive, and calls two things equal exactly when equals does.
- Without a sentence (the name says it, or it is a helper step): `deepEquals_agrees_with_equals`, `cmpInt_answers`, `compare_reflexive`

## Level 0: the 19 smallest bricks

`import Uncode.Level0`, namespace `Uncode.L0`. 46 definitions, 97 theorems.


### identity


Definitions:

- `identity`

Theorems:

- Without a sentence (the name says it, or it is a helper step): `identity_returns_input`, `identity_of_identity`

### compose (left to right: f first, then g)


Definitions:

- `compose`
- `composeRight`
- `composeAll`: `composeAll f g h = h ∘ g ∘ f`, for functions of one type (as the spec's examples are).

Theorems:

- Without a sentence (the name says it, or it is a helper step): `compose_left_identity`, `compose_right_identity`, `compose_assoc`, `composeRight_is_compose_flipped`, `composeAll_empty`, `composeAll_single`, `composeAll_three`, `composeAll_append`

### constant


Definitions:

- `constant`

Theorems:

- Without a sentence (the name says it, or it is a helper step): `constant_ignores_input`, `constant_returns_value`

### converge: one input, two functions, one combined answer (the S combinator)


Definitions:

- `converge`: `converge combine f g x = combine (f x) (g x)`.
- `S`: The classic S combinator: `S f g x = f x (g x)`.

Theorems:

- `S_is_converge_with_identity`: S is converge with identity as its first branch.
- `converge_pair_fork`: converge into a pair runs two functions side by side on one input.
- `converge_compose`: converge after compose: preparing the input first is the same as preparing it in each branch.
- `SKK_is_identity`: S, K and nothing else rebuild identity: S K K = I, for any second branch.
- `SK_builds_compose`: With K and S, constant and converge are a complete base: S (K f) g = f ∘ g (composition).
- Without a sentence (the name says it, or it is a helper step): `converge_applies_both`

### apply


Definitions:

- `apply`
- `applyTo`
- `applyLater`

Theorems:

- Without a sentence (the name says it, or it is a helper step): `applyTo_is_apply`, `apply_identity`, `apply_constant`, `applyLater_runs_when_called`

### flip


Definitions:

- `flip`

Theorems:

- Without a sentence (the name says it, or it is a helper step): `flip_swaps`, `flip_flip`

### curry and partial


Definitions:

- `curry`
- `uncurry`
- `«partial»`

Theorems:

- Without a sentence (the name says it, or it is a helper step): `curry_then_uncurry`, `uncurry_then_curry`, `curry_one_at_a_time`, `flip_of_curry`, `partial_fixes_first`, `partial_is_curry`

### not, and, or (with the predicate forms)


Definitions:

- `notFn`
- `andFn`
- `orFn`
- `andAll`
- `orAll`
- `andLazy`: Short-circuit: the second argument is a thunk that is never forced when the first decides.
- `orLazy`

Theorems:

- `not_andAll`: De Morgan: "not all" is "at least one is not".
- Without a sentence (the name says it, or it is a helper step): `not_not`, `notFn_notFn`, `and_false_skips_second`, `or_true_skips_second`, `andLazy_is_and`, `orLazy_is_or`, `andAll_empty_is_true`, `orAll_empty_is_false`, `andFn_is_andAll`, `orFn_is_orAll`

### pair


Definitions:

- `pair`
- `mapPair`

Theorems:

- Without a sentence (the name says it, or it is a helper step): `first_of_pair`, `second_of_pair`, `mapPair_identity`, `mapPair_compose`

### nothing (absence is a value of its own, distinct from 0, "" and false)


Definitions:

- `nothing`
- `isNothing`
- `withDefault`

Theorems:

- Without a sentence (the name says it, or it is a helper step): `isNothing_nothing`, `isNothing_value`, `zero_is_not_nothing`, `empty_string_is_not_nothing`, `false_is_not_nothing`, `withDefault_nothing`, `withDefault_value`

### noop: every function that returns nothing useful is the same function


Definitions:

- `noop`

Theorems:

- Without a sentence (the name says it, or it is a helper step): `noop_unique`

### clone: on immutable data a copy equals the original


Definitions:

- `clone`

Theorems:

- Without a sentence (the name says it, or it is a helper step): `clone_equals_original`

### is-type: every value has exactly one type name


Definitions:

- `Value`
- `isType`
- `isNumber`
- `isNothingType`

Theorems:

- Without a sentence (the name says it, or it is a helper step): `isNumber_matches_isType`, `isType_nothing`, `isType_pair`, `isType_one_of_eight`

### equals and compare, on numbers that include NaN


Definitions:

- `Num`: A floating-point number as far as ordering is concerned: NaN, or an ordinary value.
- `ieeeEq`: IEEE 754 equality, the language default: NaN is not equal to itself.
- `specEq`: The spec's equality: like IEEE, except NaN equals NaN.
- `Json`: Data as JSON has it.
- `deepEq`
- `cmpInt`: Ordering of two ordinary numbers: -1, 0 or 1.
- `lessThan`: Ordering as the spec states it, read literally: -1 if a < b, 0 if equal, 1 otherwise.
- `compareLiteral`
- `compareIEEE`: Code that orders with the language's own `<` and `==` (as the Python code does) also disagrees with equals: NaN equals NaN, yet compares as "greater" than itself.
- `compareNaNLast`: One fix: put NaN after every number (what the TypeScript code does).
- `compareNaNFirst`: The other fix: put NaN before every number (what Go's `cmp.Compare` does).
- `compare`: THE CHOICE (owner, 22 Nov 2026): NaN goes last.

Theorems:

- `specEq_is_identity`: The spec's equality is exactly "is the same number".
- `deepEq_iff_eq`: deepEquals is exactly "the same data": nothing more is equal, nothing less.
- `deepEq_agrees_with_equals`: On single values deepEquals is equals: the two must never disagree.
- `deepEq_extra_key`: An object with an extra key is not equal, whichever side it is on.
- `hash_deterministic`: A hash is a function of the value and nothing else (no clock, no randomness, no address), so asking twice gives the same answer.
- `hash_respects_equals`: Equal values have equal hashes, for any hash that is a function of the value: 1 and 1.0, NaN and NaN, and an object with its keys in another order hash alike.
- `cmpInt_consistent`: On ordinary numbers, ordering is consistent and transitive.
- `spec_compare_inconsistent_with_nan`: THE GAP: read literally, the spec breaks its own consistency rule once NaN is in play.
- `the_two_fixes_disagree`: Both fixes are sound, and they disagree: so the spec has to choose one.
- Without a sentence (the name says it, or it is a helper step): `ieee_nan_not_equal_to_itself`, `specEq_reflexive`, `specEq_symmetric`, `specEq_transitive`, `deepEq_reflexive`, `deepEq_symmetric`, `deepEq_transitive`, `deepEq_nan_inside_a_list`, `deepEq_null_is_not_undefined`, `deepEq_list_is_not_object`, `cmpInt_neg`, `cmpInt_pos`, `cmpInt_zero`, `cmpInt_transitive`, `compareLiteral_on_numbers`, `ieee_compare_disagrees_with_equals`, `ieee_compare_inconsistent_with_nan`, `nanLast_consistent`, `nanLast_agrees_with_equals`, `nanLast_transitive`, `nanFirst_consistent`, `nanFirst_agrees_with_equals`, `nanFirst_transitive`, `compare_consistent`, `compare_transitive`, `compare_agrees_with_equals`, `compare_nan_last`

### compareBy and reverseCompare


Definitions:

- `compareBy`
- `reverseCompare`

Theorems:

- Without a sentence (the name says it, or it is a helper step): `compareBy_uses_key`, `reverse_reverse`, `reverse_swaps`

## Level 1: 22 of 23 bricks

`import Uncode.Level1`, namespace `Uncode.L1`. 75 definitions, 211 theorems.


### tap: the side effect is recorded beside the value, the value passes through


Definitions:

- `tap`: A tap returns the value and the effects it produced (as a log).

Theorems:

- `two_taps`: Two taps in a row: the value is unchanged and both effects happen, in order.
- Without a sentence (the name says it, or it is a helper step): `tap_passes_value_through`, `tap_with_no_effect`

### memoize: a cache never changes the answer of a pure function


Definitions:

- `lookup`: The cache is a list of (input, output) entries.
- `memoCall`: One call: answer from the cache, or compute and remember.
- `Honest`: A cache is honest when every entry it holds is what `f` would return.

Theorems:

- `memo_answer_is_f`: The memoized answer is always `f a`, whatever is in an honest cache.
- `memo_keeps_cache_honest`: After a call the cache is still honest, so the next call is right too.
- `evict_keeps_cache_honest`: Evicting entries (the spec's maxSize) keeps a cache honest.
- Without a sentence (the name says it, or it is a helper step): `lookup_honest`

### chain: an append-only log sealed by hashes


Definitions:

- `Link`
- `chainValid`: A chain is valid from `g` when every link points at the seal before it and carries its own seal.
- `chainBuild`: Build a chain from its entries, appending one at a time.
- `chainHead`: The head: the seal of the last link, or genesis for the empty chain.
- `chainTamper`: Rewrite the entry of link `i` and leave the seals as they were: what a tamperer does.

Theorems:

- `chain_valid_is_build`: A valid chain holds nothing beyond its entries: it is the chain built from them.
- `chain_tamper_needs_collision`: The honest statement, with no assumption about the hash: if a chain was valid, one entry was changed to a different value, and the chain still verifies, then the tamperer holds two different entries with the same seal: a hash collision.
- `chain_tamper_breaks`: So when the seal never gives two entries the same value, a changed entry always breaks the chain.
- `chain_head_injective`: The head pins down the whole history: two lists of entries with the same head are the same list, when the seal never repeats (`hinj`) and never lands back on genesis (`hg`).
- Without a sentence (the name says it, or it is a helper step): `chain_build_valid`, `chain_entries_build`, `chainHead_snoc`

### timeout: give work a time limit


Definitions:

- `Outcome`: What a caller of `timeout` can get.
- `Run`: How the work behaves if left alone: `none` is "never finishes"; `some (t, r)` is "finishes at time `t` with `r`", where `r` is its result or its own error.
- `timeoutStarts`: Is the work started at all? Only when the limit is positive.
- `timeoutAt`: The outcome by the clock.
- `settle`: The `settled` flag: once there is an outcome, a later arrival changes nothing.
- `settleAll`: Feed the arrivals, in the order they come, through the flag.

Theorems:

- `timeout_nonpositive`: A limit of zero or less fails at once, whatever the work would have done...
- `timeout_nonpositive_not_started`: ...and the work is not even started.
- `timeout_in_time_value`: Work that finishes in time: the caller gets its result, unchanged.
- `timeout_in_time_own_error`: Work that fails in time: the caller gets the work's own error, unchanged.
- `timeout_late`: Work that would finish too late: the caller gets a timeout, and the late result is dropped.
- `timeout_never`: Work that never finishes: the caller still gets an answer.
- `timeout_value_sound`: A value is never invented: if the caller got `a`, the work really produced `a`, in time.
- `timeout_failure_sound`: An error is never invented either: a reported failure is the work's own, in time.
- `timeout_timedOut_iff`: So a timeout is reported exactly when the limit is not positive, the work never finishes, or it finishes too late.
- `timeout_wider_keeps_answer`: A wider limit never takes an answer away: what came back in time under `ms` comes back the same under any larger limit.
- `settle_first_wins`: One outcome: the first arrival wins, whatever arrives afterwards and however often.
- `settle_some_of_nonempty`: Never neither: as soon as anything has arrived, there is an outcome.
- `settle_late_arrivals_ignored`: Never both: more arrivals after the outcome leave it as it was.
- Without a sentence (the name says it, or it is a helper step): `settle_some_stays`

### retry: try again when the work fails


Definitions:

- `retryFrom`: From attempt `k`, with `fuel` further attempts allowed after it.
- `retryRun`: `retry` with a limit of `max` attempts.
- `Backoff`: The waits.
- `waitAfter`: The wait after attempt `k` (counting from 1), for a base delay.
- `waits`: All the waits of a run that made `attempts` attempts.

Theorems:

- `retryFrom_attempts`: The attempts made lie between the first one and the last one allowed.
- `retry_attempts_bounds`: At least one attempt is always made, and never more than the limit.
- `retry_limit_zero_attempts`: A limit of zero is treated as one: exactly one attempt.
- `retryFrom_result_is_last`: What comes out is the outcome of the last attempt made: a result is never invented, and an error is the last attempt's own, not an earlier one.
- `retryFrom_earlier_failed`: Every attempt before the last one failed, with an error the caller said was worth retrying.
- `retry_first_success`: Work that succeeds on the first attempt is run once.
- `retry_limit_one`: A limit of one, or of zero, is the work itself, run once.
- `retryFrom_error_reason`: When an error comes out, it is for one of two reasons only: the attempts ran out, or the caller said not to try again.
- `retryFrom_stops_when_told`: When the caller says "do not retry" on attempt `k`, that is the last attempt: no wait, no more.
- `retryFrom_all_fail`: Work that always fails, with a caller that always retries: exactly `max` attempts.
- `waits_none_for_one_attempt`: One attempt means no waiting at all.
- `waitAfter_first`: The first wait is the base delay, under every strategy.
- `waitAfter_exponential_doubles`: Exponential waits double each time.
- `waits_total_fixed`: Total time spent waiting with a fixed delay.
- `waits_total_exponential`: Total time spent waiting with exponential backoff: one base delay short of the next wait.
- Without a sentence (the name says it, or it is a helper step): `retry_result_is_last`, `retry_earlier_failed`, `waits_count`

### fallback and try-catch: what to do when the work fails


Definitions:

- `fallbackFrom`: The outcome and the number of functions run.
- `tryCatch`: try-catch: a result passes through; an error goes to the handler, whose outcome comes out.
- `tryCatchHandlerRuns`: How many times the handler runs: once on failure, never on success.

Theorems:

- `fallback_single`: A fallback of one function is that function.
- `fallback_first_success`: If the first function succeeds, its result comes out and nothing else is run.
- `fallback_first_fails`: If the first function fails, the answer is that of the fallback over the others.
- `fallback_runs_bounds`: At least one function is run, and never more than there are.
- `fallback_earlier_failed`: Every function run before the last one failed: the first success wins.
- `fallback_result_is_last_run`: What comes out is the outcome of the last function run: never an invented result, and when all fail, the last error, not the first.
- `fallback_all_fail_runs_all`: When every function fails, all of them were run.
- `fallback_succeeds_iff`: The fallback succeeds exactly when at least one of its functions does.
- `tryCatch_failure_gives_handler`: On failure the caller gets exactly what the handler gives for that error, including the handler's own failure: a handler that fails is not hidden.
- `tryCatch_rethrow_is_identity`: A handler that passes the error on changes nothing.
- `tryCatch_total_handler_never_fails`: A handler that always recovers means the call never fails.
- `fallback_two_is_tryCatch`: A fallback of two functions is a try-catch whose handler ignores the error and runs the second.
- `retry_is_fallback_over_attempts`: Retry is a fallback onto the same work again: with a caller that always retries, `n + 1` attempts give what a fallback over those attempts' outcomes gives, after as many runs.
- Without a sentence (the name says it, or it is a helper step): `tryCatch_success_passes_through`

### race: several pieces of work at once, the first to finish wins


Definitions:

- `earliest`: The entry with the smallest time; on a tie, the one listed first.
- `latest`: The entry with the largest time; on a tie, the one listed last.
- `finished`: The work that has finished, with its finishing time.
- `raceOutcome`: The plain race: what the first to finish gives, a result or an error.
- `successes`: The successes among the finished work, and the failures.
- `failures`
- `raceSettled`: The settled race: the first success.

Theorems:

- `race_never_ends_iff`: The race never ends exactly when none of the work ever finishes.
- `race_winner_took_part`: The winner is one of the pieces of work, with its own outcome: nothing is invented...
- `race_winner_was_first`: ...and nothing else finished before it.
- `race_single`: A race of one is that piece of work.
- `raceSettled_succeeds_iff`: It succeeds exactly when at least one piece of work succeeds, whatever the others do: fail first, fail later, or never finish.
- `raceSettled_is_earliest_success`: The success that comes out is the earliest one.
- `raceSettled_fails_only_when_all_failed`: A failure comes out only when every piece of work has finished and none succeeded.
- `raceSettled_hangs`: With no success and one piece of work that never finishes, the settled race never ends.
- `race_success_implies_settled_success`: If the plain race is won by a success, the settled race succeeds too.
- Without a sentence (the name says it, or it is a helper step): `earliest_none_iff`, `earliest_mem`, `earliest_le`, `latest_none_iff`

### map, filter, reduce and pipe: working through a collection, and chaining steps


Definitions:

- `reduceNoInit`: reduce without a start value: nothing for an empty collection, otherwise the first element is the start.
- `pipe`: pipe: hand a value through the steps, left to right.
- `pipeE`: A pipe of steps that can fail.

Theorems:

- `map_keeps_length`: map keeps the number of elements.
- `map_keeps_positions`: map keeps the order: what is at position `i` afterwards is `f` of what was there before.
- `map_identity`: Mapping the identity changes nothing.
- `map_then_map`: Two maps in a row are one map of the two functions chained.
- `map_over_parts`: map works piece by piece: a collection in two parts can be mapped part by part.
- `mapIdx_keeps_length`: The variant that also hands the position to the function keeps the number of elements too.
- `filter_keeps_order`: filter invents nothing and keeps the order: its result is the collection with elements left out.
- `filter_kept_pass`: Everything filter keeps passes the test...
- `filter_keeps_all_that_pass`: ...and everything that passes the test is kept.
- `filter_not_longer`: filter never makes a collection longer.
- `filter_twice`: Filtering twice with the same test is filtering once.
- `filter_then_filter`: Two filters in a row are one filter that asks for both.
- `filter_all_or_none`: A test everything passes keeps everything; a test nothing passes keeps nothing.
- `filter_after_map`: Filtering after a map is mapping after filtering on the mapped test.
- `reduce_empty_no_start`: An empty collection and no start value: there is no answer (the implementations refuse).
- `reduce_single_no_start`: One element and no start value: that element, and the reducer is not consulted.
- `reduce_no_start_is_first_as_start`: No start value is the same as using the first element as the start value.
- `reduce_empty_with_start`: An empty collection with a start value gives the start value back.
- `reduce_over_parts`: reduce works piece by piece: reduce the first part, then go on from there with the second.
- `count_is_a_reduce`: Counting is a reduce.
- `map_is_a_reduce`: map is a reduce: collect `f` of each element, in order.
- `filter_is_a_reduce`: filter is a reduce: collect the elements that pass, in order.
- `pipe_empty_and_single`: An empty pipe changes nothing; a pipe of one step is that step.
- `pipe_first_step_first`: The steps run left to right: the first one first.
- `pipe_joins`: Pipes join end to end: one long pipe is the first part, then the second.
- `pipe_stops_at_a_failure`: When a step fails, its error comes out and the steps after it do not run: the answer no longer depends on them.
- `pipeE_joins`: A failing pipe joined to more steps fails the same way; a succeeding one hands its value on.
- `pipeE_without_failures`: When no step fails, the failing kind of pipe gives what the plain pipe gives.

### select: the first case that matches decides


Definitions:

- `select`: `none` means: no case matched and there was no default.
- `selectTestsRun`: How many tests were looked at before the answer was known.

Theorems:

- `select_no_cases`: With no cases, the default decides; with no default either, there is no answer.
- `select_first_case_matches`: A first case that matches decides, whatever comes after it: the later cases and the default do not matter, and only one test is looked at.
- `select_first_case_skipped`: A first case that does not match is skipped.
- `select_first_match_wins`: The general statement: if nothing before a case matches and it does, it decides.
- `select_nothing_matches`: If no case matches, the default decides; with no default there is no answer.
- `select_with_default_always_answers`: With a default there is always an answer.
- `select_joins`: Two lists of cases, one after the other: the first list decides if it can, otherwise the second.
- `select_tests_run_bounds`: The tests are looked at one by one until the first match: never more than there are cases.
- `select_catch_all_hides_default`: A case whose test always passes catches everything after it: the default is never reached.
- `select_one_case_is_if_then_else`: One case and a default is "if the test passes then this, otherwise that".

### split: one input to several functions, the results in the order of the functions


Definitions:

- `split`
- `splitE`: split for functions that can fail: the results in order, or the first failure by position.

Theorems:

- `split_one_result_each`: One result per function.
- `split_results_in_function_order`: The result at a position is that function's own, for the same input as every other.
- `split_none_and_one`: No functions give no results; one function gives its one result.
- `split_joins`: Two lists of functions, one after the other, give the two lists of results, one after the other.
- `map_after_split`: A function applied to every result is the same as chaining it onto every function.
- `splitE_all_succeed`: When every function succeeds, the results come out, in order.
- `splitE_first_failure_wins`: If the functions before one all succeed and it fails, its error comes out, whatever the functions after it would do.
- `splitE_succeeds_iff`: It succeeds exactly when every function does.
- `splitE_one_result_each`: A success has one result per function.

### merge: combine two records, or two lists


Definitions:

- `Rec`: A flat record: for each key, a value or nothing.
- `mergeFlat`: Merge two flat records: the right one wins where both have a key.
- `Deep`: A value two levels deep: a plain value, or a record of plain values.
- `mergeValue`: Deep merge of two values: two records are merged; in any other case the right one replaces the left one.
- `mergeDeep`: Deep merge of two records of such values.

Theorems:

- `merge_right_wins`: Where the right record has a key, its value comes out.
- `merge_keeps_left`: Where the right record has no such key, the left one's value is kept.
- `merge_keys_are_the_union`: The result has a key exactly when one of the two has it: nothing is lost, nothing invented.
- `merge_empty`: Merging with an empty record, on either side, changes nothing.
- `merge_with_itself`: Merging a record with itself changes nothing.
- `merge_flat_associative`: For flat records the grouping does not matter: (a, b), c is a, (b, c).
- `merge_order_free_without_shared_keys`: The order matters only where both have a key: with no key in common, either order gives the same.
- `merge_lists_lengths_add`: Merging two lists is the first followed by the second: lengths add up.
- `merge_lists_empty_and_grouping`: Merging lists: an empty list changes nothing, and the grouping does not matter.
- `merge_deep_merges_nested`: Nested records are merged, not overwritten: under a shared key, both records' fields survive.
- `merge_deep_plain_replaces`: When the right side holds a plain value under a key, it replaces whatever the left had.
- `merge_deep_keeps_and_adds`: A key only the left has is kept; a key only the right has is added.
- `merge_deep_not_associative`: Deep merge is not associative.

### join: several values into one, the other end of split


Definitions:

- `join`

Theorems:

- `join_after_split`: After a split, the joiner sees each function's result, in the order of the functions.
- `join_after_split_two`: With two functions: the joiner gets the first one's result, then the second one's.
- `join_identity_after_split`: Joining with "give me the list back" undoes nothing and loses nothing: split, then that join, is split.
- `join_sees_one_value_per_function`: The joiner is handed exactly as many values as there were functions.
- `reduce_is_a_join`: A reduce is a join: combining the values one by one is one way of joining them.
- `join_not_reached_after_a_failed_split`: When the split before it fails, the joiner is never consulted: the failure passes through.

### if-then: one test, two ways to go


Definitions:

- `ifThen`
- `ifThenOnly`

Theorems:

- `ifThen_passes`: When the test passes, the then-branch decides, whatever the else-branch is.
- `ifThen_fails`: When the test fails, the else-branch decides, whatever the then-branch is.
- `ifThen_same_branches`: The same thing on both branches makes the test irrelevant.
- `ifThen_negated_swaps`: Turning the test round swaps the branches.
- `ifThen_same_test_nested`: Asking the same question again inside a branch adds nothing.
- `ifThenOnly_result`: Without an else: a result when the test passes, nothing when it fails.
- `ifThenOnly_with_default`: Filling in the missing else gives the full form.
- `ifThen_is_select`: if-then is a select of one case, with the else as its default.
- `ifThen_chain_is_select`: A chain of if, else-if, else is a select of two cases with a default.
- `map_after_ifThen`: A step applied after the choice is the same as applying it on both branches.

### guard: check a value against several conditions and report every one that fails


Definitions:

- `guardErrors`
- `guard`: The guard's answer: the value itself when every condition passes, otherwise the messages.

Theorems:

- `guard_passes_iff`: It passes exactly when every condition passes.
- `guard_returns_the_value`: When it passes, the value comes back untouched.
- `guard_no_conditions`: No conditions: everything passes.
- `guard_reports_every_failure`: Every failing condition is reported: one message per failure, none left out.
- `guard_messages_bounded`: Never more messages than conditions.
- `guard_message_iff`: A message is reported exactly when it belongs to a condition that fails.
- `guard_joins`: Two lists of conditions, one after the other: the messages of the first, then of the second.
- `guard_both_iff_combined`: Passing two guards is the same as passing one guard with all the conditions.
- `guard_again`: Guarding a value that already passed, again, changes nothing.

### loop: repeat a step until a condition holds, or a limit is reached


Definitions:

- `stepN`: A step applied `n` times.
- `iterate`: The final state, whether the condition held at the end, and the number of steps taken.

Theorems:

- `iterate_steps_within_limit`: It always ends, within the limit.
- `iterate_result_is_the_step_repeated`: The final state is the starting state with the step applied exactly that many times.
- `iterate_flag_is_honest`: The flag says exactly whether the condition holds for the final state.
- `iterate_gave_up_only_at_the_limit`: If it did not finish, it used every step it was allowed: it was the limit that stopped it.
- `iterate_stops_at_the_first_done`: It never steps past a state where the condition holds: no state before the last one had it.
- `iterate_already_done`: A state where the condition already holds is returned as it is, with no step taken.
- `iterate_limit_zero`: A limit of zero takes no step.
- `iterate_larger_limit_same_answer`: Once it has finished within a limit, a larger limit changes nothing.

### debounce: wait for calm


Definitions:

- `DState`: What a debounced function remembers: when its timer runs out, and the call that is waiting.
- `DEv`: What can happen to a debounced function, each with the time it happens.
- `DEv.time`
- `dSettle`: A timer whose deadline has passed fires the waiting call, at the deadline.
- `dApply`
- `dStep`
- `dDrain`: What is left when the events stop: a running timer fires its waiting call.
- `dRun`
- `debounceRun`: Every firing of a debounced function, as (time, argument), given everything that happened to it.
- `dCalls`
- `dBurst`: The calls of a burst: each one arrives before the timer of the one before it has run out.
- `dLast`

Theorems:

- `debounce_single_call`: One call fires once, exactly `d` later, with its own argument.
- `debounce_second_call_replaces_first`: A second call inside the waiting time replaces the first: only the second fires, `d` after it.
- `debounce_spaced_calls_both_fire`: Two calls far enough apart both fire, each `d` after its own call.
- `debounce_cancel_fires_nothing`: Cancel before the timer runs out: nothing fires.
- `debounce_flush_fires_now_once`: Flush before the timer runs out: the waiting call fires at once, and only once.
- `debounce_flush_idle`: Flush with nothing waiting does nothing.
- `debounce_leading_single_fires_once`: Leading mode, one call: it fires at once, and not a second time when the timer runs out.
- `debounce_leading_burst`: Leading mode, a burst: the first call fires at once, the last one `d` after it.
- `debounce_leading_flush_ends_burst`: Leading mode: after a flush the burst is over, so the next call fires at once again.
- `debounce_never_fires_more_than_called`: It never fires more often than it was called, whatever the order of calls, cancels and flushes.
- `debounce_fires_only_what_was_called`: It never invents an argument: whatever it fires with was handed to it in some call.
- `debounce_burst_fires_last_only`: A burst of any length fires exactly once: with the last call's argument, `d` after the last call.
- Without a sentence (the name says it, or it is a helper step): `dSettle_length`, `dRun_length_le`, `dSettle_mem`, `dRun_mem`, `dRun_burst`

### throttle: at most once per interval


Definitions:

- `TEv`: What can happen to a throttled function, each with the time it happens.
- `TEv.time`
- `tSettle`: A window whose end has passed: the waiting call fires at the end, and that opens the next window.
- `tApply`
- `tStep`
- `tRun`
- `throttleRun`: Every firing of a throttled function, as (time, argument), given everything that happened to it.
- `tOrdered`: Events in time order, none before `now`.
- `tBound`: Nothing can fire before this: the end of the window if one is open, else now.
- `tCalls`

Theorems:

- `throttle_first_call_fires_at_once`: The first call fires at once.
- `throttle_call_in_window_ignored`: A call inside the window is ignored (without `trailing`).
- `throttle_call_after_window_fires`: A call after the window fires at once, like a first call.
- `throttle_zero_interval_every_call_fires`: An interval of zero: every call fires.
- `throttle_trailing_fires_last_at_window_end`: With `trailing`: of the calls inside the window, the last one fires, when the window ends.
- `throttle_cancel_drops_the_waiting_call`: Cancel drops the waiting call: nothing fires when the window ends.
- `throttle_cancel_keeps_the_window`: Cancel does not reopen the gate: a call still inside the window stays ignored.
- `throttle_trailing_only`: Leading off, trailing on: the first call does not fire at once; the last of the window fires at its end.
- `throttle_firings_at_least_an_interval_apart`: The point of throttle: whatever happens, in whatever mode, two firings are never closer than `d`.
- `throttle_never_fires_more_than_called`: It never fires more often than it was called.
- `throttle_fires_only_what_was_called`: It never invents an argument: whatever it fires with was handed to it in some call.
- Without a sentence (the name says it, or it is a helper step): `tStep_spacing`, `tRun_spacing`, `tStep_length`, `tCalls_cons`, `tRun_length_le`, `tStep_mem`, `tRun_mem`

### defer: do this later, unless cancelled


Definitions:

- `DeferOutcome`: How a deferred piece of work can end.
- `DeferResult`: What happened: the outcome, how many times the work ran, and when the promise settled.
- `deferOutcomeOf`
- `deferRun`: `work` is what the function would do if it ran; `cancels` are the times cancel is called.

Theorems:

- `defer_runs_once_at_the_delay`: Not cancelled: the work runs exactly once, exactly `d` after the call, never earlier.
- `defer_gives_the_value`: The promise gives the work's own value.
- `defer_gives_the_error_unchanged`: The work's own error comes out unchanged.
- `defer_cancel_in_time`: Cancelled in time: the work never runs, and the promise settles at once, at the cancel.
- `defer_cancel_too_late_changes_nothing`: A cancel after the work has run changes nothing.
- `defer_zero_delay_can_still_be_cancelled`: A delay of zero is still later: a cancel at the very instant of the call prevents the work.
- `defer_runs_at_most_once`: The work runs at most once, whatever is cancelled and when.
- `defer_did_not_run_iff_cancelled_in_time`: The work did not run exactly when some cancel came in time.
- `defer_cancelled_means_it_did_not_run`: The outcome says "cancelled" only when the work did not run: a cancel never hides a result.
- `defer_cancel_again_changes_nothing`: Cancelling again changes nothing: once a cancel has taken effect, later ones are ignored.

## Level 2: started

`import Uncode.Level2`, namespace `Res`. 54 definitions, 120 theorems.


### record


Definitions:

- `lastTime`: Time of the newest entry, or 0 for the empty log.
- `add`: Add an entry: refused unless it is a good record and not dated before the newest one.
- `Ordered`: Each entry is dated no earlier than the one before it (the list is newest first).
- `Good`: A good log: every entry is a good record, and time never goes backwards.

Theorems:

- `record_add_appends`: An accepted entry goes on the end and nothing before it changes.
- `record_add_keeps_good`: Adding to a good log gives a good log.
- `record_add_refuses`: Something that is not a good record never gets in.
- `record_add_refuses_the_past`: An entry dated before the newest one never gets in.
- `record_newest_is_latest`: In an ordered log the newest entry carries the latest time of all.
- Without a sentence (the name says it, or it is a helper step): `record_empty_good`

### result: success or failure, as a value


Definitions:

- `Res`
- `isOk`
- `isErr`
- `map`
- `mapErr`
- `flatMap`
- `flatMapErr`
- `fold`
- `unwrapOr`
- `all`: All of them, in order, or the first error.

Theorems:

- `result_ok_or_err_not_both`: A result is a success or a failure, never both and never neither.
- `result_map_identity`: Mapping with "do nothing" changes nothing.
- `result_map_composes`: Two maps in a row are one map with both steps.
- `result_map_error_passes_through`: An error passes through map untouched, whatever the function is: the function is not used.
- `result_mapErr_identity_and_ok`: mapErr leaves a success alone, and with "do nothing" changes nothing.
- `result_mapErr_composes`: Two mapErrs in a row are one with both steps.
- `result_map_and_mapErr_commute`: Changing the value and changing the error do not get in each other's way.
- `result_flatMap_left_identity`: Monad law, left identity: starting from a success is just calling the function.
- `result_flatMap_right_identity`: Monad law, right identity: chaining "wrap as success" changes nothing.
- `result_flatMap_associative`: Monad law, associativity: how a chain is bracketed does not matter.
- `result_flatMap_error_short_circuits`: The first error ends a chain: nothing after it is used.
- `result_map_is_flatMap`: map is flatMap that always succeeds.
- `result_orElse_ok_and_err`: Recovery (orElse, flatMapErr): a success is left alone, an error goes to the function.
- `result_orElse_right_identity`: Recovering by failing again with the same error changes nothing.
- `result_orElse_associative`: Recovery is associative too.
- `result_fold_picks_the_case`: fold calls exactly the handler for the case it is in.
- `result_fold_rebuilds`: Folding a result back into a result gives the same result: fold loses nothing.
- `result_unwrapOr`: unwrapOr gives the value of a success and the default for an error.
- `result_all_empty`: No results at all combine to a success with no values.
- `result_all_of_successes`: If every result is a success, `all` is a success with every value, in order.
- `result_all_first_error`: `all` fails with the first error, whatever comes after it.
- `result_all_ok_only_from_successes`: `all` succeeds only if every result was a success: it never drops or invents one.

### option: a value, or nothing


Definitions:

- `someCollapsing`: A "some" that turns null into nothing, as scenario S9 of the spec asked for.
- `fromNullable`: From a value that may be null: null gives nothing, anything else is wrapped.
- `toNullable`: To a value that may be null: nothing and a wrapped null both give null.
- `optEq`: Two options are equal when both are empty, or both hold values the given comparison calls equal.

Theorems:

- `option_some_or_none_not_both`: An option holds a value or is empty, never both and never neither.
- `option_map_identity`: Mapping with "do nothing" changes nothing.
- `option_map_composes`: Two maps in a row are one map with both steps.
- `option_map_none`: Nothing stays nothing through map, whatever the function is: the function is not used.
- `option_flatMap_left_identity`: Monad law, left identity: starting from a value is just calling the function.
- `option_flatMap_right_identity`: Monad law, right identity: chaining "wrap it" changes nothing.
- `option_flatMap_associative`: Monad law, associativity: how a chain is bracketed does not matter.
- `option_flatMap_none_short_circuits`: Nothing ends a chain: no later function is used.
- `option_map_is_flatMap`: map is flatMap that always gives a value.
- `option_filter_always_true`: Filter law: a test that always passes changes nothing.
- `option_filter_always_false`: A test that never passes leaves nothing.
- `option_filter_keeps_only_what_passes`: Filter never invents or changes a value: what comes out was in there and passes the test.
- `option_filter_twice_is_once`: Filtering twice with the same test is filtering once.
- `option_two_filters_are_one`: Two filters in a row are one filter with both tests.
- `option_fold_picks_the_case`: fold calls exactly the handler for the case it is in.
- `option_fold_rebuilds`: Folding an option back into an option gives the same option: fold loses nothing.
- `option_unwrapOr`: unwrapOr gives the value if there is one and the default if not.
- `option_collapsing_null_breaks_left_identity`: The spec's scenario S9 contradicts its own law 2.
- `option_nullable_round_trip`: A nullable value survives the trip into an option and back.
- `option_round_trip_loses_only_wrapped_null`: The other way round loses exactly one thing: an option holding null comes back as nothing.
- `option_equals_cases`: Nothing equals nothing, and a value never equals nothing, whatever the comparison.
- `option_equals_reflexive`: If every value equals itself, every option equals itself.
- `option_equals_symmetric`: If the comparison does not care about order, neither does comparing options.

### validator: checks that give back the value or say what is wrong


Definitions:

- `V`: A validator: the value back, or the messages that say what is wrong with it.
- `vAnd`: Both must pass, the first one first.
- `vPass`: The validator that always passes.
- `vOr`: Either may pass, the first one first.
- `vFail`: The validator that always fails, with nothing to say.
- `vMap`: Change the value after it has passed.
- `validate`: Run them in order and stop at the first that fails.
- `VRule`: A rule: a check, and the message to give when the check fails.
- `ofRule`: A rule as a validator: the value itself, or its one message.
- `collect`: The messages of every rule that fails, in the order of the rules.
- `validateAll`: Run every rule, whatever the others said, and give every message.

Theorems:

- `validator_and_associative`: Combining with "and" can be bracketed either way.
- `validator_and_identity`: The validator that always passes changes nothing when "and"-ed on either side.
- `validator_and_first_failure_wins`: With "and", the first failure is the answer and the second validator is not used.
- `validator_and_passes_iff`: "and" passes exactly when the first passes and the second passes on what the first gave back.
- `validator_or_associative`: Combining with "or" can be bracketed either way.
- `validator_or_identity`: The validator that always fails changes nothing when "or"-ed on either side.
- `validator_or_first_pass_wins`: With "or", the first pass is the answer and the second validator is not used.
- `validator_or_keeps_every_message`: When both sides of an "or" fail, no message is lost: both lists come out, first side first.
- `validator_map_identity_and_failure`: Changing the value with "do nothing" changes nothing, and a failure passes through a change untouched.
- `validate_nothing_passes`: No validators at all: the value passes, unchanged.
- `validate_append`: Running two lists one after the other is the "and" of running each.
- `collect_append`: The messages of two lists of rules are the messages of the first, then of the second.
- `collect_only_failing_rules`: Every message that comes out belongs to a rule that failed.
- `collect_one_message_per_failing_rule`: One message per failing rule: none dropped, none repeated.
- `collect_empty_iff_all_pass`: There is nothing to report exactly when every rule passes.
- `validateAll_passes_iff`: Collect-all passes exactly when every rule passes, and then gives the value back as it was.
- `validateAll_failure_is_every_message`: When collect-all fails, what it gives is exactly the list of failing rules' messages, and it is not empty.
- `validateAll_nothing_passes`: No rules at all: the value passes.
- `validator_modes_agree`: The two ways of running rules never disagree on pass or fail.
- `validator_first_error_is_first_collected`: Stopping at the first failure gives exactly the first message that collect-all would give.
- Without a sentence (the name says it, or it is a helper step): `validate_rules_cons`

### circuit-breaker: stop calling what keeps failing


Definitions:

- `BMode`
- `BState`: What a breaker remembers.
- `bStart`: A fresh breaker: closed, nothing counted.
- `bTick`: Before a call at time `t`: an open breaker whose wait is over becomes half-open.
- `bRecord`: After a call that ran at time `t` and succeeded (`true`) or failed (`false`).
- `bCall`: One call at time `t` whose work would succeed or fail.
- `bReset`: Reset by hand: closed, nothing counted.
- `bSound`: The count stays honest: a closed breaker has always seen fewer failures in a row than the limit.
- `bFailures`: Run `n` failing calls, one after the other, at the times given by `at`.

Theorems:

- `breaker_closed_lets_calls_through`: A closed breaker lets the call through.
- `breaker_open_refuses_without_calling`: An open breaker whose wait is not over refuses the call: the work is not run and nothing changes.
- `breaker_tries_again_after_the_wait`: Once the wait is over, the next call is let through as a trial.
- `breaker_success_resets_the_count`: A success while closed wipes the count of failures: only failures in a row count.
- `breaker_failure_below_the_limit_stays_closed`: A failure that does not reach the limit leaves the breaker closed, with one more counted.
- `breaker_opens_at_the_limit`: The failure that reaches the limit opens the breaker, at the time of that failure.
- `breaker_failed_trial_reopens`: One failed trial reopens the breaker and the wait starts again.
- `breaker_enough_good_trials_close`: Enough successful trials close the breaker, with nothing counted.
- `breaker_too_few_good_trials_stay_half_open`: Too few successful trials leave it half-open, with one more counted.
- `breaker_reset_closes`: Reset closes the breaker from any state, with nothing counted.
- `breaker_enough_failures_in_a_row_open_it`: The promise of the brick: from a closed breaker, enough failures in a row always open it, whenever they happen.
- Without a sentence (the name says it, or it is a helper step): `breaker_count_stays_below_the_limit`

### fetcher: retry, timeout and fallback put together


Definitions:

- `toRes`: An attempt's outcome as a level 2 result.
- `fetchAttempts`: How many attempts a fetch makes.
- `fetchRun`: A fetch with retry: the result of the last attempt made.
- `fetchWithFallback`: A fetch with retry and a fallback that is given the last error.
- `chainTime`: How long `n` attempts take in all: each attempt, and the pause after each but the last.
- `fetchWholeLimit`: One limit over the whole chain of attempts, as SPEC.md's law says.
- `perAttempt`: A limit on each attempt, as scenario S10 says: an attempt that is too slow counts as a failed attempt with the error `tooSlow`, and the next attempt gets a fresh limit.

Theorems:

- `fetcher_attempts_within_the_limit`: At least one attempt is made, and never more than the limit.
- `fetcher_result_is_the_last_attempts`: What comes out is what the last attempt gave: a value, or that attempt's own error, unchanged.
- `fetcher_first_success_is_the_answer`: If the first attempt succeeds, that is the answer and no other attempt is made.
- `fetcher_earlier_attempts_all_failed`: Every attempt before the last one failed with an error that was worth retrying.
- `fetcher_without_retry_is_one_attempt`: Without retry (a limit of one, or none) a fetch is its single attempt.
- `fetcher_fallback_not_used_on_success`: The fallback is not used when the fetch succeeds: the answer does not depend on it.
- `fetcher_fallback_decides_after_failure`: When every attempt has failed, the fallback is given the last error and decides the answer.
- `chainTime_at_least_each_attempt`: One slow attempt is enough: the whole chain takes at least as long as any attempt in it.
- `fetcher_whole_limit_in_time`: A chain that finishes inside the limit gives what it would have given with no limit.
- `fetcher_whole_limit_too_late`: A chain that runs past the limit times out, whatever its attempts gave.
- `fetcher_per_attempt_slow_then_good_succeeds`: Scenario S10: the first attempt is too slow, the second is quick and good.
- `fetcher_whole_limit_slow_then_good_times_out`: The same run under SPEC.md's law (one limit over the whole chain) times out instead.

### pool: a fixed number of resources, shared


Definitions:

- `PState`: What a pool remembers: resources lying idle, resources handed out, and who is waiting, first in line first.
- `pStart`: A fresh pool: nothing made yet, nobody waiting.
- `pAcquire`: `w` asks for a resource.
- `pRelease`: A resource is given back.
- `pGiveUp`: `w` gives up waiting.
- `pSound`: What must always hold: never more resources than the size, and nobody waits while one lies idle or while there is room to make one.

Theorems:

- `pool_starts_sound`: A fresh pool is sound.
- `pool_acquire_keeps_it_sound`: Asking never breaks the promise: still at most `size` resources, and nobody waits needlessly.
- `pool_release_keeps_it_sound`: Giving back never breaks the promise either.
- `pool_give_up_keeps_it_sound`: Giving up a place in line never breaks it.
- `pool_idle_resource_is_reused`: An idle resource is handed over at once, and none is made.
- `pool_makes_one_while_there_is_room`: With nothing idle and room left, a new one is made and handed over at once.
- `pool_full_means_wait`: A full pool makes nothing more: the asker joins the end of the line and the counts do not move.
- `pool_release_serves_the_first_in_line`: A resource given back goes straight to the first in line: it never lies idle while someone waits.
- `pool_release_with_no_line_goes_idle`: With nobody waiting, a resource given back lies idle for the next asker.
- `pool_release_of_nothing_changes_nothing`: Giving back when nothing is out changes nothing: a pool cannot be made to grow by extra releases.
- `pool_release_then_acquire_makes_nothing`: What was given back and then asked for again is the same resource: nothing new is made.
- `pool_give_up_keeps_the_order`: Whoever gives up leaves the line, and the order of everyone else is kept.

### scheduler: run this later, or again and again


Definitions:

- `scheduleRun`: A one-time schedule is a deferred call.
- `repeatTimes`: The times a repeating task runs, when it is cancelled at time `stop`: every `interval`, strictly before `stop`.
- `repeatTimesImmediate`: The same with `immediate`: one more run, at the start.

Theorems:

- `schedule_runs_once_at_the_delay`: Not cancelled: the task runs exactly once, exactly `delay` after it was scheduled.
- `schedule_cancelled_in_time_never_runs`: Cancelled in time: the task never runs, and whoever waits is told at once.
- `schedule_late_cancel_changes_nothing`: A cancel after the task has run changes nothing: the result stands.
- `schedule_cancelled_only_if_it_did_not_run`: "Cancelled" is reported only when the task did not run.
- `repeating_never_runs_after_the_cancel`: Nothing runs at or after the cancel.
- `repeating_runs_on_the_interval`: Every run is at a whole number of intervals after the start, and never at the start itself.
- `repeating_number_of_runs`: How many runs there are: one per whole interval that fits before the cancel.
- `repeating_runs_are_evenly_spaced`: The runs are evenly spaced: the k-th one (counting from 0) is at `(k + 1) * interval`.
- `repeating_cancelled_early_never_runs`: Cancelled before the first interval is over: it never runs.
- `repeating_longer_only_adds_runs`: Letting it run longer only adds runs at the end: the earlier ones are the same.
- `repeating_immediate_adds_one_run_at_the_start`: `immediate` adds exactly one run, at the start, and changes none of the others.
- `repeating_immediate_cancelled_at_once_never_runs`: Cancelled in the same instant it was started, even an `immediate` task never runs.

## Level 3: the gate

`import Uncode.Level3`, namespace `Uncode.L3`. 12 definitions, 22 theorems.


### gate


Definitions:

- `Status`
- `Req`: One request: who asked, whether its rule needs approval and from how many different people (`need`), who may approve (`may`; the requester is excluded separately), where it stands, and who has approved so far.
- `Ev`
- `openReq`: A fresh request: waiting when its rule needs an approval, allowed otherwise.
- `openChecked`: A fresh request under a rule that also wants a passing check: it waits.
- `step`: One event.
- `run`: A whole history: every event must be accepted.
- `Past`: What holds of every request the gate has handled: the approvers are different people, none is the requester, each was permitted, and if the request got past waiting without being denied, under a rule that needs approval, there are at least `need` of them.
- `Backed`
- `isStart`
- `starts`: How many times a history says "start".
- `Checked`: What holds of every request the gate has handled: whoever made the last passing check is not the requester and was permitted to check, and if the rule wants a check and the request got past waiting without being denied, such a check exists.

Theorems:

- `gate_step_keeps_rule`: A step never changes who asked, what the rule demands, or who may approve.
- `gate_past_needs_approval`: The point of the gate.
- `gate_done_needs_approval`: The same, read for a finished action.
- `gate_start_needs_approval`: And for one that has only begun: nothing touches the outside world before the approvals are in.
- `gate_two_approvers`: With "two approvers": a done request was approved by two different people other than the requester.
- `gate_no_self_approval`: Nobody approves their own request.
- `gate_no_double_approval`: The same person cannot approve twice.
- `gate_waiting_cannot_run`: A waiting request cannot run.
- `gate_final`: Denied, done and failed are final: nothing is accepted after them.
- `gate_past_stays`: Once an action has started, every later event leaves it started, done or failed, and none of them is another start.
- `gate_starts_at_most_once`: Whatever events arrive, in whatever order, an accepted history holds at most one start: the gate never lets the same action touch the outside world twice.
- `gate_free_rule_runs`: A rule that needs no approval: the requester, and only the requester, can run it at once.
- `gate_open_needs_check`: Whatever events arrive, in whatever order: under a rule that wants a check, a request that is allowed, started, done or failed has a passing check behind it, made by someone other than the requester who was permitted to check.
- `gate_no_self_check`: Nobody checks their own request.
- `gate_no_approval_unchecked`: Under a rule that wants a check, no approval counts before a check has passed.
- Without a sentence (the name says it, or it is a helper step): `gate_open_backed`, `gate_step_keeps_backed`, `gate_run_keeps_backed`, `gate_no_restart`, `gate_open_checked`, `gate_step_keeps_checked`, `gate_run_keeps_checked`
