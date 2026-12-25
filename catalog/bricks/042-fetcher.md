# 042 · fetcher

Level 2 (Compounds) · family: Outside world · introduced 2026-03-03

## What it is

HTTP/data fetching with built-in retry, timeout, error handling: no try/catch needed.

## Interface

#### `fetcher(url, options?) → promise<result<response, error>>`
Fetch with resilience built-in.
```
fetcher('/api/users/1') → promise<result<data, fetchError>>
```

#### Options
- `retry: { attempts: 3, backoff: 'exponential' }`
- `timeout: 5000` (ms). **In Python this is seconds:** `timeout=5.0`; `total_timeout`, `base_delay` and `max_delay` too
- `headers: { ... }`
- `body: data`

#### `retry(fn, options) → promise<result>`
Auto-retry on failure.
```
retry(fetchUser, { attempts: 3, backoff: 'exponential' })
```

#### `timeout(promise, ms) → promise<result>`
Add timeout to async operation.
```
timeout(fetch(...), 5000)
```

#### `mapResponse(result, fn) → result`
Transform response if success.
```
mapResponse(fetcher(url), validateSchema) → result<validated, error>
```

#### `fallback(result1, result2) → promise<result>`
Try first, fallback to second if error.
```
fallback(fetchAPI1, fetchAPI2)
```

## Built from

Imports, in the TypeScript code: [retry](032-retry.md) (level 1), [timeout](037-timeout.md) (level 1).

## Used by

[api-client](054-api-client.md) (level 3).

## Rules proved

12 theorems in `proofs/lean/Uncode/Level2.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `fetcher_attempts_within_the_limit`: At least one attempt is made, and, with a limit of at least one, never more than the limit.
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

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-2/fetcher` |
| Python | `implementations/python/level-2/fetcher` |
| Go | `implementations/go/level-2/fetcher` |
| Rust | `implementations/rust/level-2/src/fetcher.rs` |
| lunna | `implementations/lunna/level-2/fetcher.lunna` |
| Reasoning pattern | `implementations/reasoning/level-2/fetcher` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/fetcher_diff.py`, 300 cases.

## Faults found

15 rows in `BUGS.md`: 9 failed the spec as it stood, 4 were choices where the spec was silent, 0 were missing parts, 2 were wrong statements in the spec. Rows 10, 89 to 93, 406, 715 to 716, 722, 744, 797 to 800.

## Spec

`specs/level-2/fetcher/SPEC.md`, `specs/level-2/fetcher/SCENARIOS.md`
