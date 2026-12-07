# 056 · middleware

Level 3 (Components) · family: Flow of work · introduced 2026-03-03

## What it is

Composable request/response interceptor chain. The "onion" cell — each layer wraps the next, can modify input before and output after. Express/Koa-style but functional.

## Interface

```
middleware(fn) → Middleware

Where fn: (input, next) → Promise<output>
  next: (input?) → Promise<output>  (call next middleware in chain)

middleware.compose(m1, m2, ..., mN) → Middleware  (left-to-right wrapping)
middleware.use(fn)                  → Middleware   (append to chain)
middleware.run(input)               → Promise<Result<output, Error>>
```

## Built from

Imports, in the TypeScript code: [result](049-result.md) (level 2).

## Used by

[api-gateway](064-api-gateway.md) (level 4), [auth-system](065-auth-system.md) (level 4), [agent](071-agent.md) (level 5), [cli-tool](072-cli-tool.md) (level 5).

A change here reaches 10 bricks in all. Beyond the ones above, through them: [web-service](073-web-service.md) (level 5), [council](074-council.md) (level 6), [evolver](075-evolver.md) (level 6), [factory](076-factory.md) (level 6), [federation](077-federation.md) (level 7), [genesis](078-genesis.md) (level 7).

## Rules proved

4 theorems in `proofs/lean/Uncode/Level3.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `middleware_stop_runs_nothing_after`: A layer that stops answers by itself: what comes after it is never run and changes nothing.
- `middleware_failure_runs_nothing_after`: A layer that fails before calling the next: what comes after it is never run.
- `middleware_onion`: The onion: when every layer passes on, each is entered in order and left in the reverse order, and the answer is the input with every change on the way in and on the way out.
- `middleware_error_comes_out`: An error inside comes out as an error: a layer that passes on answers none when the next does, and is not left normally.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-3/middleware` |
| Python | `implementations/python/level-3/middleware` |
| Go | `implementations/go/level-3/middleware` |
| Rust | `implementations/rust/level-3/src/middleware.rs` |
| lunna | `implementations/lunna/level-3/middleware.lunna` |
| Reasoning pattern | `implementations/reasoning/level-3/middleware` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/middleware_diff.py`, 800 cases.

## Faults found

1 rows in `BUGS.md`: 1 failed the spec as it stood, 0 were choices where the spec was silent, 0 were missing parts, 0 were wrong statements in the spec. Rows 212.

## Spec

`specs/level-3/middleware/SPEC.md`, `specs/level-3/middleware/SCENARIOS.md`
