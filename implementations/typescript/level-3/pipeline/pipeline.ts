/**
 * pipeline — Level 3 Primitive
 * Multi-stage data processing with error handling, validation, and rollback.
 *
 * Composes from:
 *   - Level-1 retry (per-stage retry)
 *   - Level-1 timeout (per-stage timeout)
 *   - Level-2 validator (per-stage validation)
 *   - Level-2 result (Result type)
 *   - Level-2 emitter (stage lifecycle events)
 */

import { retry } from '../../level-1/retry/index'
import { timeout } from '../../level-1/timeout/index'
import { type Validator } from '../../level-2/validator/index'
import { type Result, ok as Ok, err as Err } from '../../level-2/result/index'
import { emitter as createL2Emitter } from '../../level-2/emitter/index'

// ─── Error types ──────────────────────────────────────────────────────────────

/** Error payload when a pipeline stage fails. */
export interface PipelineError {
  readonly stage: string
  readonly input: unknown
  readonly error: unknown
}

// ─── Stage definition ─────────────────────────────────────────────────────────

/** Per-stage options: validation, retry, timeout, rollback. */
export interface StageOptions {
  readonly validate?: Validator<unknown>
  readonly retry?: number
  readonly timeout?: number
  /** Undo on failure: the stage's input and the error that stopped the pipeline, as the spec says
   * (until 30 Nov 2026 the second argument was the stage's output, which is now the third). */
  readonly rollback?: (input: unknown, error: unknown, output: unknown) => void | Promise<void>
}

interface StageDefinition {
  readonly name: string
  readonly fn: (input: unknown) => unknown | Promise<unknown>
  readonly options: StageOptions
}

// ─── Event system ─────────────────────────────────────────────────────────────

/** Pipeline event map. */
export interface PipelineEventMap {
  'stage:start': { stage: string; input: unknown }
  'stage:complete': { stage: string; input: unknown; output: unknown }
  'stage:error': PipelineError
  'pipeline:complete': { output: unknown }
  'pipeline:error': PipelineError
}

type PipelineEvent = keyof PipelineEventMap
type Unsubscribe = () => void

// ─── Pipeline ─────────────────────────────────────────────────────────────────

/** The built pipeline handle. */
export interface Pipeline<Input, Output> {
  /** Run the pipeline with input. */
  run(input: Input): Promise<Result<Output, PipelineError>>
  /** Return stage names without executing. */
  runDry(input: Input): string[]
  /** Subscribe to pipeline events. */
  on<E extends PipelineEvent>(event: E, handler: (data: PipelineEventMap[E]) => void): Unsubscribe
}

// ─── Rollback helper ─────────────────────────────────────────────────────────

async function rollbackCompleted(
  completed: ReadonlyArray<{ stage: StageDefinition; input: unknown; output: unknown }>,
  error: unknown,
): Promise<void> {
  for (let i = completed.length - 1; i >= 0; i--) {
    const { stage, input, output } = completed[i]
    if (stage.options.rollback) {
      try { await stage.options.rollback(input, error, output) } catch { /* ignore rollback errors */ }
    }
  }
}

// ─── Builder ─────────────────────────────────────────────────────────────────

/**
 * Immutable pipeline builder. Each `.stage()` and `.onError()` call
 * returns a new builder instance.
 */
class PipelineBuilder<Input, Output> {
  private readonly stages: readonly StageDefinition[]
  private readonly errorHandler: ((err: PipelineError) => void) | undefined
  private readonly emitterInstance: ReturnType<typeof createL2Emitter>

  constructor(
    stages: readonly StageDefinition[] = [],
    errorHandler?: (err: PipelineError) => void,
    emitterInstance?: ReturnType<typeof createL2Emitter>,
  ) {
    this.stages = stages
    this.errorHandler = errorHandler
    this.emitterInstance = emitterInstance ?? createL2Emitter()
  }

  /** Add a processing stage. Returns a new (immutable) builder. */
  stage(
    name: string,
    fn: (input: unknown) => unknown | Promise<unknown>,
    options: StageOptions = {},
  ): PipelineBuilder<Input, unknown> {
    return new PipelineBuilder<Input, unknown>(
      [...this.stages, { name, fn, options }],
      this.errorHandler,
      this.emitterInstance,
    )
  }

  /** Set a global error handler. Returns a new (immutable) builder. */
  onError(handler: (err: PipelineError) => void): PipelineBuilder<Input, Output> {
    return new PipelineBuilder<Input, Output>(
      this.stages,
      handler,
      this.emitterInstance,
    )
  }

  /** Build the pipeline. */
  build(): Pipeline<Input, Output> {
    const stages = this.stages
    const errorHandler = this.errorHandler
    // Each pipeline gets its own listeners (until 29 Nov 2026 every pipeline built from one
    // builder shared them, so a listener on one heard the runs of another).
    const emitter = createL2Emitter()

    return {
      on<E extends PipelineEvent>(event: E, handler: (data: PipelineEventMap[E]) => void): Unsubscribe {
        return emitter.on(event, handler as (data: unknown) => void)
      },

      runDry: () => stages.map((s) => s.name),

      async run(input: Input): Promise<Result<Output, PipelineError>> {
        let current: unknown = input
        const completed: Array<{ stage: StageDefinition; input: unknown; output: unknown }> = []

        for (const stage of stages) {
          const stageInput = current
          emitter.emit('stage:start', { stage: stage.name, input: stageInput })

          if (stage.options.validate) {
            const vResult = stage.options.validate(stageInput)
            if (!vResult.isOk()) {
              const pipelineErr: PipelineError = {
                stage: stage.name,
                input: stageInput,
                error: new Error(vResult.getErrors().join(', ') || 'Validation failed'),
              }
              emitter.emit('stage:error', pipelineErr)
              emitter.emit('pipeline:error', pipelineErr)
              errorHandler?.(pipelineErr)
              await rollbackCompleted(completed, pipelineErr)
              return Err(pipelineErr)
            }
          }

          let operation = () => Promise.resolve(stage.fn(stageInput))

          if (stage.options.timeout && stage.options.timeout > 0) {
            const ms = stage.options.timeout
            const inner = operation
            operation = () => timeout(inner, ms)
          }

          try {
            // Rounded down, as in Python (a retry of 1.5 tried twice more until 29 Nov 2026).
            const retries = Number.isFinite(stage.options.retry) ? Math.floor(stage.options.retry as number) : 0
            const result = retries > 0
              ? await retry(operation, { maxAttempts: retries + 1, delayMs: 0, backoff: 'fixed' })
              : await operation()

            completed.push({ stage, input: stageInput, output: result })
            current = result
            emitter.emit('stage:complete', { stage: stage.name, input: stageInput, output: result })
          } catch (e) {
            const pipelineErr: PipelineError = { stage: stage.name, input: stageInput, error: e }
            emitter.emit('stage:error', pipelineErr)
            emitter.emit('pipeline:error', pipelineErr)
            errorHandler?.(pipelineErr)
            await rollbackCompleted(completed, pipelineErr)
            return Err(pipelineErr)
          }
        }

        emitter.emit('pipeline:complete', { output: current })
        return Ok(current as Output)
      },
    }
  }
}

// ─── Public API ───────────────────────────────────────────────────────────────

/**
 * Create a new pipeline builder for multi-stage data processing with rollback.
 *
 * @example
 * const p = pipeline<string>()
 *   .stage('parse', JSON.parse)
 *   .stage('validate', validate)
 *   .build()
 * const result = await p.run('{"name":"x"}')
 */
export function pipeline<Input = unknown>(): PipelineBuilder<Input, Input> {
  return new PipelineBuilder<Input, Input>()
}

export default pipeline
