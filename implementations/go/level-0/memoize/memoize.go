package memoize

import (
	"container/list"
	"fmt"
	"sync"
)

// Options configures memoization behavior.
type Options struct {
	// MaxSize is the maximum number of cache entries. 0 means unlimited.
	MaxSize int
	// KeyFn generates a cache key from the arguments. If nil, uses fmt.Sprintf.
	//
	// NOTE: the default key function (fmt.Sprintf("%v", args)) has limitations:
	// - Distinct pointer values that print identically will collide.
	// - Types without a meaningful %v representation (e.g., channels, funcs)
	//   may produce unstable or colliding keys.
	// - For composite arguments (structs, maps), key stability depends on the
	//   fmt output, which may vary for maps with different iteration order.
	// Provide a custom KeyFn for deterministic, collision-free caching.
	KeyFn func(args ...any) string
}

// cacheEntry holds a cached value and its position in the eviction list.
type cacheEntry struct {
	value   any
	key     string
	element *list.Element // position in the LRU eviction list
}

// memoizedState holds the cache for a memoized function.
type memoizedState struct {
	mu      sync.Mutex
	cache   map[string]*cacheEntry
	order   *list.List // front = newest, back = oldest (evict from back)
	maxSize int
	keyFn   func(args ...any) string
}

func defaultKeyFn(args ...any) string {
	return fmt.Sprintf("%v", args)
}

func (s *memoizedState) get(key string) (any, bool) {
	s.mu.Lock()
	defer s.mu.Unlock()
	entry, ok := s.cache[key]
	if !ok {
		return nil, false
	}
	// Move to front (most recently used)
	s.order.MoveToFront(entry.element)
	return entry.value, true
}

func (s *memoizedState) set(key string, value any) {
	s.mu.Lock()
	defer s.mu.Unlock()
	// If already present, update in place
	if entry, ok := s.cache[key]; ok {
		entry.value = value
		s.order.MoveToFront(entry.element)
		return
	}
	// Evict oldest if at capacity — O(1) via list.Back()
	if s.maxSize > 0 && len(s.cache) >= s.maxSize {
		back := s.order.Back()
		if back != nil {
			evicted := back.Value.(*cacheEntry)
			delete(s.cache, evicted.key)
			s.order.Remove(back)
		}
	}
	entry := &cacheEntry{value: value, key: key}
	entry.element = s.order.PushFront(entry)
	s.cache[key] = entry
}

// Memoize returns a memoized version of fn with optional configuration.
// The default key function uses fmt.Sprintf on all arguments (see Options.KeyFn
// for limitations). Panics from fn are propagated and NOT cached so the call
// can be retried.
func Memoize(fn func(args ...any) any, opts ...Options) func(args ...any) any {
	opt := Options{}
	if len(opts) > 0 {
		opt = opts[0]
	}

	keyFn := opt.KeyFn
	if keyFn == nil {
		keyFn = defaultKeyFn
	}

	state := &memoizedState{
		cache:   make(map[string]*cacheEntry),
		order:   list.New(),
		maxSize: opt.MaxSize,
		keyFn:   keyFn,
	}

	return func(args ...any) any {
		key := keyFn(args...)
		if cached, ok := state.get(key); ok {
			return cached
		}
		// fn is called outside the lock to avoid holding the mutex during
		// potentially slow computation. This means two goroutines may
		// compute the same key concurrently (benign duplication), but the
		// cache is always consistent because set() is atomic. This trade-off
		// avoids deadlock risk from calling user code under a lock.
		result := fn(args...)
		state.set(key, result)
		return result
	}
}
