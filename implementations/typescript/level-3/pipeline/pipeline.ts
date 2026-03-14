/**
 * pipeline — Level 3 Primitive
 * Multi-stage data processing with error handling and rollback.
 *
 * Composes:
 *   - retry  (level-1/retry)   — per-stage retry
 *   - timeout (level-1/timeout) — per-stage timeout
 *   - validator (level-2/validator) — per-stage validation
 */

import { retry } from '../../level-1/retry/index'
import { timeout } from '../../level-1/timeout/index'
import { validator, Validator } from '../../level-2/validator/index'

// ─── Result type ──────────────────────────────────────────────────────────────

export type Result<T, E> =
  | { ok: true; value: T }
  | { ok: false; error: E }

function Ok<T>(value: T): Result<T, never> {
  return { ok: true, value }
}

function Err<E>(error: E): Result<never, E> {
  return { ok: false, error }
}

// ─── Error types ──────────────────────────────────────────────────────────────

export interface PipelineError {
  stage: string
  input: unknown
  error: unknown
}

// ─── Stage definition ─────────────────────────────────────────────────────────

export interface StageOptions {
  validate?: Validator<unknown>
  retry?: number
  timeout?: number
  rollback?: (input: unknown, output: unknown) => void | Promise<void>
}

interface StageDefinition {
  name: string
  fn: (input: unknown) => unknown | Promise<unknown>
  options: StageOptions
}

// ─── Event system ─────────────────────────────────────────────────────────────

export interface PipelineEventMap {
  'stage:start': { stage: string; input: unknown }
  'stage:complete': { stage: string; input: unknown; output: unknown }
  'stage:error': PipelineError
  'pipeline:complete': { output: unknown }
  'pipeline:error': PipelineError
}

type PipelineEvent = keyof PipelineEventMap

type Unsubscribe = () => void

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type AnyHandler = (...args: any[]) => void

class EventEmitter {
  private listeners = new Map<string, Set<AnyHandler>>()

  on(event: string, handler: AnyHandler): Unsubscribe {
    if (!this.listeners.has(event)) {
      this.listeners.set(event, new Set())
    }
    this.listeners.get(event)!.add(handler)
    return () => {
      this.listeners.get(event)?.delete(handler)
    }
  }

  emit(event: string, data?: unknown): void {
    this.listeners.get(event)?.forEach(handler => {
      try { handler(data) } catch (_) { /* ignore listener errors */ }
    })
  }
}

// ─── Pipeline ─────────────────────────────────────────────────────────────────

export interface Pipeline<Input, Output> {
  run(input: Input): Promise<Result<Output, PipelineError>>
  runDry(input: Input): string[]
  on<E extends PipelineEvent>(event: E, handler: (data: PipelineEventMap[E]) => void): Unsubscribe
}

// ─── Builder ─────────────────────────────────────────────────────────────────

class PipelineBuilder<Input, Output> {
  private stages: StageDefinition[]
  private errorHandler: ((err: PipelineError) => void) | undefined
  private emitter: EventEmitter

  constructor(
    stages: StageDefinition[],
    errorHandler?: (err: PipelineError) => void,
    emitter?: EventEmitter
  ) {
    this.stages = stages
    this.errorHandler = errorHandler
    this.emitter = emitter ?? new EventEmitter()
  }

  stage(
    name: string,
    fn: (input: unknown) => unknown | Promise<unknown>,
    options: StageOptions = {}
  ): PipelineBuilder<Input, unknown> {
    // Immutable: return new builder with appended stage
    return new PipelineBuilder<Input, unknown>(
      [...this.stages, { name, fn, options }],
      this.errorHandler,
      this.emitter
    )
  }

  onError(handler: (err: PipelineError) => void): PipelineBuilder<Input, Output> {
    return new PipelineBuilder<Input, Output>(
      this.stages,
      handler,
      this.emitter
    )
  }

  build(): Pipeline<Input, Output> {
    const stages = this.stages
    const errorHandler = this.errorHandler
    const emitter = this.emitter

    const pipelineObj: Pipeline<Input, Output> = {
      on<E extends PipelineEvent>(event: E, handler: (data: PipelineEventMap[E]) => void): Unsubscribe {
        return emitter.on(event, handler as AnyHandler)
      },

      runDry(_input: Input): string[] {
        return stages.map(s => s.name)
      },

      async run(input: Input): Promise<Result<Output, PipelineError>> {
        let current: unknown = input
        const completed: Array<{ stage: StageDefinition; input: unknown; output: unknown }> = []

        for (const stage of stages) {
          const stageInput = current
          emitter.emit('stage:start', { stage: stage.name, input: stageInput })

          // Validate
          if (stage.options.validate) {
            const vResult = stage.options.validate(stageInput)
            if (!vResult.isOk()) {
              const pipelineErr: PipelineError = {
                stage: stage.name,
                input: stageInput,
                error: new Error((vResult.errors ?? ['Validation failed']).join(', ')),
              }
              emitter.emit('stage:error', pipelineErr)
              emitter.emit('pipeline:error', pipelineErr)
              errorHandler?.(pipelineErr)

              // Rollback in reverse
              await rollbackCompleted(completed)

              return Err(pipelineErr)
            }
          }

          // Execute with optional retry and timeout
          let operation = () => Promise.resolve(stage.fn(stageInput))

          if (stage.options.timeout && stage.options.timeout > 0) {
            const ms = stage.options.timeout
            const inner = operation
            operation = () => timeout(inner, ms)
          }

          try {
            let result: unknown
            if (stage.options.retry && stage.options.retry > 0) {
              result = await retry(operation, {
                maxAttempts: stage.options.retry + 1,
                delayMs: 0,
                backoff: 'fixed',
              })
            } else {
              result = await operation()
            }

            completed.push({ stage, input: stageInput, output: result })
            current = result
            emitter.emit('stage:complete', { stage: stage.name, input: stageInput, output: result })
          } catch (err) {
            const pipelineErr: PipelineError = {
              stage: stage.name,
              input: stageInput,
              error: err,
            }
            emitter.emit('stage:error', pipelineErr)
            emitter.emit('pipeline:error', pipelineErr)
            errorHandler?.(pipelineErr)

            // Rollback in reverse
            await rollbackCompleted(completed)

            return Err(pipelineErr)
          }
        }

        emitter.emit('pipeline:complete', { output: current })
        return Ok(current as Output)
      },
    }

    return pipelineObj
  }
}

async function rollbackCompleted(
  completed: Array<{ stage: StageDefinition; input: unknown; output: unknown }>
): Promise<void> {
  for (let i = completed.length - 1; i >= 0; i--) {
    const { stage, input, output } = completed[i]
    if (stage.options.rollback) {
      try {
        await Promise.resolve(stage.options.rollback(input, output))
      } catch (_) { /* ignore rollback errors */ }
    }
  }
}

// ─── Public API ───────────────────────────────────────────────────────────────

export function pipeline<Input = unknown>(): PipelineBuilder<Input, Input> {
  return new PipelineBuilder<Input, Input>([])
}

export default pipeline
