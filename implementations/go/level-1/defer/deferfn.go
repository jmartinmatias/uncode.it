package deferfn

import (
	"context"
	"errors"
	"time"
)

// ErrCancelled is returned when a deferred execution is cancelled before it runs.
var ErrCancelled = errors.New("deferred execution cancelled")

// result holds the outcome of a deferred function.
type result[T any] struct {
	val T
	err error
}

// Deferred represents a scheduled function execution.
type Deferred[T any] struct {
	promise chan result[T]
	cancel  context.CancelFunc
}

// Defer schedules fn to run after delayMs milliseconds (default: 0).
// Returns a Deferred that can be awaited or cancelled.
func Defer[T any](fn func() T, delayMs ...int) *Deferred[T] {
	ctx, cancel := context.WithCancel(context.Background())
	d := &Deferred[T]{
		promise: make(chan result[T], 1),
		cancel:  cancel,
	}

	delay := 0
	if len(delayMs) > 0 {
		delay = delayMs[0]
	}

	go func() {
		timer := time.NewTimer(time.Duration(delay) * time.Millisecond)
		defer timer.Stop()

		select {
		case <-ctx.Done():
			var zero T
			d.promise <- result[T]{zero, ErrCancelled}
		case <-timer.C:
			func() {
				defer func() {
					if r := recover(); r != nil {
						var zero T
						if err, ok := r.(error); ok {
							d.promise <- result[T]{zero, err}
						} else {
							d.promise <- result[T]{zero, errors.New("panic in deferred function")}
						}
					}
				}()
				val := fn()
				d.promise <- result[T]{val, nil}
			}()
		}
	}()

	return d
}

// Await blocks until the deferred function completes and returns its result.
//
// Multiple Await calls: the result is re-sent to the buffered channel after
// reading so that subsequent Await calls return the same value rather than
// blocking forever. However, concurrent Await calls from multiple goroutines
// may race: one goroutine reads while the other blocks until the value is
// re-sent. For concurrent fan-out, copy the result into a shared variable
// protected by sync.Once.
func (d *Deferred[T]) Await() (T, error) {
	r := <-d.promise
	// Put it back so multiple Await calls work (or at least don't block)
	d.promise <- r
	return r.val, r.err
}

// Cancel prevents the deferred function from running if it hasn't yet.
// If it has already run, Cancel is a no-op.
func (d *Deferred[T]) Cancel() {
	d.cancel()
}
