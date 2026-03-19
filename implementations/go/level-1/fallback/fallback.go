// Package fallback tries a sequence of functions in order, returning the
// first successful result. Unlike retry (same function), fallback tries
// different functions.
package fallback

import "errors"

// Fallback tries each function in order with the same input.
// Returns the first successful result. If all fail, returns the last error
// wrapped for context.
// Returns a TypeError if no functions are provided.
func Fallback[T any](fns ...func(any) (T, error)) func(any) (T, error) {
	return func(input any) (T, error) {
		if len(fns) == 0 {
			var zero T
			return zero, errors.New("TypeError: fallback requires at least one function")
		}
		var lastErr error
		for _, fn := range fns {
			result, err := fn(input)
			if err == nil {
				return result, nil
			}
			lastErr = err
		}
		var zero T
		return zero, lastErr
	}
}

// FallbackAny tries each function in order with the same input.
// Functions may panic; panics are treated as failures and the next fn is tried.
// If all functions panic, the last panic value is re-panicked.
func FallbackAny(fns ...func(any) any) func(any) any {
	return func(input any) (result any) {
		if len(fns) == 0 {
			panic(errors.New("TypeError: fallback requires at least one function"))
		}
		var lastPanic any
		for _, fn := range fns {
			ok := func() (success bool) {
				defer func() {
					if r := recover(); r != nil {
						lastPanic = r
						success = false
					}
				}()
				result = fn(input)
				return true
			}()
			if ok {
				return result
			}
		}
		panic(lastPanic)
	}
}
