// Package split provides the fan-out primitive: send one input to multiple
// functions, collecting all results. The inverse of join.
package split

import "sync"

// Split applies two functions to the same input and returns both results.
func Split[T, A, B any](fn1 func(T) A, fn2 func(T) B) func(T) (A, B) {
	return func(input T) (A, B) {
		return fn1(input), fn2(input)
	}
}

// Split3 applies three functions to the same input and returns all results.
func Split3[T, A, B, C any](fn1 func(T) A, fn2 func(T) B, fn3 func(T) C) func(T) (A, B, C) {
	return func(input T) (A, B, C) {
		return fn1(input), fn2(input), fn3(input)
	}
}

// SplitAll applies all functions to the same input and returns results in order.
// Uses func(any) any for variadic generics compatibility.
// Returns an empty slice if no functions are provided.
func SplitAll(fns ...func(any) any) func(any) []any {
	return func(input any) []any {
		out := make([]any, len(fns))
		for i, fn := range fns {
			out[i] = fn(input)
		}
		return out
	}
}

// SplitErr applies all functions to the same input, one after the other, and returns the
// results in order. It stops at the first function that fails and returns its error: the
// functions after it are not run.
func SplitErr[T, R any](fns ...func(T) (R, error)) func(T) ([]R, error) {
	return func(input T) ([]R, error) {
		out := make([]R, 0, len(fns))
		for _, fn := range fns {
			v, err := fn(input)
			if err != nil {
				return nil, err
			}
			out = append(out, v)
		}
		return out, nil
	}
}

// SplitConcurrent runs all functions at once with the same input and waits for all of them.
// The results are in the order of the functions, not the order they finished in. If any
// function fails, the error of the first one by position comes out and there are no results.
func SplitConcurrent[T, R any](fns ...func(T) (R, error)) func(T) ([]R, error) {
	return func(input T) ([]R, error) {
		out := make([]R, len(fns))
		errs := make([]error, len(fns))
		var wg sync.WaitGroup
		for i, fn := range fns {
			wg.Add(1)
			go func(i int, fn func(T) (R, error)) {
				defer wg.Done()
				out[i], errs[i] = fn(input)
			}(i, fn)
		}
		wg.Wait()
		for _, err := range errs {
			if err != nil {
				return nil, err
			}
		}
		return out, nil
	}
}

