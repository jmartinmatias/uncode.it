/**
 * store — Level 3 Primitive
 * Immutable state container with subscriptions and computed values.
 * Uses inline lens helpers for focused state access.
 */

// ─── Lens (inline, minimal) ────────────────────────────────────────────────────

export interface Lens<S, A> {
  get(s: S): A
  set(s: S, a: A): S
}

export function lens<S, A>(getter: (s: S) => A, setter: (s: S, a: A) => S): Lens<S, A> {
  return { get: getter, set: setter }
}

// ─── Derived stream ────────────────────────────────────────────────────────────

export interface DerivedStream<A> {
  get(): A
  subscribe(fn: (value: A) => void): () => void
}

// ─── Store interface ───────────────────────────────────────────────────────────

export interface Store<S> {
  /** Get the current state (or a focused value through a lens). */
  get(): S
  get<A>(l: Lens<S, A>): A

  /** Replace state entirely. */
  set(newState: S): void

  /** Update state with a function. */
  update(fn: (s: S) => S): void
  /** Focused update through a lens. */
  update<A>(l: Lens<S, A>, fn: (a: A) => A): void

  /** Subscribe to state changes. Returns unsubscribe fn. */
  subscribe(fn: (state: S) => void): () => void

  /** Derived stream — emits only when selector value changes (shallow equality). */
  select<A>(selectorFn: (s: S) => A): DerivedStream<A>

  /** Cached derived value — recalculates when state changes. */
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

// ─── Implementation ────────────────────────────────────────────────────────────

function shallowEqual(a: unknown, b: unknown): boolean {
  if (a === b) return true
  if (a === null || b === null) return false
  if (typeof a !== 'object' || typeof b !== 'object') return false
  const ka = Object.keys(a as object)
  const kb = Object.keys(b as object)
  if (ka.length !== kb.length) return false
  for (const k of ka) {
    if ((a as Record<string, unknown>)[k] !== (b as Record<string, unknown>)[k]) return false
  }
  return true
}

export interface StoreOptions {
  /** Maximum number of history entries to retain. Oldest entries are discarded when exceeded. */
  maxHistory?: number
}

export function store<S>(initialState: S, options: StoreOptions = {}): Store<S> {
  const { maxHistory } = options

  // State
  let _state: S = initialState

  // History for undo/redo — always end at _historyIndex
  const _past: S[] = [initialState]
  let _historyIndex = 0

  // Subscribers
  const _subscribers: Array<(state: S) => void> = []

  // Computed cache: name → { value, lastState }
  const _computedCache = new Map<string, { value: unknown; lastState: S }>()

  // Whether we're in a transaction
  let _inTransaction = false

  function _notify() {
    for (const fn of _subscribers) {
      fn(_state)
    }
  }

  function _pushHistory(newState: S) {
    // Truncate redo history
    _past.splice(_historyIndex + 1)
    _past.push(newState)
    _historyIndex = _past.length - 1
    // Enforce max history size — drop oldest entries
    if (maxHistory !== undefined && _past.length > maxHistory) {
      const excess = _past.length - maxHistory
      _past.splice(0, excess)
      _historyIndex = _past.length - 1
    }
    _state = newState
    // Invalidate computed cache
    _computedCache.clear()
  }

  const store: Store<S> = {
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    get(l?: Lens<S, any>): any {
      if (l === undefined) return _state
      return l.get(_state)
    },

    set(newState: S): void {
      _pushHistory(newState)
      if (!_inTransaction) _notify()
    },

    update(lOrFn: unknown, fn?: unknown): void {
      if (typeof lOrFn === 'function') {
        // update(fn)
        const newState = (lOrFn as (s: S) => S)(_state)
        _pushHistory(newState)
        if (!_inTransaction) _notify()
      } else {
        // update(lens, fn)
        const l = lOrFn as Lens<S, unknown>
        const updater = fn as (a: unknown) => unknown
        const current = l.get(_state)
        const updated = updater(current)
        const newState = l.set(_state, updated)
        _pushHistory(newState)
        if (!_inTransaction) _notify()
      }
    },

    subscribe(fn: (state: S) => void): () => void {
      _subscribers.push(fn)
      return () => {
        const idx = _subscribers.indexOf(fn)
        if (idx !== -1) _subscribers.splice(idx, 1)
      }
    },

    select<A>(selectorFn: (s: S) => A): DerivedStream<A> {
      let _lastValue: A = selectorFn(_state)
      const _derivedSubs: Array<(value: A) => void> = []

      // Subscribe to store updates
      store.subscribe((newState) => {
        const newValue = selectorFn(newState)
        if (!shallowEqual(newValue as unknown, _lastValue as unknown) && newValue !== _lastValue) {
          _lastValue = newValue
          for (const fn of _derivedSubs) fn(newValue)
        }
      })

      return {
        get() {
          return selectorFn(_state)
        },
        subscribe(fn: (value: A) => void): () => void {
          _derivedSubs.push(fn)
          return () => {
            const idx = _derivedSubs.indexOf(fn)
            if (idx !== -1) _derivedSubs.splice(idx, 1)
          }
        },
      }
    },

    computed<A>(name: string, fn: (s: S) => A): () => A {
      return () => {
        const cached = _computedCache.get(name)
        if (cached && cached.lastState === _state) {
          return cached.value as A
        }
        const value = fn(_state)
        _computedCache.set(name, { value, lastState: _state })
        return value
      }
    },

    transaction(fn: (s: S) => S): void {
      _inTransaction = true
      try {
        const newState = fn(_state)
        _pushHistory(newState)
      } finally {
        _inTransaction = false
      }
      _notify()
    },

    history(): S[] {
      return structuredClone(_past)
    },

    undo(): void {
      if (_historyIndex > 0) {
        _historyIndex--
        _state = _past[_historyIndex]
        _computedCache.clear()
        _notify()
      }
    },

    redo(): void {
      if (_historyIndex < _past.length - 1) {
        _historyIndex++
        _state = _past[_historyIndex]
        _computedCache.clear()
        _notify()
      }
    },
  }

  return store
}

export default { store, lens }
export type { StoreOptions as StoreOpts }
