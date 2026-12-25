// Package cache provides a thread-safe, generic in-memory key-value store
// with TTL expiration, LRU eviction, event callbacks, and transparent caching
// via Wrap.
package cache

import (
	"math"
	"sync"
	"time"
)

// ---------- Event system ----------

// Event names emitted by the cache.
const (
	EventHit    = "hit"
	EventMiss   = "miss"
	EventSet    = "set"
	EventEvict  = "evict"
	EventExpire = "expire"
)

// HandlerFunc is the callback signature for cache events. A handler, and OnEvict too, is called when
// the operation is done and the lock is let go, so it may use the cache.
// Data is an EventData[K, V] containing the key and (for set/evict/expire) the value.
type HandlerFunc[K comparable, V any] func(EventData[K, V])

// EventData carries event payload.
type EventData[K comparable, V any] struct {
	Key   K
	Value V
}

type subscription[K comparable, V any] struct {
	id int
	fn HandlerFunc[K, V]
}

// ---------- Doubly-linked list (LRU order) ----------

type lruNode[K comparable, V any] struct {
	key       K
	value     V
	expiresAt time.Time // zero means no TTL
	prev      *lruNode[K, V]
	next      *lruNode[K, V]
}

func (n *lruNode[K, V]) expired(now time.Time) bool {
	return !n.expiresAt.IsZero() && now.After(n.expiresAt)
}

// ---------- Cache ----------

// Cache is a generic, thread-safe in-memory cache with LRU eviction and TTL.
type Cache[K comparable, V any] struct {
	mu         sync.RWMutex
	items      map[K]*lruNode[K, V]
	head       *lruNode[K, V] // most recently used
	tail       *lruNode[K, V] // least recently used
	maxSize    int
	defaultTTL time.Duration
	onEvict    func(K, V)

	// event subscriptions
	subMu  sync.RWMutex
	subs   map[string][]subscription[K, V]
	nextID int

	// time source (for testing)
	now func() time.Time
}

// Options configures a Cache.
type Options[K comparable, V any] struct {
	// MaxSize is the maximum number of entries (0 = unlimited).
	MaxSize int
	// DefaultTTLMs is the default time-to-live in milliseconds (0 = no expiry).
	DefaultTTLMs int
	// OnEvict is called when an item is evicted due to LRU overflow. It may use the cache.
	OnEvict func(K, V)
	// Now is the clock the cache reads; time.Now when left out. For tests, and for a program that
	// keeps its own time (added 29 Nov 2026).
	Now func() time.Time
}

// New creates a ready-to-use Cache.
func New[K comparable, V any](opts ...Options[K, V]) *Cache[K, V] {
	var o Options[K, V]
	if len(opts) > 0 {
		o = opts[0]
	}
	c := &Cache[K, V]{
		items:      make(map[K]*lruNode[K, V]),
		maxSize:    o.MaxSize,
		defaultTTL: millis(o.DefaultTTLMs),
		onEvict:    o.OnEvict,
		subs:       make(map[string][]subscription[K, V]),
		now:        time.Now,
	}
	if o.Now != nil {
		c.now = o.Now
	}
	return c
}

// Get retrieves a value. Returns (value, true) on hit, (zero, false) on miss.
// Expired entries are lazily removed and return a miss.
func (c *Cache[K, V]) Get(key K) (V, bool) {
	value, found, expired := c.look(key)
	if found && !expired {
		c.emit(EventHit, key, value)
		return value, true
	}
	if expired {
		c.emit(EventExpire, key, value)
	}
	var zero V
	c.emit(EventMiss, key, zero)
	return zero, false
}

// look is Get without its events. An expired entry is removed, and its last value is given.
func (c *Cache[K, V]) look(key K) (value V, found, expired bool) {
	c.mu.Lock()
	defer c.mu.Unlock()
	node, ok := c.items[key]
	if !ok {
		return value, false, false
	}
	if node.expired(c.now()) {
		c.removeNode(node)
		delete(c.items, key)
		return node.value, true, true
	}
	c.moveToFront(node)
	return node.value, true, false
}

// Set stores a value. ttlMs overrides the default TTL for this entry (0 = use default).
func (c *Cache[K, V]) Set(key K, value V, ttlMs ...int) {
	victim := c.put(key, value, ttlMs...)
	c.emit(EventSet, key, value)
	if victim != nil {
		if c.onEvict != nil {
			c.onEvict(victim.key, victim.value)
		}
		c.emit(EventEvict, victim.key, victim.value)
	}
}

// put is Set without its events. It gives the entry that had to make room, if any.
func (c *Cache[K, V]) put(key K, value V, ttlMs ...int) *lruNode[K, V] {
	c.mu.Lock()
	defer c.mu.Unlock()

	ttl := c.defaultTTL
	if len(ttlMs) > 0 && ttlMs[0] > 0 {
		ttl = millis(ttlMs[0])
	}

	var expiresAt time.Time
	if ttl > 0 {
		expiresAt = c.now().Add(ttl)
	}

	if node, ok := c.items[key]; ok {
		node.value = value
		node.expiresAt = expiresAt
		c.moveToFront(node)
		return nil
	}

	node := &lruNode[K, V]{
		key:       key,
		value:     value,
		expiresAt: expiresAt,
	}
	c.items[key] = node
	c.pushFront(node)

	if c.maxSize > 0 && len(c.items) > c.maxSize {
		victim := c.tail
		c.removeNode(victim)
		delete(c.items, victim.key)
		return victim
	}
	return nil
}

// millis turns ms into a duration. Above about 292 years the multiplication wraps round, and an
// entry could expire at once. Such a time is as long as a duration can be.
func millis(ms int) time.Duration {
	if int64(ms) > int64(math.MaxInt64/time.Millisecond) {
		return time.Duration(math.MaxInt64)
	}
	return time.Duration(ms) * time.Millisecond
}

// Has returns true if the key exists and is not expired.
func (c *Cache[K, V]) Has(key K) bool {
	c.mu.RLock()
	node, ok := c.items[key]
	if !ok {
		c.mu.RUnlock()
		return false
	}
	expired := node.expired(c.now())
	c.mu.RUnlock()

	if expired {
		// Remove lazily via Get
		c.Get(key)
		return false
	}
	return true
}

// Delete removes a key. Returns true if the key existed.
func (c *Cache[K, V]) Delete(key K) bool {
	c.mu.Lock()
	defer c.mu.Unlock()

	node, ok := c.items[key]
	if !ok {
		return false
	}
	c.removeNode(node)
	delete(c.items, key)
	return true
}

// Clear removes all entries.
func (c *Cache[K, V]) Clear() {
	c.mu.Lock()
	defer c.mu.Unlock()

	c.items = make(map[K]*lruNode[K, V])
	c.head = nil
	c.tail = nil
}

// Size returns the number of (possibly expired) entries.
func (c *Cache[K, V]) Size() int {
	c.mu.RLock()
	defer c.mu.RUnlock()
	return len(c.items)
}

// Keys returns all keys (including possibly expired ones).
func (c *Cache[K, V]) Keys() []K {
	c.mu.RLock()
	defer c.mu.RUnlock()

	keys := make([]K, 0, len(c.items))
	node := c.head
	for node != nil {
		keys = append(keys, node.key)
		node = node.next
	}
	return keys
}

// Entries returns all key-value pairs in LRU order (most recent first).
func (c *Cache[K, V]) Entries() []struct {
	Key   K
	Value V
} {
	c.mu.RLock()
	defer c.mu.RUnlock()

	entries := make([]struct {
		Key   K
		Value V
	}, 0, len(c.items))
	node := c.head
	for node != nil {
		entries = append(entries, struct {
			Key   K
			Value V
		}{node.key, node.value})
		node = node.next
	}
	return entries
}

// Wrap creates a cached version of fn. The keyFn derives a cache key from the
// argument; if nil, the argument itself is used as the key (requires K == A).
func Wrap[K comparable, V any](c *Cache[K, V], fn func(K) (V, error)) func(K) (V, error) {
	return func(arg K) (V, error) {
		if v, ok := c.Get(arg); ok {
			return v, nil
		}
		v, err := fn(arg)
		if err != nil {
			return v, err
		}
		c.Set(arg, v)
		return v, nil
	}
}

// WrapWithKeyFn creates a cached version of fn using a custom key derivation function.
func WrapWithKeyFn[A any, K comparable, V any](c *Cache[K, V], fn func(A) (V, error), keyFn func(A) K) func(A) (V, error) {
	return func(arg A) (V, error) {
		key := keyFn(arg)
		if v, ok := c.Get(key); ok {
			return v, nil
		}
		v, err := fn(arg)
		if err != nil {
			return v, err
		}
		c.Set(key, v)
		return v, nil
	}
}

// On registers a handler for a cache event and returns an unsubscribe function.
func (c *Cache[K, V]) On(event string, handler HandlerFunc[K, V]) func() {
	c.subMu.Lock()
	id := c.nextID
	c.nextID++
	c.subs[event] = append(c.subs[event], subscription[K, V]{id: id, fn: handler})
	c.subMu.Unlock()

	return func() {
		c.subMu.Lock()
		defer c.subMu.Unlock()
		entries := c.subs[event]
		kept := make([]subscription[K, V], 0, len(entries))
		for _, s := range entries {
			if s.id != id {
				kept = append(kept, s)
			}
		}
		if len(kept) == 0 {
			delete(c.subs, event)
		} else {
			c.subs[event] = kept
		}
	}
}

// ---------- Internal: event emission ----------

// emit fires all handlers for the given event. The caller must hold neither subMu nor c.mu: a handler
// may use the cache. Until 25 Dec 2026 c.mu was held, so a handler that asked for the size waited for
// ever, and with it everyone who used the cache.
func (c *Cache[K, V]) emit(event string, key K, value V) {
	c.subMu.RLock()
	handlers := make([]HandlerFunc[K, V], len(c.subs[event]))
	for i, s := range c.subs[event] {
		handlers[i] = s.fn
	}
	c.subMu.RUnlock()

	data := EventData[K, V]{Key: key, Value: value}
	for _, fn := range handlers {
		fn(data)
	}
}

// ---------- Internal: doubly-linked list operations ----------

func (c *Cache[K, V]) pushFront(node *lruNode[K, V]) {
	node.prev = nil
	node.next = c.head
	if c.head != nil {
		c.head.prev = node
	}
	c.head = node
	if c.tail == nil {
		c.tail = node
	}
}

func (c *Cache[K, V]) removeNode(node *lruNode[K, V]) {
	if node.prev != nil {
		node.prev.next = node.next
	} else {
		c.head = node.next
	}
	if node.next != nil {
		node.next.prev = node.prev
	} else {
		c.tail = node.prev
	}
	node.prev = nil
	node.next = nil
}

func (c *Cache[K, V]) moveToFront(node *lruNode[K, V]) {
	if c.head == node {
		return
	}
	c.removeNode(node)
	c.pushFront(node)
}
