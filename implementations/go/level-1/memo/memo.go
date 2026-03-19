// Package memo caches results of expensive function calls. Given the same
// input, returns the cached result instead of recomputing.
package memo

import (
	"container/list"
	"encoding/json"
	"sync"
)

// MemoFunc is a memoized function with cache inspection and invalidation.
type MemoFunc[K comparable, V any] struct {
	fn      func(K) V
	mu      sync.RWMutex
	cache   map[K]*list.Element
	order   *list.List
	maxSize int
}

type memoEntry[K comparable, V any] struct {
	key   K
	value V
}

// Memo creates a memoized version of fn. Optional maxSize enables LRU eviction.
func Memo[K comparable, V any](fn func(K) V, maxSize ...int) *MemoFunc[K, V] {
	ms := 0
	if len(maxSize) > 0 {
		ms = maxSize[0]
	}
	return &MemoFunc[K, V]{
		fn:      fn,
		cache:   make(map[K]*list.Element),
		order:   list.New(),
		maxSize: ms,
	}
}

// Call returns the cached result for key, or calls fn and caches the result.
func (m *MemoFunc[K, V]) Call(key K) V {
	m.mu.RLock()
	if el, ok := m.cache[key]; ok {
		m.mu.RUnlock()
		if m.maxSize > 0 {
			m.mu.Lock()
			m.order.MoveToFront(el)
			m.mu.Unlock()
		}
		return el.Value.(*memoEntry[K, V]).value
	}
	m.mu.RUnlock()

	m.mu.Lock()
	defer m.mu.Unlock()

	// Double-check after write lock acquisition.
	if el, ok := m.cache[key]; ok {
		if m.maxSize > 0 {
			m.order.MoveToFront(el)
		}
		return el.Value.(*memoEntry[K, V]).value
	}

	value := m.fn(key)
	e := &memoEntry[K, V]{key: key, value: value}
	el := m.order.PushFront(e)
	m.cache[key] = el

	if m.maxSize > 0 && m.order.Len() > m.maxSize {
		if back := m.order.Back(); back != nil {
			delete(m.cache, back.Value.(*memoEntry[K, V]).key)
			m.order.Remove(back)
		}
	}

	return value
}

// Clear removes all cached entries.
func (m *MemoFunc[K, V]) Clear() {
	m.mu.Lock()
	defer m.mu.Unlock()
	m.cache = make(map[K]*list.Element)
	m.order.Init()
}

// Cache returns a copy of the current cache contents.
func (m *MemoFunc[K, V]) Cache() map[K]V {
	m.mu.RLock()
	defer m.mu.RUnlock()
	out := make(map[K]V, len(m.cache))
	for k, el := range m.cache {
		out[k] = el.Value.(*memoEntry[K, V]).value
	}
	return out
}

// Options for MemoKey.
type Options[K comparable] struct {
	KeyFn   func(any) K
	MaxSize int
}

// MemoWithKey is a memoized function using a custom string key.
type MemoWithKey[T, V any] struct {
	fn      func(T) V
	keyFn   func(T) string
	mu      sync.RWMutex
	cache   map[string]*list.Element
	order   *list.List
	maxSize int
}

type keyEntry[V any] struct {
	key   string
	value V
}

// MemoKey creates a memoized function with a custom key derivation function.
func MemoKey[T, V any](fn func(T) V, keyFn func(T) string, maxSize ...int) *MemoWithKey[T, V] {
	ms := 0
	if len(maxSize) > 0 {
		ms = maxSize[0]
	}
	return &MemoWithKey[T, V]{
		fn:      fn,
		keyFn:   keyFn,
		cache:   make(map[string]*list.Element),
		order:   list.New(),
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

// Call returns the cached result or calls fn and caches the result.
func (m *MemoWithKey[T, V]) Call(input T) V {
	key := m.keyFn(input)

	m.mu.RLock()
	if el, ok := m.cache[key]; ok {
		m.mu.RUnlock()
		if m.maxSize > 0 {
			m.mu.Lock()
			m.order.MoveToFront(el)
			m.mu.Unlock()
		}
		return el.Value.(*keyEntry[V]).value
	}
	m.mu.RUnlock()

	m.mu.Lock()
	defer m.mu.Unlock()

	if el, ok := m.cache[key]; ok {
		if m.maxSize > 0 {
			m.order.MoveToFront(el)
		}
		return el.Value.(*keyEntry[V]).value
	}

	value := m.fn(input)
	e := &keyEntry[V]{key: key, value: value}
	el := m.order.PushFront(e)
	m.cache[key] = el

	if m.maxSize > 0 && m.order.Len() > m.maxSize {
		if back := m.order.Back(); back != nil {
			delete(m.cache, back.Value.(*keyEntry[V]).key)
			m.order.Remove(back)
		}
	}

	return value
}

// Clear removes all cached entries.
func (m *MemoWithKey[T, V]) Clear() {
	m.mu.Lock()
	defer m.mu.Unlock()
	m.cache = make(map[string]*list.Element)
	m.order.Init()
}

// Cache returns a copy of the current cache contents.
func (m *MemoWithKey[T, V]) Cache() map[string]V {
	m.mu.RLock()
	defer m.mu.RUnlock()
	out := make(map[string]V, len(m.cache))
	for k, el := range m.cache {
		out[k] = el.Value.(*keyEntry[V]).value
	}
	return out
}
