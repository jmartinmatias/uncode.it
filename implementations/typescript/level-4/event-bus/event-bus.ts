/**
 * event-bus -- Level 4 Organ
 *
 * Application-wide event system with topic routing, persistence, replay,
 * retries, dead-letter, request-reply, and wildcard matching.
 *
 * Composes from:
 *   - Level-3 queue   (event buffering and guaranteed delivery)
 *   - Level-3 store   (event log persistence)
 *   - Level-3 worker  (async handler execution)
 *   - Level-3 router  (event routing to handlers)
 *   - Level-2 emitter (internal event system)
 *   - Level-2 result  (Result type)
 */

import { queue, type Queue } from '../../level-3/queue/queue'
import { store, type Store } from '../../level-3/store/store'
import { worker, type Worker } from '../../level-3/worker/worker'
import { emitter, type Emitter } from '../../level-2/emitter/index'

// ── Types ────────────────────────────────────────────────────────────────────

export interface BusEvent<T = unknown> {
  readonly id: string
  readonly topic: string
  readonly payload: T
  readonly timestamp: number
}

export interface EventBusOptions {
  persistent?: boolean
  maxRetries?: number
  deadLetter?: boolean
}

export interface EventBusEventMap {
  [key: string]: unknown
  publish: BusEvent
  deliver: { event: BusEvent; handler: string }
  'dead-letter': { event: BusEvent; error: unknown }
  error: { event: BusEvent; error: unknown }
}

type BusEventName = keyof EventBusEventMap
type Unsubscribe = () => void

type SubscriptionHandler<T = unknown> = (payload: T, event: BusEvent<T>) => void | Promise<void>

interface Subscription {
  id: string
  topicPattern: string
  handler: SubscriptionHandler
  once: boolean
  matcher: (topic: string) => boolean
}

export interface EventBus {
  publish<T = unknown>(topic: string, payload: T): void
  subscribe<T = unknown>(topic: string, handler: SubscriptionHandler<T>): Unsubscribe
  subscribeOnce<T = unknown>(topic: string, handler: SubscriptionHandler<T>): Unsubscribe
  request<Req = unknown, Res = unknown>(topic: string, payload: Req, timeoutMs?: number): Promise<Res>
  replay(topic: string, from?: number, to?: number): void
  history(topic?: string, limit?: number): BusEvent[]
  topics(): string[]
  on<E extends BusEventName>(event: E, fn: (data: EventBusEventMap[E]) => void): Unsubscribe
}

// ── Helpers ──────────────────────────────────────────────────────────────────

// ID counter moved to instance level (see eventBus function)

/**
 * Convert a wildcard pattern like "user.*" into a matcher function.
 * Supports:
 *   - "user.*"     matches "user.created", "user.deleted" (one segment)
 *   - "user.**"    matches "user.created", "user.a.b" (any depth)
 *   - "user.*.log" matches "user.x.log" but not "user.x.y.log"
 *   - exact match  "user.created" matches only "user.created"
 */
function buildTopicMatcher(pattern: string): (topic: string) => boolean {
  if (!pattern.includes('*')) {
    // Exact match
    return (topic: string) => topic === pattern
  }

  // Convert wildcard pattern to regex
  const parts = pattern.split('.')
  const regexParts = parts.map(part => {
    if (part === '**') return '(.+)'
    if (part === '*') return '([^.]+)'
    return part.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  })
  const rx = new RegExp(`^${regexParts.join('\\.')}$`)
  return (topic: string) => rx.test(topic)
}

// ── Event store state ────────────────────────────────────────────────────────

interface EventLogState {
  events: BusEvent[]
}

// ── Implementation ───────────────────────────────────────────────────────────

/** Create a pub/sub event bus with topics, persistence, replay, and request-reply. */
export function eventBus(options: EventBusOptions = {}): EventBus {
  const {
    persistent = false,
    maxRetries = 0,
    deadLetter: deadLetterEnabled = false,
  } = options

  // Instance-level ID counter (not module-level)
  let _idCounter = 0
  function generateId(): string {
    return `evt_${Date.now()}_${++_idCounter}_${Math.random().toString(36).slice(2, 8)}`
  }

  // Internal emitter for bus-level events (publish, deliver, dead-letter, error)
  const busEmitter: Emitter<EventBusEventMap> = emitter<EventBusEventMap>()

  // Persistent event log (store from L3)
  const eventLog: Store<EventLogState> = store<EventLogState>({ events: [] })

  // All subscriptions
  const subscriptions: Subscription[] = []

  // Dead-letter queue (L3 queue)
  const dlq: Queue<{ event: BusEvent; error: unknown }> = queue<{ event: BusEvent; error: unknown }>()

  // Worker pool for async handler execution (L3 worker)
  // Each delivery task = { subscription, event }
  interface DeliveryTask {
    subscription: Subscription
    event: BusEvent
  }

  // Track in-flight tasks so event callbacks can access the original task
  let currentTask: DeliveryTask | undefined

  const deliveryWorker: Worker<DeliveryTask, void> = worker<DeliveryTask, void>(
    async (task: DeliveryTask) => {
      currentTask = task
      await Promise.resolve(task.subscription.handler(task.event.payload, task.event))
    },
    { concurrency: 10, retries: maxRetries }
  )
  deliveryWorker.start()

  // Track delivery results for error/dead-letter handling
  deliveryWorker.on('task:complete', () => {
    const task = currentTask
    if (task) {
      busEmitter.emit('deliver', { event: task.event, handler: task.subscription.id })
    }
  })

  deliveryWorker.on('task:error', (...args: unknown[]) => {
    const error = args[0]
    const task = currentTask
    if (task) {
      busEmitter.emit('error', { event: task.event, error })
      if (deadLetterEnabled) {
        dlq.push({ event: task.event, error })
        busEmitter.emit('dead-letter', { event: task.event, error })
      }
    }
  })

  // Set of known topics for topics()
  const knownTopics = new Set<string>()

  // Request-reply pending requests
  interface PendingRequest {
    resolve: (value: unknown) => void
    reject: (error: Error) => void
    timer: ReturnType<typeof setTimeout>
    unsubscribe: Unsubscribe
  }
  const pendingRequests = new Map<string, PendingRequest>()

  function addSubscription(
    topicPattern: string,
    handler: SubscriptionHandler,
    once: boolean,
  ): Unsubscribe {
    const sub: Subscription = {
      id: generateId(),
      topicPattern,
      handler,
      once,
      matcher: buildTopicMatcher(topicPattern),
    }
    subscriptions.push(sub)

    return () => {
      const idx = subscriptions.indexOf(sub)
      if (idx !== -1) subscriptions.splice(idx, 1)
    }
  }

  function dispatchEvent(evt: BusEvent): void {
    // Find matching subscriptions
    const toRemove: Subscription[] = []

    for (const sub of [...subscriptions]) {
      if (sub.matcher(evt.topic)) {
        // Submit to worker for async execution
        deliveryWorker.submit({ subscription: sub, event: evt })

        if (sub.once) {
          toRemove.push(sub)
        }
      }
    }

    // Remove once-subscribers
    for (const sub of toRemove) {
      const idx = subscriptions.indexOf(sub)
      if (idx !== -1) subscriptions.splice(idx, 1)
    }
  }

  const bus: EventBus = {
    publish<T = unknown>(topic: string, payload: T): void {
      const evt: BusEvent<T> = {
        id: generateId(),
        topic,
        payload,
        timestamp: Date.now(),
      }

      knownTopics.add(topic)

      // Persist if enabled
      if (persistent) {
        eventLog.update(s => ({
          events: [...s.events, evt as BusEvent],
        }))
      }

      busEmitter.emit('publish', evt as BusEvent)

      // Dispatch to subscribers asynchronously
      dispatchEvent(evt as BusEvent)
    },

    subscribe<T = unknown>(topic: string, handler: SubscriptionHandler<T>): Unsubscribe {
      return addSubscription(topic, handler as SubscriptionHandler, false)
    },

    subscribeOnce<T = unknown>(topic: string, handler: SubscriptionHandler<T>): Unsubscribe {
      return addSubscription(topic, handler as SubscriptionHandler, true)
    },

    request<Req = unknown, Res = unknown>(
      topic: string,
      payload: Req,
      timeoutMs: number = 5000,
    ): Promise<Res> {
      return new Promise<Res>((resolve, reject) => {
        const replyTopic = `__reply__.${generateId()}`

        // Subscribe for the reply
        const unsub = bus.subscribe<Res>(replyTopic, (replyPayload: Res) => {
          const pending = pendingRequests.get(replyTopic)
          if (pending) {
            clearTimeout(pending.timer)
            pendingRequests.delete(replyTopic)
            pending.unsubscribe()
            resolve(replyPayload)
          }
        })

        // Timeout
        const timer = setTimeout(() => {
          const pending = pendingRequests.get(replyTopic)
          if (pending) {
            pendingRequests.delete(replyTopic)
            pending.unsubscribe()
            reject(new Error(`Request timeout on topic '${topic}' after ${timeoutMs}ms`))
          }
        }, timeoutMs)

        pendingRequests.set(replyTopic, { resolve: resolve as (v: unknown) => void, reject, timer, unsubscribe: unsub })

        // Publish the request with replyTopic in the payload envelope
        bus.publish(topic, { payload, replyTopic } as unknown)
      })
    },

    replay(topic: string, from?: number, to?: number): void {
      if (!persistent) return

      const state = eventLog.get()
      let events = state.events.filter(e => e.topic === topic)

      if (from !== undefined) {
        events = events.filter(e => e.timestamp >= from)
      }
      if (to !== undefined) {
        events = events.filter(e => e.timestamp <= to)
      }

      // Re-dispatch each historical event to current subscribers
      for (const evt of events) {
        dispatchEvent(evt)
      }
    },

    history(topic?: string, limit?: number): BusEvent[] {
      if (!persistent) return []

      const state = eventLog.get()
      let events = topic
        ? state.events.filter(e => e.topic === topic)
        : state.events

      if (limit !== undefined) {
        events = events.slice(-limit)
      }

      return events
    },

    topics(): string[] {
      return [...knownTopics]
    },

    on<E extends BusEventName>(event: E, fn: (data: EventBusEventMap[E]) => void): Unsubscribe {
      return busEmitter.on(event as string & E, fn as (data: EventBusEventMap[typeof event]) => void)
    },
  }

  return bus
}

export default eventBus
