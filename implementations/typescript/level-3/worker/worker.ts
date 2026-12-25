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
  /** The spec's name for timeoutMs (milliseconds). Until 29 Nov 2026 it was not read: a worker
   *  given { timeout: 50 } as the spec writes it had no time limit at all. */
  readonly timeout?: number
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
  /** Set once the submitter has its answer: a task is answered exactly once. */
  answered: boolean
}

// How many tasks may run at once: a whole number, at least 1. Zero, a negative number or
// not-a-number would mean no task ever runs and every submit waits for ever.
const wholeLimit = (n: number): number =>
  Number.isNaN(n) || n < 1 ? 1 : Math.floor(n)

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
/** A first-in, first-out line whose shift does not move what is left (added 29 Nov 2026). An
 *  array's shift moves every element once it holds more than about 16,000: taking 40,000 off the
 *  front took 128 ms, 160,000 took 21 s, so a backlog made every step slower. */
class Fifo<T> {
  private items: (T | undefined)[] = []
  private head = 0
  get length(): number { return this.items.length - this.head }
  push(x: T): void { this.items.push(x) }
  shift(): T | undefined {
    if (this.head >= this.items.length) return undefined
    const x = this.items[this.head]
    this.items[this.head++] = undefined
    if (this.head > 1024 && this.head * 2 > this.items.length) { this.items = this.items.slice(this.head); this.head = 0 }
    return x
  }
  unshift(x: T): void { if (this.head > 0) this.items[--this.head] = x; else this.items.unshift(x) }
  first(): T | undefined { return this.items[this.head] }
  clear(): void { this.items = []; this.head = 0 }
}

export function worker<T, R>(
  taskFn: (task: T) => R | Promise<R>,
  options: WorkerOptions<T> = {},
): Worker<T, R> {
  const { retries = 0, onProgress } = options
  const timeoutMs = options.timeoutMs ?? options.timeout
  const concurrency = wholeLimit(options.concurrency ?? 1)

  const emitterInstance = createEmitter()
  let workerStatus: WorkerStatus = 'idle'
  const queue = new Fifo<QueueItem<T, R>>()
  let active = 0
  // The tasks that are running now, so that kill can answer them.
  const running = new Set<QueueItem<T, R>>()
  // Kill is for good: a killed worker does not start again.
  let killed = false

  const answer = (item: QueueItem<T, R>, result: Result<R, unknown>): void => {
    if (item.answered) return
    item.answered = true
    item.resolve(result)
  }
  // A listener or progress callback that throws must not lose the task or stop the worker. An async
  // one that rejects neither: until 25 Dec 2026 nobody held its promise, which ends the program.
  const safely = (fn: () => unknown): void => {
    try { Promise.resolve(fn()).catch(() => {}) } catch { /* the caller's own code failed; the task goes on */ }
  }
  let stopResolve: (() => void) | null = null
  let stopPromise: Promise<void> | null = null

  let completed = 0
  let failed = 0
  let totalDuration = 0

  const checkDone = (): void => {
    if (workerStatus === 'stopping' && active === 0) {
      while (queue.length > 0) {
        answer(queue.shift()!, err(new Error('Worker stopped')))
      }
      workerStatus = 'stopped'
      safely(() => emitterInstance.emit('worker:stop', undefined))
      stopResolve?.()
      stopResolve = null
    }
  }

  const runTask = async (item: QueueItem<T, R>): Promise<void> => {
    active++
    running.add(item)
    safely(() => emitterInstance.emit('task:start', item.task))
    safely(() => onProgress?.(item.task))

    const start = Date.now()
    let outcome: Result<R, unknown>
    try {
      // A killed task is not tried, nor tried again. Until 25 Dec 2026 its tries went on after kill.
      const alive = () => running.has(item)
      if (!alive()) return
      const run = () => taskFn(item.task)
      let resultValue: R

      if (retries > 0) {
        resultValue = timeoutMs !== undefined
          ? await retry(() => timeout(run, timeoutMs), { maxAttempts: retries + 1, delayMs: 0, shouldRetry: alive })
          : await retry(run, { maxAttempts: retries + 1, delayMs: 0, shouldRetry: alive })
      } else {
        resultValue = timeoutMs !== undefined
          ? await timeout(run, timeoutMs)
          : await run()
      }
      outcome = ok(resultValue)
    } catch (e) {
      outcome = err(e)
    }

    // Killed while this task ran: it was answered by kill, and it counts for nothing.
    if (!running.has(item)) return
    running.delete(item)
    active--
    if (outcome.kind === 'ok') {
      totalDuration += Date.now() - start
      completed++
      const value = outcome.value
      safely(() => emitterInstance.emit('task:complete', value))
    } else {
      failed++
      const error = outcome.error
      safely(() => emitterInstance.emit('task:error', error))
    }
    answer(item, outcome)
    pump()
    checkDone()
  }

  const pump = (): void => {
    while (workerStatus === 'running' && active < concurrency && queue.length > 0) {
      void runTask(queue.shift()!)
    }
  }

  return {
    start(): void {
      if (killed) return
      if (workerStatus !== 'idle' && workerStatus !== 'stopped') return
      workerStatus = 'running'
      safely(() => emitterInstance.emit('worker:start', undefined))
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
      const wasStopped = workerStatus === 'stopped'
      killed = true
      workerStatus = 'stopped'
      while (queue.length > 0) {
        answer(queue.shift()!, err(new Error('Worker killed')))
      }
      // The running tasks are answered now. Their work cannot be interrupted from here, but
      // whatever it gives later is ignored: no count, no event.
      for (const item of running) answer(item, err(new Error('Worker killed')))
      running.clear()
      active = 0
      if (!wasStopped) safely(() => emitterInstance.emit('worker:stop', undefined))
      // Whoever is waiting on stop() is told too.
      stopResolve?.()
      stopResolve = null
    },

    submit(task: T): Promise<Result<R, unknown>> {
      return new Promise<Result<R, unknown>>((resolve) => {
        if (workerStatus === 'stopped') {
          resolve(err(new Error('Worker stopped')))
          return
        }
        queue.push({ task, resolve, answered: false })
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
