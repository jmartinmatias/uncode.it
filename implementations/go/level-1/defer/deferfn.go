// Package deferfn schedules a function for later execution with
// cancellation support.
package deferfn

import (
	"context"
	"errors"
	"fmt"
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
func Defer[T any](fn func() T, delayMs ...int) *Deferred[T] {
	ctx, cancel := context.WithCancel(context.Background())
	d := &Deferred[T]{
		ch:     make(chan outcome[T], 1),
		cancel: cancel,
	}

	delay := time.Duration(0)
	if len(delayMs) > 0 && delayMs[0] > 0 {
		delay = time.Duration(delayMs[0]) * time.Millisecond
	}

	go func() {
		timer := time.NewTimer(delay)
		defer timer.Stop()

		select {
		case <-ctx.Done():
			var zero T
			d.ch <- outcome[T]{zero, ErrCancelled}
		case <-timer.C:
			d.ch <- runSafe(fn)
		}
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
