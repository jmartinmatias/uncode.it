// Package split provides the fan-out primitive: send one input to multiple
// functions, collecting all results. The inverse of join.
package split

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
