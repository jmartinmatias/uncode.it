// Package pool provides a generic, thread-safe resource pool with optional
// acquisition timeout and context support.
//
// Resources are pre-created at construction. Acquire blocks until a resource
// is available, the timeout elapses, or the context is cancelled. Release
// returns a resource for reuse.
package pool

import (
	"context"
	"errors"
	"math"
	"reflect"
	"sync"
	"time"
)

// ErrAcquireTimeout is returned when Acquire times out waiting for a resource.
var ErrAcquireTimeout = errors.New("pool: acquisition timed out")

// Pool is a generic resource pool.
type Pool[T any] struct {
	res     chan T
	size    int
	timeout time.Duration

	// What is handed out. A resource can only be given back once per time it was taken:
	// until 24 Nov 2026 releasing one twice put it in the pool twice, so two holders got
	// the same resource and another one was lost.
	mu   sync.Mutex
	out  int
	held map[any]int
}

// NewPool creates a Pool of the given size, pre-populating it with resources
// produced by create. An optional timeoutMs sets the Acquire timeout; zero or
// omitted means block indefinitely.
func NewPool[T any](create func() T, size int, timeoutMs ...int) *Pool[T] {
	if size <= 0 {
		size = 1
	}
	p := &Pool[T]{
		res:  make(chan T, size),
		size: size,
	}
	if len(timeoutMs) > 0 && timeoutMs[0] > 0 {
		p.timeout = millis(timeoutMs[0])
	}
	for i := 0; i < size; i++ {
		p.res <- create()
	}
	return p
}

// Acquire obtains a resource from the pool. Blocks until one is available or
// the configured timeout elapses (returning ErrAcquireTimeout).
func (p *Pool[T]) Acquire() (T, error) {
	return p.AcquireContext(context.Background())
}

// AcquireContext obtains a resource, respecting the provided context and the
// configured timeout (whichever fires first).
func (p *Pool[T]) AcquireContext(ctx context.Context) (T, error) {
	if p.timeout > 0 {
		var cancel context.CancelFunc
		ctx, cancel = context.WithTimeout(ctx, p.timeout)
		defer cancel()
	}

	select {
	case r := <-p.res:
		p.mu.Lock()
		p.out++
		if key, ok := keyOf(r); ok {
			if p.held == nil {
				p.held = map[any]int{}
			}
			p.held[key]++
		}
		p.mu.Unlock()
		return r, nil
	case <-ctx.Done():
		var zero T
		if p.timeout > 0 {
			return zero, ErrAcquireTimeout
		}
		return zero, ctx.Err()
	}
}

// Release returns a resource to the pool. If the pool is already full the
// resource is silently dropped.
func (p *Pool[T]) Release(resource T) {
	p.mu.Lock()
	if p.out == 0 {
		p.mu.Unlock()
		return // nothing is out: an extra release cannot make the pool grow
	}
	if key, ok := keyOf(resource); ok {
		if p.held[key] == 0 {
			p.mu.Unlock()
			return // not handed out, or already given back
		}
		p.held[key]--
		if p.held[key] == 0 {
			delete(p.held, key)
		}
	}
	p.out--
	p.mu.Unlock()
	select {
	case p.res <- resource:
	default:
	}
}

// keyOf gives a value usable to tell resources apart, when the resource's type allows
// comparing (pointers, numbers, text). For other types only the count is checked.
func keyOf[T any](resource T) (key any, ok bool) {
	defer func() {
		if recover() != nil {
			key, ok = nil, false
		}
	}()
	v := any(resource)
	rt := reflect.TypeOf(v)
	if rt == nil || !rt.Comparable() {
		return nil, false
	}
	_ = map[any]int{v: 0} // panics for a comparable type holding something that is not
	return v, true
}

// Size returns the number of resources currently available.
func (p *Pool[T]) Size() int { return len(p.res) }

// Capacity returns the total pool capacity (fixed at construction).
func (p *Pool[T]) Capacity() int { return p.size }

// millis turns ms into a duration. Above about 292 years the multiplication wraps round to a
// negative one, and the limit was dropped. Such a wait is as long as a duration can be.
func millis(ms int) time.Duration {
	if int64(ms) > int64(math.MaxInt64/time.Millisecond) {
		return time.Duration(math.MaxInt64)
	}
	return time.Duration(ms) * time.Millisecond
}
