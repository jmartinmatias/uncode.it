// Package deferfn schedules a function for later execution with
// cancellation support.
package deferfn

import (
	"context"
	"errors"
	"fmt"
	"math"
	"sync"
	"time"
)

// ErrCancelled is returned when a deferred execution is cancelled before it runs.
var ErrCancelled = errors.New("deferred execution cancelled")

type outcome[T any] struct {
	val T
	err error
}

// Deferred represents a scheduled function execution.
type Deferred[T any] struct {
	ch     chan outcome[T]
	cancel context.CancelFunc
	once   sync.Once
	result outcome[T]
}

// Defer schedules fn to run after delayMs milliseconds (default: 0).
// Returns a Deferred that can be awaited or cancelled.
//
// Rules proved in Lean (defer section of proofs/lean/Uncode/Level1.lean): not cancelled, fn
// runs exactly once, never before the delay; cancelled in time, it never runs and Await
// returns ErrCancelled at once; a cancel after it ran changes nothing.
func Defer[T any](fn func() T, delayMs ...int) *Deferred[T] {
	ctx, cancel := context.WithCancel(context.Background())
	d := &Deferred[T]{
		ch:     make(chan outcome[T], 1),
		cancel: cancel,
	}

	delay := time.Duration(0)
	if len(delayMs) > 0 && delayMs[0] > 0 {
		// Above about 292 years the multiplication wraps round to a negative wait, which
		// would run fn at once. Such a delay waits as long as a timer can.
		if int64(delayMs[0]) > int64(math.MaxInt64/time.Millisecond) {
			delay = time.Duration(math.MaxInt64)
		} else {
			delay = time.Duration(delayMs[0]) * time.Millisecond
		}
	}

	timer := time.NewTimer(delay) // here and not in the goroutine: the delay counts from the call
	go func() {
		defer timer.Stop()

		select {
		case <-ctx.Done():
		case <-timer.C:
		}
		// A select with both ready picks one at random, so a call cancelled in time could still
		// run (one in two, with a delay of 0). The cancel is asked for on its own.
		if ctx.Err() != nil {
			var zero T
			d.ch <- outcome[T]{zero, ErrCancelled}
			return
		}
		d.ch <- runSafe(fn)
	}()

	return d
}

// Await blocks until the deferred function completes and returns its result.
// Safe for multiple calls: all return the same value.
func (d *Deferred[T]) Await() (T, error) {
	d.once.Do(func() {
		d.result = <-d.ch
	})
	return d.result.val, d.result.err
}

// Cancel prevents the deferred function from running if it hasn't yet.
// If it has already run, Cancel is a no-op.
func (d *Deferred[T]) Cancel() {
	d.cancel()
}

func runSafe[T any](fn func() T) (r outcome[T]) {
	defer func() {
		if p := recover(); p != nil {
			var zero T
			switch v := p.(type) {
			case error:
				r = outcome[T]{zero, fmt.Errorf("panic in deferred function: %w", v)}
			default:
				r = outcome[T]{zero, fmt.Errorf("panic in deferred function: %v", v)}
			}
		}
	}()
	val := fn()
	return outcome[T]{val, nil}
}
