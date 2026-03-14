/**
 * queue — Level 3 Primitive
 * Async message queue with consumers and dead-letter handling.
 *
 * Features: FIFO, retry with delay, dead-letter, multiple consumers
 * (round-robin), pause/resume, drain, maxSize.
 *
 * Composes from:
 *   - Level-2 emitter (event system)
 */

import { emitter as createL2Emitter } from '../../level-2/emitter/index'

// ─── Event system ─────────────────────────────────────────────────────────────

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

export type BackoffStrategy = 'fixed' | 'exponential'

export interface QueueOptions {
  maxSize?: number
  maxRetries?: number
  retryDelayMs?: number
  /** Backoff strategy for retries. Defaults to 'fixed'. */
  backoff?: BackoffStrategy
}

export type MessageHandler<T> = (message: T) => void | Promise<void>

export interface Queue<T> {
  push(message: T): void
  pushBatch(messages: T[]): void
  consume(handler: MessageHandler<T>): Unsubscribe
  pause(): void
  resume(): void
  size(): number
  deadLetter(): T[]
  peek(): T | undefined
  clear(): void
  drain(): Promise<void>
  on<E extends QueueEvent>(event: E, handler: (data: QueueEventMap<T>[E]) => void): Unsubscribe
}

// ─── Implementation ───────────────────────────────────────────────────────────

interface QueueEntry<T> {
  message: T
  attempts: number
}

function sleep(ms: number): Promise<void> {
  return new Promise(resolve => setTimeout(resolve, ms))
}

/** Create an async message queue with consumers, retry, and dead-letter support. */
export function queue<T>(options: QueueOptions = {}): Queue<T> {
  const {
    maxSize,
    maxRetries = 3,
    retryDelayMs = 1000,
    backoff = 'fixed',
  } = options

  function computeDelay(attempt: number): number {
    if (backoff === 'exponential') {
      return retryDelayMs * Math.pow(2, attempt - 1)
    }
    return retryDelayMs
  }

  const items: QueueEntry<T>[] = []
  const dead: T[] = []
  const consumers: MessageHandler<T>[] = []
  const emitter = createL2Emitter<Record<string, unknown>>()

  let paused = false
  let processing = false
  let consumerIndex = 0

  // Drain waiters
  let drainResolvers: Array<() => void> = []

  function notifyDrainIfEmpty(): void {
    if (items.length === 0) {
      emitter.emit('drain', undefined)
      drainResolvers.forEach(resolve => resolve())
      drainResolvers = []
    }
  }

  async function processNext(): Promise<void> {
    if (processing || paused || items.length === 0 || consumers.length === 0) {
      return
    }

    processing = true

    while (!paused && items.length > 0 && consumers.length > 0) {
      const entry = items.shift()!
      const handler = consumers[consumerIndex % consumers.length]
      consumerIndex++

      try {
        await Promise.resolve(handler(entry.message))
        emitter.emit('consume', entry.message)
      } catch (err) {
        entry.attempts++
        if (entry.attempts <= maxRetries) {
          emitter.emit('retry', { message: entry.message, attempt: entry.attempts })
          // Re-queue at front after delay (supports exponential backoff)
          const delay = computeDelay(entry.attempts)
          if (delay > 0) {
            await sleep(delay)
          }
          items.unshift(entry)
        } else {
          dead.push(entry.message)
          emitter.emit('dead-letter', entry.message)
        }
      }
    }

    processing = false
    notifyDrainIfEmpty()
  }

  function scheduleProcess(): void {
    // Use setImmediate-like scheduling to allow synchronous code to finish
    Promise.resolve().then(() => processNext())
  }

  const q: Queue<T> = {
    push(message: T): void {
      if (maxSize !== undefined && items.length >= maxSize) {
        throw new Error(`Queue is full (maxSize=${maxSize})`)
      }
      items.push({ message, attempts: 0 })
      emitter.emit('push', message)
      scheduleProcess()
    },

    pushBatch(messages: T[]): void {
      for (const msg of messages) {
        if (maxSize !== undefined && items.length >= maxSize) {
          throw new Error(`Queue is full (maxSize=${maxSize})`)
        }
        items.push({ message: msg, attempts: 0 })
        emitter.emit('push', msg)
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

    pause(): void {
      paused = true
    },

    resume(): void {
      paused = false
      scheduleProcess()
    },

    size(): number {
      return items.length
    },

    deadLetter(): T[] {
      return [...dead]
    },

    peek(): T | undefined {
      return items[0]?.message
    },

    clear(): void {
      items.length = 0
    },

    async drain(): Promise<void> {
      if (items.length === 0) return
      return new Promise<void>(resolve => {
        drainResolvers.push(resolve)
      })
    },

    on<E extends QueueEvent>(event: E, handler: (data: QueueEventMap<T>[E]) => void): Unsubscribe {
      return emitter.on(event as string, handler as (data: unknown) => void)
    },
  }

  return q
}

export default queue
