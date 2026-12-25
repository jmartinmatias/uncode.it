# 058 · pipeline

Level 3 (Components) · family: Flow of work · introduced 2026-03-03

## What it is

Multi-stage data processing with error handling, logging, and rollback. The "assembly line" cell: each stage transforms data, with full observability and failure recovery.

## Interface

```
pipeline()
  .stage(name, fn, options?)
  .stage(name, fn, options?)
  .onError(handler)
  .build() → Pipeline

Stage options:
  validate?: (input) → Result     (validate before stage runs)
  retry?: number                   (retry on failure)
  timeout?: number                 (per-stage timeout, in ms; in Python it is seconds)
  rollback?: (input, error) → void (undo on failure)

pipeline.run(input)    → Promise<Result<output, PipelineError>>
pipeline.runDry(input) → string[]  (return stage names without executing)
pipeline.on(event, fn) → unsubscribe

Events: 'stage:start', 'stage:complete', 'stage:error', 'pipeline:complete', 'pipeline:error'
```

## Built from

Imports, in the TypeScript code: [retry](032-retry.md) (level 1), [timeout](037-timeout.md) (level 1), [emitter](041-emitter.md) (level 2), [result](049-result.md) (level 2), [validator](053-validator.md) (level 2).

## Used by

[data-pipeline](067-data-pipeline.md) (level 4).

A change here reaches 2 bricks in all. Beyond the ones above, through them: [web-service](073-web-service.md) (level 5).

## Rules proved

5 theorems in `proofs/lean/Uncode/Level3.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `pipeline_invalid_never_runs`: A stage whose validation fails is never tried: the pipeline stops there, names the stage and the input it was given, and rolls back what was done.
- `pipeline_retry_bounded`: A stage that fails more times than it may be retried is tried exactly `retry + 1` times, and the pipeline stops there with that stage and its input.
- `pipeline_all_pass`: When every stage passes, each runs once in order on the previous output, and nothing is rolled back.
- `pipeline_failure`: A failure after some stages passed: the result names the failing stage and the input it was given, nothing after it starts, and the completed stages are rolled back (in reverse order, by `pipeline_rollback_reverse`).
- `pipeline_rollback_reverse`: Rollback runs in the reverse order of completion, only for completed stages that have one.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-3/pipeline` |
| Python | `implementations/python/level-3/pipeline` |
| Go | `implementations/go/level-3/pipeline` |
| Rust | `implementations/rust/level-3/src/pipeline.rs` |
| lunna | `implementations/lunna/level-3/pipeline.lunna` |
| Reasoning pattern | `implementations/reasoning/level-3/pipeline` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pipeline_diff.py`, 800 cases.

## Faults found

9 rows in `BUGS.md`: 6 failed the spec as it stood, 2 were choices where the spec was silent, 0 were missing parts, 1 were wrong statements in the spec. Rows 213 to 218, 414, 492, 744.

## Spec

`specs/level-3/pipeline/SPEC.md`, `specs/level-3/pipeline/SCENARIOS.md`
