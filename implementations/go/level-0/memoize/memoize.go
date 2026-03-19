// Package memoize caches the results of a pure function so that repeated
// calls with the same arguments return the cached value.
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

	// KeyFn generates a cache key from arguments. Defaults to fmt.Sprintf("%v", args).
	//
	// The default has limitations: distinct pointer values may collide,
	// and map iteration order may produce unstable keys.
	// Provide a custom KeyFn for deterministic, collision-free caching.
	KeyFn func(args ...any) string
}

// state holds the internal cache for a memoized function.
type state struct {
	mu      sync.Mutex
	cache   map[string]*list.Element
	order   *list.List // front = most recent, back = least recent
	maxSize int
	keyFn   func(args ...any) string
}

type entry struct {
	key   string
	value any
}

func defaultKeyFn(args ...any) string {
	return fmt.Sprintf("%v", args)
}

func (s *state) get(key string) (any, bool) {
	s.mu.Lock()
	defer s.mu.Unlock()
	el, ok := s.cache[key]
	if !ok {
		return nil, false
	}
	s.order.MoveToFront(el)
	return el.Value.(*entry).value, true
}

func (s *state) set(key string, value any) {
	s.mu.Lock()
	defer s.mu.Unlock()

	if el, ok := s.cache[key]; ok {
		el.Value.(*entry).value = value
		s.order.MoveToFront(el)
		return
	}

	// Evict LRU entry if at capacity.
	if s.maxSize > 0 && s.order.Len() >= s.maxSize {
		if back := s.order.Back(); back != nil {
			delete(s.cache, back.Value.(*entry).key)
			s.order.Remove(back)
		}
	}

	e := &entry{key: key, value: value}
	el := s.order.PushFront(e)
	s.cache[key] = el
}

// Memoize returns a memoized version of fn.
//
// The function is called outside the lock to avoid holding the mutex during
// potentially slow computation. Panics from fn propagate and are NOT cached,
// so the call can be retried.
func Memoize(fn func(args ...any) any, opts ...Options) func(args ...any) any {
	var opt Options
	if len(opts) > 0 {
		opt = opts[0]
	}

	keyFn := opt.KeyFn
	if keyFn == nil {
		keyFn = defaultKeyFn
	}

	s := &state{
		cache:   make(map[string]*list.Element),
		order:   list.New(),
		maxSize: opt.MaxSize,
		keyFn:   keyFn,
	}

	return func(args ...any) any {
		key := keyFn(args...)
		if v, ok := s.get(key); ok {
			return v
		}
		result := fn(args...)
		s.set(key, result)
		return result
	}
}
