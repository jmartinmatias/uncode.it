# 047 · option

Level 2 (Compounds) · family: Values · introduced 2026-03-03

## What it is

Eliminates null pointer exceptions by encoding "nothing" as a first-class value type.

## Built from

Imports no other brick.

## Used by

[cache](055-cache.md) (level 3).

A change here reaches 12 bricks in all. Beyond the ones above, through them: [api-gateway](064-api-gateway.md) (level 4), [auth-system](065-auth-system.md) (level 4), [data-pipeline](067-data-pipeline.md) (level 4), [notification-system](069-notification-system.md) (level 4), [agent](071-agent.md) (level 5), [web-service](073-web-service.md) (level 5), [council](074-council.md) (level 6), [evolver](075-evolver.md) (level 6), [factory](076-factory.md) (level 6), [federation](077-federation.md) (level 7), [genesis](078-genesis.md) (level 7).

## Rules proved

23 theorems in `proofs/lean/Uncode/Level2.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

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

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-2/option` |
| Python | `implementations/python/level-2/option` |
| Go | `implementations/go/level-2/option` |
| Rust | `implementations/rust/level-2/src/option.rs` |
| lunna | `implementations/lunna/level-2/option.lunna` |
| Reasoning pattern | `implementations/reasoning/level-2/option` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

7 rows in `BUGS.md`: 2 failed the spec as it stood, 3 were choices where the spec was silent, 1 were missing parts, 1 were wrong statements in the spec. Rows 74 to 77, 198, 208, 673.

## Spec

`specs/level-2/option/SPEC.md`, `specs/level-2/option/SCENARIOS.md`
