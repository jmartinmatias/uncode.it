package race

import (
	"context"
	"errors"
)

// result holds the outcome of a race contestant.
type result[T any] struct {
	val T
	err error
}

// Race runs all functions concurrently with the same input.
// Returns the result of whichever function completes first.
// If no functions are provided, returns a TypeError.
//
// Goroutine lifecycle: losing goroutines are not cancelled because the
// func(any)(T, error) signature does not accept a context.Context.
// The result channel is buffered to len(fns) so losing goroutines never
// block on send and will be garbage-collected once they complete.
// For cancellation support, use RaceWithContext.
func Race[T any](fns ...func(any) (T, error)) func(any) (T, error) {
	return func(input any) (T, error) {
		if len(fns) == 0 {
			var zero T
			return zero, errors.New("TypeError: race requires at least one function")
		}

		ch := make(chan result[T], len(fns))

		for _, fn := range fns {
			fn := fn
			go func() {
				val, err := fn(input)
				ch <- result[T]{val, err}
			}()
		}

		r := <-ch
		return r.val, r.err
	}
}

// RaceWithContext runs all functions concurrently and returns the first result.
// Losing goroutines receive cancellation via the context, preventing goroutine leaks
// when contestants respect ctx.Done().
func RaceWithContext[T any](fns ...func(ctx context.Context, input any) (T, error)) func(context.Context, any) (T, error) {
	return func(parent context.Context, input any) (T, error) {
		if len(fns) == 0 {
			var zero T
			return zero, errors.New("TypeError: race requires at least one function")
		}

		ctx, cancel := context.WithCancel(parent)
		defer cancel() // cancel losing goroutines when the winner returns

		ch := make(chan result[T], len(fns))

		for _, fn := range fns {
			fn := fn
			go func() {
				val, err := fn(ctx, input)
				ch <- result[T]{val, err}
			}()
		}

		r := <-ch
		return r.val, r.err
	}
}

// RaceSettled runs all functions concurrently and returns the first successful result.
// If all fail, it returns the last error.
//
// Goroutine lifecycle: all goroutines run to completion since every result must
// be inspected. The buffered channel ensures no goroutine blocks on send.
func RaceSettled[T any](fns ...func(any) (T, error)) func(any) (T, error) {
	return func(input any) (T, error) {
		if len(fns) == 0 {
			var zero T
			return zero, errors.New("TypeError: raceSettled requires at least one function")
		}

		type settledResult struct {
			val T
			err error
		}

		ch := make(chan settledResult, len(fns))

		for _, fn := range fns {
			fn := fn
			go func() {
				val, err := fn(input)
				ch <- settledResult{val, err}
			}()
		}

		var lastErr error
		for i := 0; i < len(fns); i++ {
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
