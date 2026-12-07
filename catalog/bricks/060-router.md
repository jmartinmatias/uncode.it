# 060 · router

Level 3 (Components) · family: Flow of work · introduced 2026-03-03

## What it is

Route inputs to handlers based on patterns. The "dispatcher" cell — matches incoming requests/messages/events to the right handler with parameter extraction.

## Interface

```
router()
  .route(pattern, handler)
  .route(pattern, handler)
  .fallback(handler)
  .build() → Router

router.match(input)   → Result<{ handler, params }, NoMatch>
router.handle(input)  → Promise<Result<output, Error>>
```

## Built from

Imports, in the TypeScript code: [result](049-result.md) (level 2).

## Used by

[api-gateway](064-api-gateway.md) (level 4).

A change here reaches 2 bricks in all. Beyond the ones above, through them: [web-service](073-web-service.md) (level 5).

## Rules proved

10 theorems in `proofs/lean/Uncode/Level3.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `router_first_match_wins`: The first route that fits wins, whatever comes after it.
- `router_skips_what_does_not_fit`: A route that does not fit is passed over: the answer is that of the routes after it.
- `router_fallback`: When no route fits, the fallback answers, with no parameters; with no fallback, nothing does (the router gives an error).
- `router_exact`: A pattern of literals only fits exactly its own path, with no parameters.
- `router_params_checked`: The parameters are the pattern's, in order: each is named as in the pattern, and its value is a segment of the input that is not empty and passed that parameter's check.
- `router_mount`: A mounted router answers for every input under its prefix, given the rest of the path; what it answers is the answer.
- `router_mount_outside`: An input outside the prefix never reaches the mounted router.
- `router_mounted_fallback_keeps_its_prefix`: A mounted router with a fallback keeps everything under its prefix: the routes after it never see those inputs.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-3/router` |
| Python | `implementations/python/level-3/router` |
| Go | `implementations/go/level-3/router` |
| Rust | `implementations/rust/level-3/src/router.rs` |
| lunna | `implementations/lunna/level-3/router.lunna` |
| Reasoning pattern | `implementations/reasoning/level-3/router` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/router_diff.py`, 1000 cases.

## Faults found

8 rows in `BUGS.md`: 2 failed the spec as it stood, 4 were choices where the spec was silent, 2 were missing parts, 0 were wrong statements in the spec. Rows 219 to 226.

## Spec

`specs/level-3/router/SPEC.md`, `specs/level-3/router/SCENARIOS.md`
