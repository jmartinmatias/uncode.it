# 049 · result

Level 2 (Compounds) · family: Values · introduced 2026-03-03

## What it is

Represent computation outcomes (success or failure) as first-class values, eliminating try/catch and enabling composable error handling.

## Built from

Imports no other brick.

## Used by

[api-client](054-api-client.md) (level 3), [middleware](056-middleware.md) (level 3), [monitor](057-monitor.md) (level 3), [pipeline](058-pipeline.md) (level 3), [router](060-router.md) (level 3), [state-machine](061-state-machine.md) (level 3), [worker](063-worker.md) (level 3), [api-gateway](064-api-gateway.md) (level 4), [auth-system](065-auth-system.md) (level 4), [bug-detector](066-bug-detector.md) (level 4), [data-pipeline](067-data-pipeline.md) (level 4), [notification-system](069-notification-system.md) (level 4), [task-engine](070-task-engine.md) (level 4), [kept-machine](096-kept-machine.md) (level 5).

A change here reaches 22 bricks in all. Beyond the ones above, through them: [agent](071-agent.md) (level 5), [cli-tool](072-cli-tool.md) (level 5), [web-service](073-web-service.md) (level 5), [council](074-council.md) (level 6), [evolver](075-evolver.md) (level 6), [factory](076-factory.md) (level 6), [federation](077-federation.md) (level 7), [genesis](078-genesis.md) (level 7).

## Rules proved

22 theorems in `proofs/lean/Uncode/Level2.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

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

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-2/result` |
| Python | `implementations/python/level-2/result` |
| Go | `implementations/go/level-2/result` |
| Rust | `implementations/rust/level-2/src/result.rs` |
| lunna | `implementations/lunna/level-2/result.lunna` |
| Reasoning pattern | `implementations/reasoning/level-2/result` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

2 rows in `BUGS.md`: 1 failed the spec as it stood, 1 were choices where the spec was silent, 0 were missing parts, 0 were wrong statements in the spec. Rows 198 to 199.

## Spec

`specs/level-2/result/SPEC.md`, `specs/level-2/result/SCENARIOS.md`
