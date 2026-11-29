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

// One timer cannot hold more than about 24.8 days; a longer wait (or an endless one) is waited
// in pieces, so that it is not cut short to a millisecond.
const LONGEST_TIMER_MS = 2 ** 31 - 1
// The wait can be ended early (by clear()), so that a dropped message does not keep a timer alive.
interface Wait { promise: Promise<void>; end: () => void }
const startWait = (ms: number): Wait => {
  let ended = false
  let timer: ReturnType<typeof setTimeout> | undefined
  let wake: () => void = () => {}
  const end = (): void => {
    ended = true
    if (timer !== undefined) clearTimeout(timer)
    wake()
  }
  const promise = (async (): Promise<void> => {
    let left = ms
    while (!ended && left > 0) {
      const piece = Math.min(left, LONGEST_TIMER_MS)
      await new Promise<void>((resolve) => { wake = resolve; timer = setTimeout(resolve, piece) })
      left -= piece
    }
  })()
  return { promise, end }
}

/**
 * Create an async message queue with consumers, retry, and dead-letter support.
 *
 * @example
 * const q = queue<string>({ maxRetries: 2, retryDelayMs: 500 })
 * q.consume(msg => console.log(msg))
 * q.push('hello')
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

  const items = new Fifo<QueueEntry<T>>()
  const dead: T[] = []
  const consumers: MessageHandler<T>[] = []
  const emitterInstance = createL2Emitter<Record<string, unknown>>()

  let paused = false
  let processing = false
  let consumerIndex = 0
  // A message that has been taken from the line and is not finished yet: being handled, or
  // waiting to be tried again. The queue is not empty while there is one.
  let busy = false
  // Goes up on every clear(): a message taken before a clear is dropped when it comes back.
  let epoch = 0
  // The retry wait in progress, if any; clear() ends it.
  let waiting: Wait | undefined
  let drainResolvers: Array<() => void> = []

  const notifyDrainIfEmpty = (): void => {
    if (items.length === 0 && !busy) {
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
      const taken = epoch
      busy = true
      let failed = false
      try {
        await Promise.resolve(handler(entry.message))
      } catch {
        failed = true
      }
      if (taken !== epoch) {
        // The queue was cleared while this message was out: it is not retried and not a dead letter.
      } else if (!failed) {
        emitterInstance.emit('consume', entry.message)
      } else {
        entry.attempts++
        if (entry.attempts <= maxRetries) {
          emitterInstance.emit('retry', { message: entry.message, attempt: entry.attempts })
          const delay = computeDelay(entry.attempts)
          if (delay > 0) {
            waiting = startWait(delay)
            await waiting.promise
            waiting = undefined
          }
          if (taken === epoch) items.unshift(entry)
        } else {
          dead.push(entry.message)
          emitterInstance.emit('dead-letter', entry.message)
        }
      }
      busy = false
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
      // All or nothing: a batch that does not fit is refused whole, not cut off in the middle.
      if (maxSize !== undefined && items.length + messages.length > maxSize) {
        throw new Error(`Queue is full (maxSize=${maxSize})`)
      }
      for (const msg of messages) {
        items.push({ message: msg, attempts: 0 })
        emitterInstance.emit('push', msg)
      }
      scheduleProcess()
    },

    consume(handler: MessageHandler<T>): Unsubscribe {
      // Each subscription is its own entry, as in the emitter (level 2), so its unsubscribe removes it and no other, and a second call does nothing. Until 29 Nov 2026 it removed the first entry holding the same function: with one function subscribed twice, unsubscribing one twice removed both.
      const entry: MessageHandler<T> = (x) => handler(x)
      consumers.push(entry)
      scheduleProcess()
      return () => {
        const idx = consumers.indexOf(entry)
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

    peek: () => items.first()?.message,

    clear(): void {
      items.clear()
      epoch++
      waiting?.end()
      // Whoever waits for the queue to be empty is told now, unless a message is still out;
      // then they are told when it comes back and is dropped.
      notifyDrainIfEmpty()
    },

    async drain(): Promise<void> {
      // Empty means nothing waiting and nothing out: a message being handled, or waiting to be
      // tried again, is not consumed yet.
      if (items.length === 0 && !busy) return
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
