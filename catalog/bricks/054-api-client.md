# 054 · api-client

Level 3 (Components) · family: Outside world · introduced 2026-03-03

## What it is

A complete HTTP client with resilience, serialization, and auth. The "talk to external services" cell.

## Interface

```
apiClient(baseUrl, options?) → Client

Options:
  headers: Record<string, string>
  auth: { type: 'bearer' | 'basic' | 'api-key', credentials }
  timeout: number
  retries: number
  circuitBreaker: { failureThreshold, resetTimeMs }

client.get(path, params?)     → Promise<Result<T, E>>
client.post(path, body?)      → Promise<Result<T, E>>
client.put(path, body?)       → Promise<Result<T, E>>
client.delete(path)           → Promise<Result<T, E>>
client.request(method, path, options) → Promise<Result<T, E>>

client.use(middleware)         → Client  (add request/response interceptor)
client.clone(overrides)       → Client  (new client with merged options)
```

## Built from

Imports, in the TypeScript code: [retry](032-retry.md) (level 1), [timeout](037-timeout.md) (level 1), [circuit-breaker](040-circuit-breaker.md) (level 2), [fetcher](042-fetcher.md) (level 2), [result](049-result.md) (level 2).

## Used by

No other brick imports it.

## Rules proved

7 theorems in `proofs/lean/Uncode/Level3.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `api_no_retry_on_client_error`: A client error is not tried again: one try, and the breaker's count goes back to 0.
- `api_tries_bounded`: A call never reaches the service more than `retries + 1` times.
- `api_open_refuses`: With the breaker open, a call is refused at once: no try reaches the service, nothing changes.
- `api_retry_until_success`: Transient failures are tried again: after `n` of them, with tries enough and the breaker not reaching its threshold, a success is the result, after `n + 1` tries, and the count is back to 0.
- `api_failure_counts_every_try`: When every try fails, the call gives the last failure, and the breaker counted each try.
- `api_join_one_slash`: However many slashes either side has, the result is the same: exactly one at the seam.
- `api_join_keeps_the_path`: The path is kept as it is after its leading slashes.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-3/api-client` |
| Python | `implementations/python/level-3/api-client` |
| Go | `implementations/go/level-3/api-client` |
| Rust | `implementations/rust/level-3/src/api_client.rs` |
| lunna | `implementations/lunna/level-3/api_client.lunna` |
| Reasoning pattern | `implementations/reasoning/level-3/api-client` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/api_client_diff.py`, 600 cases.

## Faults found

13 rows in `BUGS.md`: 6 failed the spec as it stood, 7 were choices where the spec was silent, 0 were missing parts, 0 were wrong statements in the spec. Rows 236 to 245, 715, 722, 725.

## Spec

`specs/level-3/api-client/SPEC.md`, `specs/level-3/api-client/SCENARIOS.md`
