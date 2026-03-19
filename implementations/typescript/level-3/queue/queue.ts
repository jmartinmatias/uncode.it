/**
 * queue — Level 3 Primitive
 * Async message queue with consumers, retry, and dead-letter handling.
 *
 * Features: FIFO, configurable retry with backoff, dead-letter queue,
 * multiple consumers (round-robin), pause/resume, drain, maxSize.
 *
 * Composes from:
 *   - Level-2 emitter (event system)
 */

import { emitter as createL2Emitter } from '../../level-2/emitter/index'

// ─── Event system ─────────────────────────────────────────────────────────────

/** Queue event map. */
export interface QueueEventMap<T> {
  push: T
  consume: T
  retry: { message: T; attempt: number }
  'dead-letter': T
  drain: undefined
}

type QueueEvent = keyof QueueEventMap<unknown>
type Unsubscribe = () => void

// ─── Types ────────────────────────────────────────────────────────────────────

/** Backoff strategy for retries. */
export type BackoffStrategy = 'fixed' | 'exponential'

/** Configuration for queue creation. */
export interface QueueOptions {
  readonly maxSize?: number
  readonly maxRetries?: number
  readonly retryDelayMs?: number
  readonly backoff?: BackoffStrategy
}

/** Message handler function. */
export type MessageHandler<T> = (message: T) => void | Promise<void>

/** The queue handle. */
export interface Queue<T> {
  /** Push a single message. */
  push(message: T): void
  /** Push multiple messages at once. */
  pushBatch(messages: T[]): void
  /** Register a consumer. Returns unsubscribe. */
  consume(handler: MessageHandler<T>): Unsubscribe
  /** Pause consumption. Messages accumulate. */
  pause(): void
  /** Resume consumption. */
  resume(): void
  /** Number of pending messages. */
  size(): number
  /** Messages that failed after max retries. */
  deadLetter(): T[]
  /** Peek at the next message without consuming. */
  peek(): T | undefined
  /** Remove all pending messages. */
  clear(): void
  /** Wait until all current messages are consumed. */
  drain(): Promise<void>
  /** Subscribe to queue events. */
  on<E extends QueueEvent>(event: E, handler: (data: QueueEventMap<T>[E]) => void): Unsubscribe
}

// ─── Implementation ───────────────────────────────────────────────────────────

interface QueueEntry<T> {
  readonly message: T
  attempts: number
}

const sleep = (ms: number): Promise<void> =>
  new Promise((resolve) => setTimeout(resolve, ms))

/**
 * Create an async message queue with consumers, retry, and dead-letter support.
 *
 * @example
 * const q = queue<string>({ maxRetries: 2, retryDelayMs: 500 })
 * q.consume(msg => console.log(msg))
 * q.push('hello')
 */
export function queue<T>(options: QueueOptions = {}): Queue<T> {
  const {
    maxSize,
    maxRetries = 3,
    retryDelayMs = 1000,
    backoff = 'fixed',
  } = options

  const computeDelay = (attempt: number): number =>
    backoff === 'exponential'
      ? retryDelayMs * Math.pow(2, attempt - 1)
      : retryDelayMs

  const items: QueueEntry<T>[] = []
  const dead: T[] = []
  const consumers: MessageHandler<T>[] = []
  const emitterInstance = createL2Emitter<Record<string, unknown>>()

  let paused = false
  let processing = false
  let consumerIndex = 0
  let drainResolvers: Array<() => void> = []

  const notifyDrainIfEmpty = (): void => {
    if (items.length === 0) {
      emitterInstance.emit('drain', undefined)
      const resolvers = drainResolvers
      drainResolvers = []
      for (const resolve of resolvers) resolve()
    }
  }

  const processNext = async (): Promise<void> => {
    if (processing || paused || items.length === 0 || consumers.length === 0) return

    processing = true

    while (!paused && items.length > 0 && consumers.length > 0) {
      const entry = items.shift()!
      const handler = consumers[consumerIndex % consumers.length]
      consumerIndex++

      try {
        await Promise.resolve(handler(entry.message))
        emitterInstance.emit('consume', entry.message)
      } catch {
        entry.attempts++
        if (entry.attempts <= maxRetries) {
          emitterInstance.emit('retry', { message: entry.message, attempt: entry.attempts })
          const delay = computeDelay(entry.attempts)
          if (delay > 0) await sleep(delay)
          items.unshift(entry)
        } else {
          dead.push(entry.message)
          emitterInstance.emit('dead-letter', entry.message)
        }
      }
    }

    processing = false
    notifyDrainIfEmpty()
  }

  const scheduleProcess = (): void => {
    void Promise.resolve().then(processNext)
  }

  return {
    push(message: T): void {
      if (maxSize !== undefined && items.length >= maxSize) {
        throw new Error(`Queue is full (maxSize=${maxSize})`)
      }
      items.push({ message, attempts: 0 })
      emitterInstance.emit('push', message)
      scheduleProcess()
    },

    pushBatch(messages: T[]): void {
      for (const msg of messages) {
        if (maxSize !== undefined && items.length >= maxSize) {
          throw new Error(`Queue is full (maxSize=${maxSize})`)
        }
        items.push({ message: msg, attempts: 0 })
        emitterInstance.emit('push', msg)
      }
      scheduleProcess()
    },

    consume(handler: MessageHandler<T>): Unsubscribe {
      consumers.push(handler)
      scheduleProcess()
      return () => {
        const idx = consumers.indexOf(handler)
        if (idx !== -1) consumers.splice(idx, 1)
      }
    },

    pause(): void { paused = true },

    resume(): void {
      paused = false
      scheduleProcess()
    },

    size: () => items.length,

    deadLetter: () => [...dead],

    peek: () => items[0]?.message,

    clear(): void { items.length = 0 },

    async drain(): Promise<void> {
      if (items.length === 0) return
      return new Promise<void>((resolve) => {
        drainResolvers.push(resolve)
      })
    },

    on<E extends QueueEvent>(event: E, handler: (data: QueueEventMap<T>[E]) => void): Unsubscribe {
      return emitterInstance.on(event as string, handler as (data: unknown) => void)
    },
  }
}

export default queue
