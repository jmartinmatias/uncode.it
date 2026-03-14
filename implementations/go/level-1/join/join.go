package join

// Join takes a joiner function and returns a function that spreads a slice
// of values as arguments to the joiner. This is the any-typed variant.
func Join(joiner func(args ...any) any) func([]any) any {
	return func(values []any) any {
		return joiner(values...)
	}
}

// JoinTyped is a generic variant that joins a typed slice into a single result
// using a typed joiner function.
func JoinTyped[T, R any](joiner func(items []T) R) func([]T) R {
	return func(values []T) R {
		return joiner(values)
	}
}
