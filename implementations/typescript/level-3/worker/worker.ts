/**
 * worker — Level 3 Primitive
 * Long-running async task processor with lifecycle management.
 *
 * Composes from:
 *   - Level-1 retry (task retry)
 *   - Level-1 timeout (per-task timeout)
 *   - Level-2 result (Result type)
 *   - Level-2 emitter (event system)
 */

import { retry } from '../../level-1/retry/index'
import { timeout, TimeoutError } from '../../level-1/timeout/index'
import { type Result, ok, err } from '../../level-2/result/index'
import { emitter as createEmitter } from '../../level-2/emitter/index'

// ─── Types ─────────────────────────────────────────────────────────────────────

/** Worker lifecycle status. */
export type WorkerStatus = 'idle' | 'running' | 'stopping' | 'stopped'

/** Worker event types. */
export type WorkerEvent =
  | 'task:start'
  | 'task:complete'
  | 'task:error'
  | 'worker:start'
  | 'worker:stop'

/** Worker throughput metrics. */
export interface WorkerMetrics {
  readonly completed: number
  readonly failed: number
  readonly pending: number
  readonly avgDuration: number
}

/** Configuration for worker creation. */
export interface WorkerOptions<T> {
  readonly concurrency?: number
  readonly retries?: number
  readonly timeoutMs?: number
  readonly onProgress?: (task: T) => void
}

/** The worker handle. */
export interface Worker<T, R> {
  /** Start processing submitted tasks. */
  start(): void
  /** Graceful stop -- finish current tasks, reject queued. */
  stop(): Promise<void>
  /** Immediate stop -- abort everything. */
  kill(): void
  /** Queue a task, returns promise that resolves when task completes. */
  submit(task: T): Promise<Result<R, unknown>>
  /** Current lifecycle status. */
  status(): WorkerStatus
  /** Throughput metrics. */
  metrics(): WorkerMetrics
  /** Subscribe to events. Returns unsubscribe. */
  on(event: WorkerEvent, fn: (...args: unknown[]) => void): () => void
}

// ─── Queue item ────────────────────────────────────────────────────────────────

interface QueueItem<T, R> {
  readonly task: T
  readonly resolve: (result: Result<R, unknown>) => void
}

// ─── Implementation ────────────────────────────────────────────────────────────

/**
 * Create a long-running async task processor with concurrency, retries, and timeout.
 *
 * @example
 * const w = worker(async (n: number) => n * 2, { concurrency: 4 })
 * w.start()
 * const result = await w.submit(21)
 * // result: Ok(42)
 */
export function worker<T, R>(
  taskFn: (task: T) => R | Promise<R>,
  options: WorkerOptions<T> = {},
): Worker<T, R> {
  const {
    concurrency = 1,
    retries = 0,
    timeoutMs,
    onProgress,
  } = options

  const emitterInstance = createEmitter()
  let workerStatus: WorkerStatus = 'idle'
  const queue: Array<QueueItem<T, R>> = []
  let active = 0
  let stopResolve: (() => void) | null = null
  let stopPromise: Promise<void> | null = null

  let completed = 0
  let failed = 0
  let totalDuration = 0

  const checkDone = (): void => {
    if (workerStatus === 'stopping' && active === 0) {
      while (queue.length > 0) {
        queue.shift()!.resolve(err(new Error('Worker stopped')))
      }
      workerStatus = 'stopped'
      emitterInstance.emit('worker:stop', undefined)
      stopResolve?.()
    }
  }

  const runTask = async (item: QueueItem<T, R>): Promise<void> => {
    active++
    emitterInstance.emit('task:start', item.task)
    onProgress?.(item.task)

    const start = Date.now()

    try {
      const run = () => taskFn(item.task)
      let resultValue: R

      if (retries > 0) {
        resultValue = timeoutMs !== undefined
          ? await retry(() => timeout(run, timeoutMs), { maxAttempts: retries + 1, delayMs: 0 })
          : await retry(run, { maxAttempts: retries + 1, delayMs: 0 })
      } else {
        resultValue = timeoutMs !== undefined
          ? await timeout(run, timeoutMs)
          : await run()
      }

      totalDuration += Date.now() - start
      completed++
      emitterInstance.emit('task:complete', resultValue)
      item.resolve(ok(resultValue))
    } catch (e) {
      failed++
      emitterInstance.emit('task:error', e)
      item.resolve(err(e))
    } finally {
      active--
      pump()
      checkDone()
    }
  }

  const pump = (): void => {
    while (workerStatus === 'running' && active < concurrency && queue.length > 0) {
      void runTask(queue.shift()!)
    }
  }

  return {
    start(): void {
      if (workerStatus !== 'idle' && workerStatus !== 'stopped') return
      workerStatus = 'running'
      emitterInstance.emit('worker:start', undefined)
      pump()
    },

    stop(): Promise<void> {
      if (workerStatus === 'stopped') return Promise.resolve()
      if (workerStatus === 'stopping') return stopPromise!
      workerStatus = 'stopping'
      stopPromise = new Promise<void>((resolve) => { stopResolve = resolve })
      checkDone()
      return stopPromise
    },

    kill(): void {
      workerStatus = 'stopped'
      while (queue.length > 0) {
        queue.shift()!.resolve(err(new Error('Worker killed')))
      }
      emitterInstance.emit('worker:stop', undefined)
    },

    submit(task: T): Promise<Result<R, unknown>> {
      return new Promise<Result<R, unknown>>((resolve) => {
        if (workerStatus === 'stopped') {
          resolve(err(new Error('Worker stopped')))
          return
        }
        queue.push({ task, resolve })
        if (workerStatus === 'running') pump()
      })
    },

    status: () => workerStatus,

    metrics: () => ({
      completed,
      failed,
      pending: queue.length,
      avgDuration: completed === 0 ? 0 : totalDuration / completed,
    }),

    on(event: WorkerEvent, fn: (...args: unknown[]) => void): () => void {
      return emitterInstance.on(event, fn as (data: unknown) => void)
    },
  }
}

export default { worker, TimeoutError }
