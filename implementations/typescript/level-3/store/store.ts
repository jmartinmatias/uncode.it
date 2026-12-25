/**
 * store — Level 3 Primitive
 * Immutable state container with subscriptions, computed values, and undo/redo.
 *
 * Composes from:
 *   - Level-2 lens (focused state access)
 */

import { type Lens, lens } from '../../level-2/lens/index'

export type { Lens }
export { lens }

// ─── Derived stream ────────────────────────────────────────────────────────────

/** A derived value stream that deduplicates by shallow equality. */
export interface DerivedStream<A> {
  /** Get the current derived value. */
  get(): A
  /** Subscribe to derived value changes. Returns unsubscribe. */
  subscribe(fn: (value: A) => void): () => void
}

// ─── Store interface ───────────────────────────────────────────────────────────

/** Immutable state container. */
export interface Store<S> {
  /** Get current state, or a focused value through a lens. */
  get(): S
  get<A>(l: Lens<S, A>): A

  /** Replace state entirely. */
  set(newState: S): void

  /** Update state with a function, or focused update through a lens. */
  update(fn: (s: S) => S): void
  update<A>(l: Lens<S, A>, fn: (a: A) => A): void

  /** Subscribe to state changes. Returns unsubscribe fn. */
  subscribe(fn: (state: S) => void): () => void

  /** Derived stream -- emits only when selector value changes (shallow equality). */
  select<A>(selectorFn: (s: S) => A): DerivedStream<A>

  /** Cached derived value -- recalculates when state changes. */
  computed<A>(name: string, fn: (s: S) => A): () => A

  /** Batch multiple updates into a single subscriber notification. */
  transaction(fn: (s: S) => S): void

  /** Full history of states. */
  history(): S[]

  /** Undo to the previous state. */
  undo(): void

  /** Redo to the next state (after undo). */
  redo(): void
}

// ─── Helpers ──────────────────────────────────────────────────────────────────

function shallowEqual(a: unknown, b: unknown): boolean {
  if (a === b) return true
  if (a === null || b === null || typeof a !== 'object' || typeof b !== 'object') return false
  const ka = Object.keys(a as object)
  const kb = Object.keys(b as object)
  if (ka.length !== kb.length) return false
  const ao = a as Record<string, unknown>
  const bo = b as Record<string, unknown>
  for (const k of ka) {
    if (ao[k] !== bo[k]) return false
  }
  return true
}

// ─── Options ──────────────────────────────────────────────────────────────────

/** Configuration for store creation. */
export interface StoreOptions {
  /** Maximum number of history entries. Oldest entries discarded when exceeded. */
  readonly maxHistory?: number
}

// ─── Implementation ────────────────────────────────────────────────────────────

/**
 * Create an immutable state container with subscriptions, computed values, and undo/redo.
 *
 * @example
 * const s = store({ count: 0 })
 * s.subscribe(state => console.log(state.count))
 * s.update(s => ({ ...s, count: s.count + 1 }))
 */
export function store<S>(initialState: S, options: StoreOptions = {}): Store<S> {
  const { maxHistory } = options

  let state: S = initialState
  const past: S[] = [initialState]
  let historyIndex = 0
  const subscribers: Array<(state: S) => void> = []
  const computedCache = new Map<string, { value: unknown; lastState: S }>()
  let inTransaction = false

  // A subscriber that throws does not stop the others or the change that told them, as in Go; and
  // the list is copied, so a subscriber that unsubscribes does not make the next one skipped. Until
  // 29 Nov 2026 the error came out of set, update, undo or redo, after the change was made.
  const notify = (): void => {
    for (const fn of [...subscribers]) {
      try { Promise.resolve(fn(state)).catch(() => {}) } catch { /* dropped, as in Go, the error of an async one too */ }
    }
  }

  const pushHistory = (newState: S): void => {
    past.splice(historyIndex + 1)
    past.push(newState)
    historyIndex = past.length - 1
    if (maxHistory !== undefined && past.length > maxHistory) {
      const excess = past.length - maxHistory
      past.splice(0, excess)
      historyIndex = past.length - 1
    }
    state = newState
    computedCache.clear()
  }

  const storeInstance: Store<S> = {
    get: ((l?: Lens<S, unknown>): unknown => (l === undefined ? state : l.get(state))) as Store<S>['get'],

    set(newState: S): void {
      pushHistory(newState)
      if (!inTransaction) notify()
    },

    update(lOrFn: unknown, fn?: unknown): void {
      if (typeof lOrFn === 'function') {
        pushHistory((lOrFn as (s: S) => S)(state))
      } else {
        const l = lOrFn as Lens<S, unknown>
        const updater = fn as (a: unknown) => unknown
        pushHistory(l.set(state, updater(l.get(state))))
      }
      if (!inTransaction) notify()
    },

    subscribe(fn: (state: S) => void): () => void {
      // Each subscription is its own entry, as in the emitter (level 2), so its unsubscribe removes it and no other, and a second call does nothing. Until 29 Nov 2026 it removed the first entry holding the same function: with one function subscribed twice, unsubscribing one twice removed both.
      const entry: (state: S) => void = (x) => fn(x)
      subscribers.push(entry)
      return () => {
        const idx = subscribers.indexOf(entry)
        if (idx !== -1) subscribers.splice(idx, 1)
      }
    },

    select<A>(selectorFn: (s: S) => A): DerivedStream<A> {
      let lastValue: A = selectorFn(state)
      const derivedSubs: Array<(value: A) => void> = []

      storeInstance.subscribe((newState) => {
        const newValue = selectorFn(newState)
        if (newValue !== lastValue && !shallowEqual(newValue as unknown, lastValue as unknown)) {
          lastValue = newValue
          for (const fn of [...derivedSubs]) {
            try { Promise.resolve(fn(newValue)).catch(() => {}) } catch { /* dropped, as in notify */ }
          }
        }
      })

      return {
        get: () => selectorFn(state),
        subscribe(fn: (value: A) => void): () => void {
          // Each subscription is its own entry, as in the emitter (level 2), so its unsubscribe removes it and no other, and a second call does nothing. Until 29 Nov 2026 it removed the first entry holding the same function: with one function subscribed twice, unsubscribing one twice removed both.
          const entry: (value: A) => void = (x) => fn(x)
          derivedSubs.push(entry)
          return () => {
            const idx = derivedSubs.indexOf(entry)
            if (idx !== -1) derivedSubs.splice(idx, 1)
          }
        },
      }
    },

    computed<A>(name: string, fn: (s: S) => A): () => A {
      return () => {
        const cached = computedCache.get(name)
        if (cached && cached.lastState === state) return cached.value as A
        const value = fn(state)
        computedCache.set(name, { value, lastState: state })
        return value
      }
    },

    transaction(fn: (s: S) => S): void {
      inTransaction = true
      try {
        pushHistory(fn(state))
      } finally {
        inTransaction = false
      }
      notify()
    },

    history: () => structuredClone(past),

    undo(): void {
      if (historyIndex > 0) {
        historyIndex--
        state = past[historyIndex]
        computedCache.clear()
        notify()
      }
    },

    redo(): void {
      if (historyIndex < past.length - 1) {
        historyIndex++
        state = past[historyIndex]
        computedCache.clear()
        notify()
      }
    },
  }

  return storeInstance
}

export default { store, lens }

export type { StoreOptions as StoreOpts }
