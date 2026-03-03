package split

// Split applies two functions to the same input and returns both results.
func Split[T, A, B any](fn1 func(T) A, fn2 func(T) B) func(T) (A, B) {
	return func(input T) (A, B) {
		return fn1(input), fn2(input)
	}
}

// SplitAll applies all functions to the same input and returns all results in order.
// Uses func(any) any for variadic generics compatibility.
func SplitAll(fns ...func(any) any) func(any) []any {
	return func(input any) []any {
		results := make([]any, len(fns))
		for i, fn := range fns {
			results[i] = fn(input)
		}
		return results
	}
}
