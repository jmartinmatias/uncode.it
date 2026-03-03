/**
 * worker — Level 3 Primitive
 * Long-running async task processor with lifecycle management.
 * Composes from level-1/retry and level-1/timeout.
 */

import { retry } from '../../level-1/retry/index'
import { timeout, TimeoutError } from '../../level-1/timeout/index'

// ─── Result types (inline) ─────────────────────────────────────────────────────

type Ok<T> = { ok: true; value: T }
type Err<E> = { ok: false; error: E }
type Result<T, E = unknown> = Ok<T> | Err<E>

function ok<T>(value: T): Ok<T> { return { ok: true, value } }
function err<E>(error: E): Err<E> { return { ok: false, error } }

// ─── Types ─────────────────────────────────────────────────────────────────────

export type WorkerStatus = 'idle' | 'running' | 'stopping' | 'stopped'

export type WorkerEvent =
  | 'task:start'
  | 'task:complete'
  | 'task:error'
  | 'worker:start'
  | 'worker:stop'

export interface WorkerMetrics {
  completed: number
  failed: number
  pending: number
  avgDuration: number
}

export interface WorkerOptions<T> {
  concurrency?: number
  retries?: number
  timeoutMs?: number
  onProgress?: (task: T) => void
}

export interface Worker<T, R> {
  start(): void
  stop(): Promise<void>
  kill(): void
  submit(task: T): Promise<Result<R, unknown>>
  status(): WorkerStatus
  metrics(): WorkerMetrics
  on(event: WorkerEvent, fn: (...args: unknown[]) => void): () => void
}

// ─── Simple event emitter (inline) ─────────────────────────────────────────────

class EventEmitter {
  private _listeners = new Map<string, Array<(...args: unknown[]) => void>>()

  on(event: string, fn: (...args: unknown[]) => void): () => void {
    if (!this._listeners.has(event)) this._listeners.set(event, [])
    this._listeners.get(event)!.push(fn)
    return () => {
      const list = this._listeners.get(event)
      if (list) {
        const idx = list.indexOf(fn)
        if (idx !== -1) list.splice(idx, 1)
      }
    }
  }

  emit(event: string, ...args: unknown[]): void {
    const list = this._listeners.get(event)
    if (list) {
      for (const fn of [...list]) {
        try { fn(...args) } catch { /* continue */ }
      }
    }
  }
}

// ─── Queue item ────────────────────────────────────────────────────────────────

interface QueueItem<T, R> {
  task: T
  resolve: (result: Result<R, unknown>) => void
}

// ─── Implementation ────────────────────────────────────────────────────────────

export function worker<T, R>(
  taskFn: (task: T) => R | Promise<R>,
  options: WorkerOptions<T> = {}
): Worker<T, R> {
  const {
    concurrency = 1,
    retries = 0,
    timeoutMs,
    onProgress,
  } = options

  const _emitter = new EventEmitter()
  let _status: WorkerStatus = 'idle'
  const _queue: Array<QueueItem<T, R>> = []
  let _active = 0
  let _stopResolve: (() => void) | null = null

  // Metrics
  let _completed = 0
  let _failed = 0
  const _durations: number[] = []

  // Deferred stop: resolves when all active tasks drain
  let _stopPromise: Promise<void> | null = null

  function _checkDone() {
    if (_status === 'stopping' && _active === 0) {
      // Reject all pending queued tasks
      while (_queue.length > 0) {
        const item = _queue.shift()!
        item.resolve(err(new Error('Worker stopped')))
      }
      _status = 'stopped'
      _emitter.emit('worker:stop')
      if (_stopResolve) _stopResolve()
    }
  }

  async function _runTask(item: QueueItem<T, R>) {
    _active++
    _emitter.emit('task:start', item.task)
    if (onProgress) onProgress(item.task)

    const start = Date.now()

    try {
      let resultValue: R

      const run = () => taskFn(item.task)

      if (retries > 0) {
        if (timeoutMs !== undefined) {
          resultValue = await retry(
            () => timeout(run, timeoutMs),
            { maxAttempts: retries + 1, delayMs: 0 }
          )
        } else {
          resultValue = await retry(run, { maxAttempts: retries + 1, delayMs: 0 })
        }
      } else {
        if (timeoutMs !== undefined) {
          resultValue = await timeout(run, timeoutMs)
        } else {
          resultValue = await run()
        }
      }

      const duration = Date.now() - start
      _durations.push(duration)
      _completed++
      _emitter.emit('task:complete', resultValue, item.task)
      item.resolve(ok(resultValue))
    } catch (e) {
      _failed++
      _emitter.emit('task:error', e, item.task)
      item.resolve(err(e))
    } finally {
      _active--
      _pump()
      _checkDone()
    }
  }

  function _pump() {
    while (_status === 'running' && _active < concurrency && _queue.length > 0) {
      const item = _queue.shift()!
      void _runTask(item)
    }
  }

  return {
    start() {
      if (_status !== 'idle' && _status !== 'stopped') return
      _status = 'running'
      _emitter.emit('worker:start')
      _pump()
    },

    stop(): Promise<void> {
      if (_status === 'stopped') return Promise.resolve()
      if (_status === 'stopping') return _stopPromise!

      _status = 'stopping'
      _stopPromise = new Promise<void>(resolve => {
        _stopResolve = resolve
      })
      _checkDone()
      return _stopPromise
    },

    kill() {
      _status = 'stopped'
      // Reject all queued tasks
      while (_queue.length > 0) {
        const item = _queue.shift()!
        item.resolve(err(new Error('Worker killed')))
      }
      _emitter.emit('worker:stop')
    },

    submit(task: T): Promise<Result<R, unknown>> {
      return new Promise<Result<R, unknown>>(resolve => {
        if (_status === 'stopped') {
          resolve(err(new Error('Worker stopped')))
          return
        }
        const item: QueueItem<T, R> = { task, resolve }
        _queue.push(item)
        if (_status === 'running') _pump()
      })
    },

    status(): WorkerStatus {
      return _status
    },

    metrics(): WorkerMetrics {
      const avg = _durations.length === 0
        ? 0
        : _durations.reduce((a, b) => a + b, 0) / _durations.length
      return {
        completed: _completed,
        failed: _failed,
        pending: _queue.length,
        avgDuration: avg,
      }
    },

    on(event: WorkerEvent, fn: (...args: unknown[]) => void): () => void {
      return _emitter.on(event, fn)
    },
  }
}

export default { worker, TimeoutError }
