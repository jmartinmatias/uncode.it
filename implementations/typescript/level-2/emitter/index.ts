/**
 * emitter — Level 2 Primitive
 * Type-safe event emitter with on/off/emit, typed event maps, once support.
 */

// ─── Types ───────────────────────────────────────────────────────────────────

/** Map of event names to their payload types. */
export type EventMap = Record<string, unknown>

/** Listener function for a given event payload. */
export type Listener<T> = (data: T) => void

/** Unsubscribe function returned by on/once. */
export type Unsubscribe = () => void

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
export function emitter<E extends EventMap = Record<string, unknown>>(): Emitter<E> {
  const listeners = new Map<string, Set<Listener<unknown>>>()

  const getSet = (event: string): Set<Listener<unknown>> => {
    let set = listeners.get(event)
    if (!set) {
      set = new Set()
      listeners.set(event, set)
    }
    return set
  }

  return {
    on<K extends keyof E & string>(event: K, handler: Listener<E[K]>): Unsubscribe {
      const set = getSet(event)
      const h = handler as Listener<unknown>
      set.add(h)
      return () => { set.delete(h) }
    },

    once<K extends keyof E & string>(event: K, handler: Listener<E[K]>): Unsubscribe {
      const set = getSet(event)
      const wrapper: Listener<unknown> = (data) => {
        set.delete(wrapper)
        ;(handler as Listener<unknown>)(data)
      }
      set.add(wrapper)
      return () => { set.delete(wrapper) }
    },

    off<K extends keyof E & string>(event: K, handler: Listener<E[K]>): void {
      listeners.get(event)?.delete(handler as Listener<unknown>)
    },

    emit<K extends keyof E & string>(event: K, data: E[K]): void {
      const set = listeners.get(event)
      if (!set || set.size === 0) return
      for (const handler of Array.from(set)) {
        handler(data)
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
      return listeners.get(event)?.size ?? 0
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
