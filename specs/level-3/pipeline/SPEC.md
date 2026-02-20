# SPEC: pipeline

## Purpose
Multi-stage data processing with error handling, logging, and rollback. The "assembly line" cell — each stage transforms data, with full observability and failure recovery.

## Composed From (Level 2)
- `transformer` — individual stages
- `result` — typed stage outputs
- `emitter` — stage lifecycle events
- `validator` — inter-stage validation
- `circuit-breaker` — stage-level resilience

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
  timeout?: number                 (per-stage timeout)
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
- Each stage is independently testable — it's just a function
- Pipeline is immutable — .stage() returns a new pipeline
- Result type flows through: stage types compose across the chain
