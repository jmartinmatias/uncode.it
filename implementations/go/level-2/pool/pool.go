// Package pool provides a generic resource pool with optional acquisition timeout.
// Resources are pre-created at construction.  Acquire blocks until a resource is
// available or the timeout elapses.  Release returns a resource for reuse.
//
// Limitations:
//   - The pool has a fixed capacity set at construction. Releasing more resources
//     than were acquired (or releasing resources that were not acquired from this
//     pool) is a programming error and is silently dropped to prevent overfilling
//     the internal channel.
//   - There is no health-check or eviction mechanism for stale resources.
package pool

import (
	"errors"
	"time"
)

// ErrAcquireTimeout is returned when Acquire times out waiting for a resource.
var ErrAcquireTimeout = errors.New("pool acquisition timed out")

// Pool is a generic resource pool.
type Pool[T any] struct {
	resources chan T
	create    func() T
	size      int
	timeout   time.Duration
}

// NewPool creates a Pool of the given size, pre-populating it with resources
// produced by create.  An optional timeoutMs argument sets the Acquire timeout;
// zero (or omitted) means block indefinitely.
func NewPool[T any](create func() T, size int, timeoutMs ...int) *Pool[T] {
	p := &Pool[T]{
		resources: make(chan T, size),
		create:    create,
		size:      size,
	}
	if len(timeoutMs) > 0 && timeoutMs[0] > 0 {
		p.timeout = time.Duration(timeoutMs[0]) * time.Millisecond
	}
	for i := 0; i < size; i++ {
		p.resources <- create()
	}
	return p
}

// Acquire obtains a resource from the pool.  Blocks until one is available.
// Returns ErrAcquireTimeout if a timeout was configured and it elapses.
func (p *Pool[T]) Acquire() (T, error) {
	if p.timeout > 0 {
		select {
		case r := <-p.resources:
			return r, nil
		case <-time.After(p.timeout):
			var zero T
			return zero, ErrAcquireTimeout
		}
	}
	return <-p.resources, nil
}

// Release returns a resource to the pool for reuse.
// If the pool is already at capacity the resource is silently dropped to
// prevent blocking or overfilling the internal channel.
func (p *Pool[T]) Release(resource T) {
	select {
	case p.resources <- resource:
	default:
		// Pool is full — drop the resource to prevent blocking / overfill.
	}
}

// Size returns the number of resources currently available in the pool.
func (p *Pool[T]) Size() int {
	return len(p.resources)
}

// Capacity returns the total capacity of the pool (fixed at construction).
func (p *Pool[T]) Capacity() int {
	return p.size
}
