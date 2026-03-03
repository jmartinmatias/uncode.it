/**
 * cache — Level 3 Primitive
 *
 * LRU cache with TTL, event emission, and a wrap() helper.
 * Option type, emitter, and LRU tracking are all implemented inline
 * (no L2 imports needed — this is fully self-contained at L3).
 */

// ─── Option type (inline) ─────────────────────────────────────────────────────

export type Option<V> = { some: true; value: V } | { some: false }

export function some<V>(value: V): Option<V> {
  return { some: true, value }
}

export const nothing: Option<never> = { some: false }

// ─── Event system (inline) ────────────────────────────────────────────────────

export type CacheEventType = 'hit' | 'miss' | 'set' | 'evict' | 'expire'

export interface CacheEventPayload<K, V> {
  key: K
  value?: V
}

type EventListener<K, V> = (payload: CacheEventPayload<K, V>) => void

class EventEmitter<K, V> {
  private listeners = new Map<CacheEventType, Array<EventListener<K, V>>>()

  on(event: CacheEventType, fn: EventListener<K, V>): () => void {
    const list = this.listeners.get(event) ?? []
    list.push(fn)
    this.listeners.set(event, list)
    return () => this.off(event, fn)
  }

  off(event: CacheEventType, fn: EventListener<K, V>): void {
    const list = this.listeners.get(event) ?? []
    this.listeners.set(event, list.filter(l => l !== fn))
  }

  emit(event: CacheEventType, payload: CacheEventPayload<K, V>): void {
    for (const fn of this.listeners.get(event) ?? []) {
      fn(payload)
    }
  }
}

// ─── LRU bookkeeping (doubly-linked list) ─────────────────────────────────────

interface LRUNode<K, V> {
  key: K
  value: V
  expiresAt: number | null   // null = no TTL
  prev: LRUNode<K, V> | null
  next: LRUNode<K, V> | null
}

// ─── Cache options ────────────────────────────────────────────────────────────

export interface CacheOptions {
  /** Maximum number of entries. Oldest LRU entry is evicted on overflow. */
  maxSize?: number
  /** Default TTL in milliseconds. 0 / undefined = no expiry. */
  ttlMs?: number
}

// ─── Cache class ──────────────────────────────────────────────────────────────

export class Cache<K = string, V = unknown> {
  private readonly map = new Map<K, LRUNode<K, V>>()
  private readonly maxSize: number
  private readonly defaultTtl: number | null
  private head: LRUNode<K, V> | null = null   // MRU end
  private tail: LRUNode<K, V> | null = null   // LRU end
  private readonly events = new EventEmitter<K, V>()

  constructor(opts: CacheOptions = {}) {
    this.maxSize = opts.maxSize ?? Infinity
    this.defaultTtl = opts.ttlMs && opts.ttlMs > 0 ? opts.ttlMs : null
  }

  // ─── Public API ────────────────────────────────────────────────────────────

  /**
   * Retrieve a value. Returns Some(value) on hit, nothing on miss or expiry.
   * Lazy TTL: expiry is checked on access.
   */
  get(key: K): Option<V> {
    const node = this.map.get(key)
    if (!node) {
      this.events.emit('miss', { key })
      return nothing as Option<V>
    }

    // Check TTL
    if (node.expiresAt !== null && Date.now() > node.expiresAt) {
      this._delete(node)
      this.events.emit('expire', { key })
      this.events.emit('miss', { key })
      return nothing as Option<V>
    }

    // Move to MRU head
    this._moveToHead(node)
    this.events.emit('hit', { key, value: node.value })
    return some(node.value)
  }

  /**
   * Store a value. Optional per-entry TTL override.
   */
  set(key: K, value: V, ttlMs?: number): this {
    const existing = this.map.get(key)
    const ttl = ttlMs !== undefined && ttlMs > 0
      ? ttlMs
      : this.defaultTtl
    const expiresAt = ttl !== null ? Date.now() + ttl : null

    if (existing) {
      existing.value = value
      existing.expiresAt = expiresAt
      this._moveToHead(existing)
    } else {
      const node: LRUNode<K, V> = { key, value, expiresAt, prev: null, next: null }
      this.map.set(key, node)
      this._addToHead(node)

      // Evict LRU if over capacity
      if (this.map.size > this.maxSize && this.tail) {
        const evicted = this.tail
        this._delete(evicted)
        this.events.emit('evict', { key: evicted.key, value: evicted.value })
      }
    }

    this.events.emit('set', { key, value })
    return this
  }

  /** Check if a non-expired entry exists. */
  has(key: K): boolean {
    const node = this.map.get(key)
    if (!node) return false
    if (node.expiresAt !== null && Date.now() > node.expiresAt) {
      this._delete(node)
      this.events.emit('expire', { key })
      return false
    }
    return true
  }

  /** Remove an entry. Returns true if it existed. */
  delete(key: K): boolean {
    const node = this.map.get(key)
    if (!node) return false
    this._delete(node)
    return true
  }

  /** Remove all entries. */
  clear(): this {
    this.map.clear()
    this.head = null
    this.tail = null
    return this
  }

  /** Number of entries (includes potentially expired but not yet accessed). */
  size(): number {
    return this.map.size
  }

  /** All keys (includes potentially expired but not yet accessed). */
  keys(): K[] {
    return Array.from(this.map.keys())
  }

  /** All [key, value] pairs (skips expired entries, lazy). */
  entries(): Array<[K, V]> {
    const now = Date.now()
    const result: Array<[K, V]> = []
    for (const [k, node] of this.map) {
      if (node.expiresAt === null || now <= node.expiresAt) {
        result.push([k, node.value])
      }
    }
    return result
  }

  /**
   * Wrap an async (or sync) function so its results are cached.
   * @param fn      The function to memoize.
   * @param keyFn   Derive a cache key from the arguments (default: first arg as string).
   */
  wrap<A extends unknown[], R extends V>(
    fn: (...args: A) => R | Promise<R>,
    keyFn?: (...args: A) => K,
  ): (...args: A) => Promise<R> {
    return async (...args: A): Promise<R> => {
      const key = keyFn ? keyFn(...args) : (String(args[0]) as unknown as K)
      const cached = this.get(key)
      if (cached.some) return cached.value as R
      const value = await fn(...args)
      this.set(key, value)
      return value
    }
  }

  /** Subscribe to cache events. Returns an unsubscribe function. */
  on(event: CacheEventType, fn: EventListener<K, V>): () => void {
    return this.events.on(event, fn)
  }

  // ─── LRU internals ────────────────────────────────────────────────────────

  private _addToHead(node: LRUNode<K, V>): void {
    node.prev = null
    node.next = this.head
    if (this.head) this.head.prev = node
    this.head = node
    if (!this.tail) this.tail = node
  }

  private _removeFromList(node: LRUNode<K, V>): void {
    if (node.prev) node.prev.next = node.next
    else this.head = node.next
    if (node.next) node.next.prev = node.prev
    else this.tail = node.prev
    node.prev = null
    node.next = null
  }

  private _moveToHead(node: LRUNode<K, V>): void {
    if (this.head === node) return
    this._removeFromList(node)
    this._addToHead(node)
  }

  private _delete(node: LRUNode<K, V>): void {
    this.map.delete(node.key)
    this._removeFromList(node)
  }
}

// ─── Factory ──────────────────────────────────────────────────────────────────

export function createCache<K = string, V = unknown>(opts?: CacheOptions): Cache<K, V> {
  return new Cache<K, V>(opts)
}

export default { Cache, createCache, some, nothing }
