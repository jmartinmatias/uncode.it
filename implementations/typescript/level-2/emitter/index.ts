/**
 * emitter — Level 2 Primitive
 * Type-safe event emitter with on/off/emit, typed event maps, once support.
 */

// ─── Types ───────────────────────────────────────────────────────────────────

/** Map of event names to their payload types. */
export type EventMap = Record<string, unknown>

/** Listener function for a given event payload. It may be async: emit does not wait for it. */
export type Listener<T> = (data: T) => void

/** Unsubscribe function returned by on/once. */
export type Unsubscribe = () => void

/** Options for an emitter. */
export interface EmitterOptions {
  /** Told when a listener throws, or an async one rejects: the error and the event. Without it the
   *  error is dropped. */
  readonly onError?: (error: unknown, event: string) => void
}

/** Type-safe event emitter interface. */
export interface Emitter<E extends EventMap> {
  /** Subscribe to an event. Returns an unsubscribe function. */
  on<K extends keyof E & string>(event: K, handler: Listener<E[K]>): Unsubscribe
  /** Subscribe to an event, auto-unsubscribe after first call. */
  once<K extends keyof E & string>(event: K, handler: Listener<E[K]>): Unsubscribe
  /** Remove a specific handler from an event. */
  off<K extends keyof E & string>(event: K, handler: Listener<E[K]>): void
  /** Emit an event with data to all listeners. */
  emit<K extends keyof E & string>(event: K, data: E[K]): void
  /** Remove all listeners for an event, or all events if none specified. */
  clear<K extends keyof E & string>(event?: K): void
  /** Get the count of listeners for a given event. */
  listenerCount<K extends keyof E & string>(event: K): number
}

// ─── Implementation ──────────────────────────────────────────────────────────

/**
 * Create a type-safe event emitter.
 *
 * @example
 * type Events = { login: { user: string }; logout: void }
 * const e = emitter<Events>()
 * const unsub = e.on('login', ({ user }) => console.log(user))
 * e.emit('login', { user: 'alice' })
 * unsub()
 */
export function emitter<E extends EventMap = Record<string, unknown>>(options: EmitterOptions = {}): Emitter<E> {
  // One entry per subscription, in the order they subscribed. The same function subscribed twice
  // is two subscriptions: it is called twice, and each has its own unsubscribe.
  interface Entry { readonly handler: Listener<unknown>; readonly once: boolean; fired: boolean }
  const listeners = new Map<string, Entry[]>()

  const remove = (event: string, entry: Entry): void => {
    const list = listeners.get(event)
    if (!list) return
    const i = list.indexOf(entry)
    if (i >= 0) list.splice(i, 1)
    if (list.length === 0) listeners.delete(event)
  }

  const add = (event: string, handler: Listener<unknown>, once: boolean): Unsubscribe => {
    const entry: Entry = { handler, once, fired: false }
    const list = listeners.get(event)
    if (list) list.push(entry)
    else listeners.set(event, [entry])
    return () => remove(event, entry)
  }

  return {
    on<K extends keyof E & string>(event: K, handler: Listener<E[K]>): Unsubscribe {
      return add(event, handler as Listener<unknown>, false)
    },

    once<K extends keyof E & string>(event: K, handler: Listener<E[K]>): Unsubscribe {
      return add(event, handler as Listener<unknown>, true)
    },

    off<K extends keyof E & string>(event: K, handler: Listener<E[K]>): void {
      const list = listeners.get(event)
      if (!list) return
      const kept = list.filter((entry) => entry.handler !== handler)
      if (kept.length === 0) listeners.delete(event)
      else listeners.set(event, kept)
    },

    emit<K extends keyof E & string>(event: K, data: E[K]): void {
      const list = listeners.get(event)
      if (!list || list.length === 0) return
      // Those subscribed when the emit started are the ones told, in order.
      for (const entry of list.slice()) {
        if (entry.once) {
          if (entry.fired) continue // already told, by an emit made from inside a listener
          entry.fired = true
          remove(event, entry)
        }
        // One listener that fails must not stop the others from being told.
        const failed = (error: unknown): void => {
          try { Promise.resolve(options.onError?.(error, event)).catch(() => {}) } catch { /* the reporter's own failure has nowhere to go */ }
        }
        try {
          // Until 25 Dec 2026 an async listener that rejected ended the whole program: nobody held
          // its promise.
          const out: unknown = entry.handler(data)
          if (out instanceof Promise || typeof (out as { then?: unknown } | null | undefined)?.then === 'function') {
            Promise.resolve(out).catch(failed)
          }
        } catch (error) {
          failed(error)
        }
      }
    },

    clear<K extends keyof E & string>(event?: K): void {
      if (event !== undefined) {
        listeners.delete(event)
      } else {
        listeners.clear()
      }
    },

    listenerCount<K extends keyof E & string>(event: K): number {
      return listeners.get(event)?.length ?? 0
    },
  }
}

// ─── Functional helpers (match spec) ─────────────────────────────────────────

/** Subscribe to an event on an emitter. Returns an unsubscribe function. */
export function on<E extends EventMap, K extends keyof E & string>(
  em: Emitter<E>, event: K, handler: Listener<E[K]>,
): Unsubscribe {
  return em.on(event, handler)
}

/** Subscribe once to an event on an emitter. Returns an unsubscribe function. */
export function once<E extends EventMap, K extends keyof E & string>(
  em: Emitter<E>, event: K, handler: Listener<E[K]>,
): Unsubscribe {
  return em.once(event, handler)
}

/** Remove a specific handler from an emitter event. */
export function off<E extends EventMap, K extends keyof E & string>(
  em: Emitter<E>, event: K, handler: Listener<E[K]>,
): void {
  em.off(event, handler)
}

/** Emit an event with data to all listeners on an emitter. */
export function emit<E extends EventMap, K extends keyof E & string>(
  em: Emitter<E>, event: K, data: E[K],
): void {
  em.emit(event, data)
}

export default { emitter, on, once, off, emit }
