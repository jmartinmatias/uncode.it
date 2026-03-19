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
	"time"
)

// ErrAcquireTimeout is returned when Acquire times out waiting for a resource.
var ErrAcquireTimeout = errors.New("pool: acquisition timed out")

// Pool is a generic resource pool.
type Pool[T any] struct {
	res     chan T
	size    int
	timeout time.Duration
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
		p.timeout = time.Duration(timeoutMs[0]) * time.Millisecond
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
	select {
	case p.res <- resource:
	default:
	}
}

// Size returns the number of resources currently available.
func (p *Pool[T]) Size() int { return len(p.res) }

// Capacity returns the total pool capacity (fixed at construction).
func (p *Pool[T]) Capacity() int { return p.size }
