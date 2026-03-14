package fallback

import "errors"

// Fallback tries each function in order with the same input.
// Returns the first successful result. If all fail, returns the last error.
// If no functions are provided, panics with TypeError.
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
// Functions may panic — panics are treated as failures and the next fn is tried.
// If all functions panic, the last panic value is re-panicked. This is
// intentional: there is no error return in the any-typed signature, and
// silently returning nil would hide failures. Callers that need to handle
// all-panic scenarios should wrap the returned function in a recover block
// or use the generic Fallback variant which returns errors instead.
func FallbackAny(fns ...func(any) any) func(any) any {
	return func(input any) (result any) {
		if len(fns) == 0 {
			panic(errors.New("TypeError: fallback requires at least one function"))
		}
		var lastPanic any
		for _, fn := range fns {
			func() {
				defer func() {
					if r := recover(); r != nil {
						lastPanic = r
						result = nil
					}
				}()
				result = fn(input)
				lastPanic = nil
			}()
			if lastPanic == nil {
				return
			}
		}
		panic(lastPanic)
	}
}
