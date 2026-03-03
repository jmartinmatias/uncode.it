package memoize

import (
	"fmt"
	"sync"
)

// Options configures memoization behavior.
type Options struct {
	// MaxSize is the maximum number of cache entries. 0 means unlimited.
	MaxSize int
	// KeyFn generates a cache key from the arguments. If nil, uses fmt.Sprintf.
	KeyFn func(args ...any) string
}

// cacheEntry holds a cached value and eviction order.
type cacheEntry struct {
	value any
	order int
}

// memoizedState holds the cache for a memoized function.
type memoizedState struct {
	mu      sync.Mutex
	cache   map[string]*cacheEntry
	counter int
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
	return entry.value, true
}

func (s *memoizedState) set(key string, value any) {
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.maxSize > 0 && len(s.cache) >= s.maxSize {
		// Evict the oldest entry (lowest order)
		oldestKey := ""
		oldestOrder := int(^uint(0) >> 1) // max int
		for k, e := range s.cache {
			if e.order < oldestOrder {
				oldestOrder = e.order
				oldestKey = k
			}
		}
		if oldestKey != "" {
			delete(s.cache, oldestKey)
		}
	}
	s.counter++
	s.cache[key] = &cacheEntry{value: value, order: s.counter}
}

// Memoize returns a memoized version of fn with optional configuration.
// The default key function uses fmt.Sprintf on all arguments.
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
		maxSize: opt.MaxSize,
		keyFn:   keyFn,
	}

	return func(args ...any) any {
		key := keyFn(args...)
		if cached, ok := state.get(key); ok {
			return cached
		}
		result := fn(args...)
		state.set(key, result)
		return result
	}
}
