// Package race runs multiple functions concurrently; the first to complete wins.
package race

import (
	"context"
	"errors"
	"fmt"
)

type result[T any] struct {
	val T
	err error
}

// Race runs all functions concurrently with the same input.
// Returns the result of whichever function completes first.
// If the first to settle is an error, Race returns that error.
// Returns a TypeError if no functions are provided.
// A function that panics finishes with an error, also when the race is long over.
//
// Losing goroutines are not cancelled; the result channel is buffered
// so they never block on send. For cancellation, use RaceWithContext.
func Race[T any](fns ...func(any) (T, error)) func(any) (T, error) {
	return func(input any) (T, error) {
		if len(fns) == 0 {
			var zero T
			return zero, errors.New("TypeError: race requires at least one function")
		}

		ch := make(chan result[T], len(fns))
		for _, fn := range fns {
			go func(f func(any) (T, error)) {
				v, err := runSafe(func() (T, error) { return f(input) })
				ch <- result[T]{v, err}
			}(fn)
		}

		r := <-ch
		return r.val, r.err
	}
}

// RaceWithContext runs all functions concurrently and cancels losing goroutines
// via context when the winner returns.
func RaceWithContext[T any](fns ...func(ctx context.Context, input any) (T, error)) func(context.Context, any) (T, error) {
	return func(parent context.Context, input any) (T, error) {
		if len(fns) == 0 {
			var zero T
			return zero, errors.New("TypeError: race requires at least one function")
		}

		ctx, cancel := context.WithCancel(parent)
		defer cancel()

		ch := make(chan result[T], len(fns))
		for _, fn := range fns {
			go func(f func(context.Context, any) (T, error)) {
				v, err := runSafe(func() (T, error) { return f(ctx, input) })
				ch <- result[T]{v, err}
			}(fn)
		}

		r := <-ch
		return r.val, r.err
	}
}

// RaceSettled runs all functions concurrently and returns the first
// successful result. If all fail, returns the last error to arrive, as it is.
func RaceSettled[T any](fns ...func(any) (T, error)) func(any) (T, error) {
	return func(input any) (T, error) {
		if len(fns) == 0 {
			var zero T
			return zero, errors.New("TypeError: raceSettled requires at least one function")
		}

		ch := make(chan result[T], len(fns))
		for _, fn := range fns {
			go func(f func(any) (T, error)) {
				v, err := runSafe(func() (T, error) { return f(input) })
				ch <- result[T]{v, err}
			}(fn)
		}

		var lastErr error
		for range len(fns) {
			r := <-ch
			if r.err == nil {
				return r.val, nil
			}
			lastErr = r.err
		}

		var zero T
		return zero, lastErr
	}
}

// runSafe calls f. A panic in it becomes f's error: f runs on a goroutine of its own, where nobody
// could recover it, so it ended the whole program, also when the race was long over.
func runSafe[T any](f func() (T, error)) (v T, err error) {
	defer func() {
		if p := recover(); p != nil {
			var zero T
			v = zero
			if e, ok := p.(error); ok {
				err = fmt.Errorf("panic in raced function: %w", e)
			} else {
				err = fmt.Errorf("panic in raced function: %v", p)
			}
		}
	}()
	return f()
}
