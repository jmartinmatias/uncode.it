/**
 * cache — Level 3 Primitive
 *
 * LRU cache with TTL, event emission, and a `wrap()` helper for memoization.
 *
 * Composes from:
 *   - Level-2 option (Option type for hit/miss)
 *   - Level-2 emitter (event system)
 */

import { type Option, some as l2some, none as l2none, isSome } from '../../level-2/option/index'
import { emitter as createL2Emitter } from '../../level-2/emitter/index'

export { Option, isSome }

/** Wrap a value in a Some option. */
export const some = <V>(value: V): Option<V> => l2some(value)

/** A None option. */
export const nothing: Option<never> = l2none()

// ─── Event system ─────────────────────────────────────────────────────────────

/** Cache event types. */
export type CacheEventType = 'hit' | 'miss' | 'set' | 'evict' | 'expire'

/** Payload for cache events. */
export interface CacheEventPayload<K, V> {
  readonly key: K
  readonly value?: V
}

type EventListener<K, V> = (payload: CacheEventPayload<K, V>) => void

// ─── LRU doubly-linked list node ──────────────────────────────────────────────

interface LRUNode<K, V> {
  readonly key: K
  value: V
  expiresAt: number | null
  prev: LRUNode<K, V> | null
  next: LRUNode<K, V> | null
}

// ─── Cache options ────────────────────────────────────────────────────────────

/** Configuration for cache creation. */
export interface CacheOptions {
  /** Maximum number of entries. LRU eviction on overflow. */
  readonly maxSize?: number
  /** Default TTL in milliseconds. 0 / undefined = no expiry. */
  readonly ttlMs?: number
  /** The spec's name for ttlMs (milliseconds). Until 29 Nov 2026 it was not read: a cache given
   *  { defaultTTL } as the spec writes it never expired anything. */
  readonly defaultTTL?: number
  /** Called with each entry pushed out by the size limit (the spec's option; until 29 Nov 2026
   *  not read). A callback that throws does not stop the set. */
  readonly onEvict?: (key: unknown, value: unknown) => void
}

// ─── Cache class ──────────────────────────────────────────────────────────────

/**
 * LRU cache with TTL, events, and a `wrap()` helper.
 *
 * @example
 * const c = new Cache<string, number>({ maxSize: 100, ttlMs: 60000 })
 * c.set('x', 42)
 * c.get('x') // Some(42)
 */
export class Cache<K = string, V = unknown> {
  private readonly map = new Map<K, LRUNode<K, V>>()
  private readonly maxSize: number
  private readonly defaultTtl: number | null
  private head: LRUNode<K, V> | null = null
  private tail: LRUNode<K, V> | null = null
  private readonly events = createL2Emitter()

  constructor(opts: CacheOptions = {}) {
    this.maxSize = opts.maxSize ?? Infinity
    const ttl = opts.ttlMs ?? opts.defaultTTL
    this.defaultTtl = ttl && ttl > 0 ? ttl : null
    if (opts.onEvict) {
      const onEvict = opts.onEvict
      this.events.on('evict', (d: unknown) => { const e = d as { key: unknown; value: unknown }; return onEvict(e.key, e.value) }) // what it throws goes where a listener's error goes
    }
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
      return l2none() as Option<V>
    }

    if (node.expiresAt !== null && Date.now() > node.expiresAt) {
      this.deleteNode(node)
      this.events.emit('expire', { key })
      this.events.emit('miss', { key })
      return l2none() as Option<V>
    }

    this.moveToHead(node)
    this.events.emit('hit', { key, value: node.value })
    return some(node.value)
  }

  /** Store a value. Optional per-entry TTL override. */
  set(key: K, value: V, ttlMs?: number): this {
    const existing = this.map.get(key)
    const ttl = ttlMs !== undefined && ttlMs > 0 ? ttlMs : this.defaultTtl
    const expiresAt = ttl !== null ? Date.now() + ttl : null

    if (existing) {
      existing.value = value
      existing.expiresAt = expiresAt
      this.moveToHead(existing)
    } else {
      const node: LRUNode<K, V> = { key, value, expiresAt, prev: null, next: null }
      this.map.set(key, node)
      this.addToHead(node)

      if (this.map.size > this.maxSize && this.tail) {
        const evicted = this.tail
        this.deleteNode(evicted)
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
      this.deleteNode(node)
      this.events.emit('expire', { key })
      return false
    }
    return true
  }

  /** Remove an entry. Returns true if it existed. */
  delete(key: K): boolean {
    const node = this.map.get(key)
    if (!node) return false
    this.deleteNode(node)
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

  /** All keys. */
  keys(): K[] {
    return Array.from(this.map.keys())
  }

  /** All [key, value] pairs (skips expired entries lazily). */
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
   * Wrap a function so its results are cached.
   *
   * @param fn    The function to memoize.
   * @param keyFn Derive a cache key from the arguments (default: the first argument itself).
   *
   * An object, a list or a function as first argument is not cached unless a keyFn is given: another
   * object with the same contents would be another key, held for good and never found again. Until
   * 25 Dec 2026 the key was the first argument as text. Every plain object reads "[object Object]",
   * so f({ id: 2 }) was answered with what f({ id: 1 }) had got.
   * Two functions wrapped by one cache share its keys: give each its own cache, or a keyFn.
   */
  wrap<A extends unknown[], R extends V>(
    fn: (...args: A) => R | Promise<R>,
    keyFn?: (...args: A) => K,
  ): (...args: A) => Promise<R> {
    return async (...args: A): Promise<R> => {
      const first = args[0]
      if (!keyFn && (typeof first === 'function' || (typeof first === 'object' && first !== null))) return fn(...args)
      const key = keyFn ? keyFn(...args) : (first as K)
      const cached = this.get(key)
      if (cached.kind === 'some') return cached.value as R
      const value = await fn(...args)
      this.set(key, value)
      return value
    }
  }

  /** Subscribe to cache events. Returns an unsubscribe function. */
  on(event: CacheEventType, fn: EventListener<K, V>): () => void {
    return this.events.on(event, fn as (data: unknown) => void)
  }

  // ─── LRU internals ────────────────────────────────────────────────────────

  private addToHead(node: LRUNode<K, V>): void {
    node.prev = null
    node.next = this.head
    if (this.head) this.head.prev = node
    this.head = node
    if (!this.tail) this.tail = node
  }

  private removeFromList(node: LRUNode<K, V>): void {
    if (node.prev) node.prev.next = node.next
    else this.head = node.next
    if (node.next) node.next.prev = node.prev
    else this.tail = node.prev
    node.prev = null
    node.next = null
  }

  private moveToHead(node: LRUNode<K, V>): void {
    if (this.head === node) return
    this.removeFromList(node)
    this.addToHead(node)
  }

  private deleteNode(node: LRUNode<K, V>): void {
    this.map.delete(node.key)
    this.removeFromList(node)
  }
}

// ─── Factory ──────────────────────────────────────────────────────────────────

/** Create an LRU cache with optional TTL and event emission. */
export function createCache<K = string, V = unknown>(opts?: CacheOptions): Cache<K, V> {
  return new Cache<K, V>(opts)
}

export default { Cache, createCache, some, nothing }
