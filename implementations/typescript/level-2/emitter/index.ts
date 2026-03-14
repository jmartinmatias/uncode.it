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

export function emitter<E extends EventMap = Record<string, unknown>>(): Emitter<E> {
  const listeners = new Map<string, Set<Listener<unknown>>>()

  function getSet(event: string): Set<Listener<unknown>> {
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
      set.add(handler as Listener<unknown>)
      return () => set.delete(handler as Listener<unknown>)
    },

    once<K extends keyof E & string>(event: K, handler: Listener<E[K]>): Unsubscribe {
      const set = getSet(event)
      const wrapper: Listener<E[K]> = (data) => {
        set.delete(wrapper as Listener<unknown>)
        handler(data)
      }
      set.add(wrapper as Listener<unknown>)
      return () => set.delete(wrapper as Listener<unknown>)
    },

    off<K extends keyof E & string>(event: K, handler: Listener<E[K]>): void {
      const set = listeners.get(event)
      if (set) set.delete(handler as Listener<unknown>)
    },

    emit<K extends keyof E & string>(event: K, data: E[K]): void {
      const set = listeners.get(event)
      if (!set) return
      // Snapshot via Array.from — allows once-wrappers to self-remove during iteration.
      // Array.from is preferred over spread for Set as it avoids intermediate iterator protocol overhead.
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

export function on<E extends EventMap, K extends keyof E & string>(
  em: Emitter<E>, event: K, handler: Listener<E[K]>,
): Unsubscribe {
  return em.on(event, handler)
}

export function once<E extends EventMap, K extends keyof E & string>(
  em: Emitter<E>, event: K, handler: Listener<E[K]>,
): Unsubscribe {
  return em.once(event, handler)
}

export function off<E extends EventMap, K extends keyof E & string>(
  em: Emitter<E>, event: K, handler: Listener<E[K]>,
): void {
  em.off(event, handler)
}

export function emit<E extends EventMap, K extends keyof E & string>(
  em: Emitter<E>, event: K, data: E[K],
): void {
  em.emit(event, data)
}

export default { emitter, on, once, off, emit }
