/**
 * queue — Level 3 Primitive
 * Async message queue with consumers and dead-letter handling.
 *
 * Features: FIFO, retry with delay, dead-letter, multiple consumers
 * (round-robin), pause/resume, drain, maxSize.
 */

// ─── Event system ─────────────────────────────────────────────────────────────

type QueueEvent = 'push' | 'consume' | 'retry' | 'dead-letter' | 'drain'
type EventHandler = (data: unknown) => void
type Unsubscribe = () => void

class EventEmitter {
  private listeners = new Map<string, Set<EventHandler>>()

  on(event: string, handler: EventHandler): Unsubscribe {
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
      try { handler(data) } catch (_) { /* ignore */ }
    })
  }
}

// ─── Types ────────────────────────────────────────────────────────────────────

export interface QueueOptions {
  maxSize?: number
  maxRetries?: number
  retryDelayMs?: number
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
  on(event: QueueEvent, handler: EventHandler): Unsubscribe
}

// ─── Implementation ───────────────────────────────────────────────────────────

interface QueueEntry<T> {
  message: T
  attempts: number
}

function sleep(ms: number): Promise<void> {
  return new Promise(resolve => setTimeout(resolve, ms))
}

export function queue<T>(options: QueueOptions = {}): Queue<T> {
  const {
    maxSize,
    maxRetries = 3,
    retryDelayMs = 1000,
  } = options

  const items: QueueEntry<T>[] = []
  const dead: T[] = []
  const consumers: MessageHandler<T>[] = []
  const emitter = new EventEmitter()

  let paused = false
  let processing = false
  let consumerIndex = 0

  // Drain waiters
  let drainResolvers: Array<() => void> = []

  function notifyDrainIfEmpty(): void {
    if (items.length === 0) {
      emitter.emit('drain')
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
          // Re-queue at front after delay
          if (retryDelayMs > 0) {
            await sleep(retryDelayMs)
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

    on(event: QueueEvent, handler: EventHandler): Unsubscribe {
      return emitter.on(event, handler)
    },
  }

  return q
}

export default queue
