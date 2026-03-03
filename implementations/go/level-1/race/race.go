package race

import "errors"

// result holds the outcome of a race contestant.
type result[T any] struct {
	val T
	err error
}

// Race runs all functions concurrently with the same input.
// Returns the result of whichever function completes first.
// If no functions are provided, returns a TypeError.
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

// RaceSettled runs all functions concurrently and returns the first successful result.
// If all fail, it returns the last error.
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
