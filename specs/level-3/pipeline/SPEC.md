# SPEC: pipeline

## Purpose
Multi-stage data processing with error handling, logging, and rollback. The "assembly line" cell: each stage transforms data, with full observability and failure recovery.

## Composed From (Level 2)
- `transformer`: individual stages
- `result`: typed stage outputs
- `emitter`: stage lifecycle events
- `validator`: inter-stage validation
- `circuit-breaker`: stage-level resilience

## Interface (pseudocode)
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

## Behavior
- Stages execute in order, each receiving previous stage's output
- If any stage fails: pipeline stops, returns PipelineError with stage name + error
- PipelineError includes: which stage failed, the input to that stage, the error
- Rollback: on failure, rollback functions run in reverse order for all completed stages
- Validation: if validate fails, stage doesn't execute, pipeline errors
- Retry: stage retries N times before declaring failure
- Events emitted at each stage for monitoring/logging
- runDry: returns the stage names in order without executing (for debugging)
- Each stage is independently testable: it's just a function
- Pipeline is immutable: .stage() returns a new pipeline
- Result type flows through: stage types compose across the chain

## Rules proved (29 Nov 2026)
Proved in Lean (`pipeline_*` in `proofs/lean/Uncode/Level3.lean`) on a model: a pipeline is a list
of stages; a stage's function fails a given number of times before it succeeds, it may be retried a
given number of times, its validation passes or not, it has a rollback or not. The code is tested
against these rules.
- **When every stage passes,** each runs in order on the previous output, and nothing is rolled back.
- **A stage whose validation fails is never tried;** the pipeline stops there.
- **A stage is tried at most `retry + 1` times;** one that fails more often than that stops the pipeline.
- **A failure names the stage and the input it was given, and nothing after it starts.**
- **Rollback runs only for the stages that completed, newest first;** the failing stage is not rolled back.

### The code against the definition itself (29 Nov 2026)
`scripts/pipeline_diff.py` runs the definition, through Lean's interpreter
(`proofs/lean/diff/PipelineDiff.lean`), beside the pipeline in Python, TypeScript and Go, with up to
six stages. The result and the order of starts (heard through the pipeline's own events), tries,
completions and rollbacks must agree. In the test suite: 800 cases, all three agree. Four faults
planted in the Python pipeline were caught: rollback oldest first (47 of 800 cases disagreed), one
try too few (the check stopped at once), the failing stage rolled back too (279), validation
ignored (175).

### Fixed (29 Nov 2026, reproduced before the fix)
- **Python: a retry below zero crashed `run`** (`UnboundLocalError`) instead of giving a result.
- **Python and TypeScript: pipelines built from one builder shared their listeners,** so a listener
  on one heard the runs of another. Each built pipeline now has its own, as in Go.
- **Go: a stage that panicked took the panic up to the caller of `Run`,** and nothing was rolled
  back. It now fails with `ErrPanicked`.

### Choices made where this spec was silent (29 Nov 2026)
- **A retry count is rounded down; one below zero counts as none,** in all three (Go gave three
  tries, TypeScript retried 1.5 twice).
- **A timeout of 0 means no timeout,** in all three (Python failed every call).

### What a rollback is given (decided 30 Nov 2026)
`rollback(input, error)`, as the interface says, in all three languages: the stage's input and the
error that stopped the pipeline. Until then Python and TypeScript gave the input and the stage's
**output**. An undo of what a stage produced needs that output, so it is still there, as a third
argument in TypeScript, and in Python for a rollback with a parameter named `output` (by name, not
by count: `lambda inp, err, i=i: ...` keeps its own third parameter). Go's rollback
takes the input and the error only. **A rollback written for the old order must be changed:** its
second argument is now the error.

