package trycatch

// TryCatch wraps fn so that if it returns an error, handler is called with
// the error and the original input. The handler's result is returned instead.
func TryCatch[T, R any](fn func(T) (R, error), handler func(error, T) R) func(T) R {
	return func(input T) R {
		result, err := fn(input)
		if err != nil {
			return handler(err, input)
		}
		return result
	}
}

// TryCatchPanic wraps fn, catching any panic. If fn panics, handler is called
// with the recovered value and its result is returned.
func TryCatchPanic[T any](fn func() T, handler func(any) T) (result T) {
	defer func() {
		if r := recover(); r != nil {
			result = handler(r)
		}
	}()
	return fn()
}

// TryCatchAny wraps fn (which may panic) with a handler that receives the
// original input. This is the primary composable form matching the spec.
// fn should panic on error (not return error). handler receives (panicValue, input).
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
