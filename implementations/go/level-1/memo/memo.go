package memo

import (
	"encoding/json"
	"sync"
)

// entry holds a cached value and whether the value has been set.
type entry[V any] struct {
	value V
	set   bool
}

// MemoFunc is a memoized function with cache inspection and clear capabilities.
type MemoFunc[K comparable, V any] struct {
	fn      func(K) V
	cache   map[K]entry[V]
	mu      sync.RWMutex
	maxSize int
	order   []K // LRU order: most recently used at end, least recently used at index 0
}

// Options for Memo.
type Options[K comparable] struct {
	KeyFn   func(any) K
	MaxSize int
}

// Memo creates a memoized version of fn. Optionally provide a maxSize for LRU eviction.
func Memo[K comparable, V any](fn func(K) V, maxSize ...int) *MemoFunc[K, V] {
	ms := 0
	if len(maxSize) > 0 {
		ms = maxSize[0]
	}
	return &MemoFunc[K, V]{
		fn:      fn,
		cache:   make(map[K]entry[V]),
		maxSize: ms,
	}
}

// moveToBack moves key to the end of the order slice (most recently used position).
// Must be called while holding write lock.
func (m *MemoFunc[K, V]) moveToBack(key K) {
	for i, k := range m.order {
		if k == key {
			m.order = append(m.order[:i], m.order[i+1:]...)
			m.order = append(m.order, key)
			return
		}
	}
}

// Call returns the cached result for key, or calls fn and caches the result.
// On a cache hit, the key is promoted to most-recently-used in LRU order.
func (m *MemoFunc[K, V]) Call(key K) V {
	m.mu.RLock()
	if e, ok := m.cache[key]; ok {
		m.mu.RUnlock()
		// Promote to most-recently-used under write lock
		if m.maxSize > 0 {
			m.mu.Lock()
			m.moveToBack(key)
			m.mu.Unlock()
		}
		return e.value
	}
	m.mu.RUnlock()

	m.mu.Lock()
	defer m.mu.Unlock()

	// Double-check after acquiring write lock
	if e, ok := m.cache[key]; ok {
		if m.maxSize > 0 {
			m.moveToBack(key)
		}
		return e.value
	}

	value := m.fn(key)
	m.cache[key] = entry[V]{value: value, set: true}

	if m.maxSize > 0 {
		m.order = append(m.order, key)
		if len(m.order) > m.maxSize {
			// Evict least recently used (index 0)
			oldest := m.order[0]
			m.order = m.order[1:]
			delete(m.cache, oldest)
		}
	}

	return value
}

// Clear removes all cached entries.
func (m *MemoFunc[K, V]) Clear() {
	m.mu.Lock()
	defer m.mu.Unlock()
	m.cache = make(map[K]entry[V])
	m.order = nil
}

// Cache returns a copy of the current cache map (values only).
func (m *MemoFunc[K, V]) Cache() map[K]V {
	m.mu.RLock()
	defer m.mu.RUnlock()
	result := make(map[K]V, len(m.cache))
	for k, e := range m.cache {
		result[k] = e.value
	}
	return result
}

// MemoWithKeyFn creates a memoized function using a string key derived from keyFn.
// This allows caching by a custom key (e.g., by ID field).
type MemoWithKey[T any, V any] struct {
	fn      func(T) V
	keyFn   func(T) string
	cache   map[string]entry[V]
	mu      sync.RWMutex
	maxSize int
	order   []string
}

// MemoKey creates a memoized function with a custom key function.
func MemoKey[T any, V any](fn func(T) V, keyFn func(T) string, maxSize ...int) *MemoWithKey[T, V] {
	ms := 0
	if len(maxSize) > 0 {
		ms = maxSize[0]
	}
	return &MemoWithKey[T, V]{
		fn:      fn,
		keyFn:   keyFn,
		cache:   make(map[string]entry[V]),
		maxSize: ms,
	}
}

// DefaultKeyFn returns the JSON string representation of a value.
func DefaultKeyFn(v any) string {
	b, err := json.Marshal(v)
	if err != nil {
		return ""
	}
	return string(b)
}

// moveToBack moves key to the end of the order slice (most recently used position).
// Must be called while holding write lock.
func (m *MemoWithKey[T, V]) moveToBack(key string) {
	for i, k := range m.order {
		if k == key {
			m.order = append(m.order[:i], m.order[i+1:]...)
			m.order = append(m.order, key)
			return
		}
	}
}

// Call returns cached result or calls fn.
// On a cache hit, the key is promoted to most-recently-used in LRU order.
func (m *MemoWithKey[T, V]) Call(input T) V {
	key := m.keyFn(input)

	m.mu.RLock()
	if e, ok := m.cache[key]; ok {
		m.mu.RUnlock()
		if m.maxSize > 0 {
			m.mu.Lock()
			m.moveToBack(key)
			m.mu.Unlock()
		}
		return e.value
	}
	m.mu.RUnlock()

	m.mu.Lock()
	defer m.mu.Unlock()

	if e, ok := m.cache[key]; ok {
		if m.maxSize > 0 {
			m.moveToBack(key)
		}
		return e.value
	}

	value := m.fn(input)
	m.cache[key] = entry[V]{value: value, set: true}

	if m.maxSize > 0 {
		m.order = append(m.order, key)
		if len(m.order) > m.maxSize {
			oldest := m.order[0]
			m.order = m.order[1:]
			delete(m.cache, oldest)
		}
	}

	return value
}

// Clear removes all cached entries.
func (m *MemoWithKey[T, V]) Clear() {
	m.mu.Lock()
	defer m.mu.Unlock()
	m.cache = make(map[string]entry[V])
	m.order = nil
}

// Cache returns a copy of the current cache map.
func (m *MemoWithKey[T, V]) Cache() map[string]V {
	m.mu.RLock()
	defer m.mu.RUnlock()
	result := make(map[string]V, len(m.cache))
	for k, e := range m.cache {
		result[k] = e.value
	}
	return result
}
