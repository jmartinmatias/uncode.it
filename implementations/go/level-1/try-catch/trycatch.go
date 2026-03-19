// Package trycatch provides structured error capture and recovery.
// It wraps a function so that failures are caught and transformed
// rather than propagated.
package trycatch

// TryCatch wraps fn so that if it returns an error, handler is called with
// the error and the original input. The handler's result is returned instead.
//
//	safe := TryCatch(riskyParse, func(err error, input string) int {
//	    return 0 // default on failure
//	})
func TryCatch[T, R any](fn func(T) (R, error), handler func(error, T) R) func(T) R {
	return func(input T) R {
		result, err := fn(input)
		if err != nil {
			return handler(err, input)
		}
		return result
	}
}

// TryCatchPanic wraps fn, catching any panic and passing the recovered value
// to handler. If fn does not panic, its result is returned normally.
func TryCatchPanic[T any](fn func() T, handler func(any) T) (result T) {
	defer func() {
		if r := recover(); r != nil {
			result = handler(r)
		}
	}()
	return fn()
}

// TryCatchAny wraps fn (which may panic) with a handler that also receives
// the original input. This is the composable form matching the spec:
// tryCatch(fn, handler) returns a plain function, pipeable.
func TryCatchAny[T, R any](fn func(T) R, handler func(any, T) R) func(T) R {
	return func(input T) (result R) {
		defer func() {
			if r := recover(); r != nil {
				result = handler(r, input)
			}
		}()
		return fn(input)
	}
}

// TryCatchErr is like TryCatch but the handler returns (R, error), allowing
// the handler to propagate a different error if recovery is not possible.
func TryCatchErr[T, R any](fn func(T) (R, error), handler func(error, T) (R, error)) func(T) (R, error) {
	return func(input T) (R, error) {
		result, err := fn(input)
		if err != nil {
			return handler(err, input)
		}
		return result, nil
	}
}
