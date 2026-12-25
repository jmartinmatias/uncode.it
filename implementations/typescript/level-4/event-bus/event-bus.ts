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
import { emitter, type Emitter } from '../../level-2/emitter/index'

/** The longest wait one JavaScript timer can hold (about 24.8 days). A longer one counts as this one:
 *  given to the timer as it is, it would fire after 1 ms. */
const MAX_TIMER_MS = 2147483647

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
  /** The events that failed every try, in order, with `deadLetter: true` (added 25 Dec 2026: they were
   *  kept but could not be read). */
  deadLetters(): { event: BusEvent; error: unknown }[]
  /** Wait until every delivery started so far has ended (added 29 Nov 2026). */
  flush(): Promise<void>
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
  // Part by part between dots: `*` is exactly one part, `**` one part or more, a part a star
  // stands for is never empty, any other text is literal; as Python and Go now do (until
  // 29 Nov 2026 `**` here was a regex `.+`, which also took empty parts).
  // Worked out from the ends backwards, one row of answers per pattern part, so the work is the
  // two lengths multiplied. (6 Dec 2026: this tried every way of sharing the parts out among the
  // `**`s, one after another, so a pattern of many `**` against a long topic that did not match
  // took seconds. The answers are the same.)
  const ps = pattern.split('.')
  return (topic: string) => {
    const ts = topic.split('.'); const m = ts.length
    // row[j]: do the pattern parts from here on match the topic parts from j on?
    let row: boolean[] = new Array(m + 1).fill(false); row[m] = true
    for (let i = ps.length - 1; i >= 0; i--) {
      const p = ps[i]; const above = row
      row = new Array(m + 1).fill(false)
      for (let j = m - 1; j >= 0; j--) {
        const x = ts[j]
        if (p === '**') row[j] = x !== '' && (above[j + 1] || row[j + 1])
        else if (p === '*') row[j] = x !== '' && above[j + 1]
        else row[j] = p === x && above[j + 1]
      }
    }
    return row[0]
  }
}

// ── Event store state ────────────────────────────────────────────────────────

interface EventLogState {
  events: BusEvent[]
}

// ── Implementation ───────────────────────────────────────────────────────────

const REPLY = '__reply__.'  // a request's own topic for its answer starts with this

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
  // One state, no undo history (29 Nov 2026): the store kept every past state by default, and each change copied the whole value, so memory grew with the square of the changes (4,000 events took 98 MB).
  const eventLog: Store<EventLogState> = store<EventLogState>({ events: [] }, { maxHistory: 1 })

  // All subscriptions
  const subscriptions: Subscription[] = []

  // Dead-letter queue (L3 queue)
  const dlq: Queue<{ event: BusEvent; error: unknown }> = queue<{ event: BusEvent; error: unknown }>()
  const dead: { event: BusEvent; error: unknown }[] = []  // the same, to read: a queue shows only its first

  // Delivery: each subscription gets its events one after another, in the order published, each
  // tried up to maxRetries + 1 times, then the dead letter. Until 29 Nov 2026 every delivery went
  // to one shared worker (10 at a time), so a retried event could arrive after a later one, and the
  // 'deliver' and 'dead-letter' notices named whichever task had started last, not the one that
  // ended (an event that always failed was reported delivered).
  const tails = new Map<Subscription, Promise<void>>()
  const inFlight = new Set<Promise<void>>()

  async function deliverNow(sub: Subscription, evt: BusEvent): Promise<void> {
    let lastError: unknown
    for (let attempt = 0; attempt === 0 || attempt <= maxRetries; attempt++) {
      try {
        await Promise.resolve(sub.handler(evt.payload, evt))
        busEmitter.emit('deliver', { event: evt, handler: sub.id })
        return
      } catch (e) {
        lastError = e
      }
    }
    busEmitter.emit('error', { event: evt, error: lastError })
    if (deadLetterEnabled) {
      dlq.push({ event: evt, error: lastError })
      dead.push({ event: evt, error: lastError })
      busEmitter.emit('dead-letter', { event: evt, error: lastError })
    }
  }

  function deliver(sub: Subscription, evt: BusEvent): void {
    const before = tails.get(sub) ?? Promise.resolve()
    const next = before.then(() => deliverNow(sub, evt))
    tails.set(sub, next)
    inFlight.add(next)
    void next.finally(() => { inFlight.delete(next); if (tails.get(sub) === next) tails.delete(sub) })
  }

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
        deliver(sub, evt)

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
      // Frozen: every subscription and the history hold this one object (25 Dec 2026).
      const evt: BusEvent<T> = Object.freeze({
        id: generateId(),
        topic,
        payload,
        timestamp: Date.now(),
      })

      // A request's reply topic is used once: kept, it was one more for ever with every request.
      if (!topic.startsWith(REPLY)) knownTopics.add(topic)

      // Persist if enabled
      if (persistent) {
        // Appended in place (29 Nov 2026): a copy of the whole log on every publish made publishing
        // slower the longer the log (20,000 events took 1.3 s, ten times 10,000's). Readers below
        // take copies, and the store keeps one state (see above).
        eventLog.update(s => { s.events.push(evt as BusEvent); return s })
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
        const replyTopic = `${REPLY}${generateId()}`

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

        // Timeout. A limit longer than one timer can hold (Infinity too) counts as the longest
        // one, about 24.8 days. Before, it ran out after 1 ms.
        const timer = setTimeout(() => {
          const pending = pendingRequests.get(replyTopic)
          if (pending) {
            pendingRequests.delete(replyTopic)
            pending.unsubscribe()
            reject(new Error(`Request timeout on topic '${topic}' after ${timeoutMs}ms`))
          }
        }, Math.min(timeoutMs, MAX_TIMER_MS))

        pendingRequests.set(replyTopic, { resolve: resolve as (v: unknown) => void, reject, timer, unsubscribe: unsub })

        // Publish the request with replyTopic in the payload envelope
        bus.publish(topic, { payload, replyTopic } as unknown)
      })
    },

    replay(topic: string, from?: number, to?: number): void {
      if (!persistent) return

      const state = eventLog.get()
      // A pattern, as for subscribing, in Python and Go too (until 29 Nov 2026 only the exact topic).
      const matches = buildTopicMatcher(topic)
      let events = state.events.filter(e => matches(e.topic))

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
      const matches = topic ? buildTopicMatcher(topic) : () => true
      let events = state.events.filter(e => matches(e.topic))

      if (limit !== undefined) {
        events = events.slice(-limit)
      }

      return events
    },

    deadLetters() {
      return [...dead]
    },

    topics(): string[] {
      return [...knownTopics]
    },

    async flush(): Promise<void> {
      while (inFlight.size > 0) await Promise.allSettled([...inFlight])
    },

    on<E extends BusEventName>(event: E, fn: (data: EventBusEventMap[E]) => void): Unsubscribe {
      return busEmitter.on(event as string & E, fn as (data: EventBusEventMap[typeof event]) => void)
    },
  }

  return bus
}

export default eventBus
