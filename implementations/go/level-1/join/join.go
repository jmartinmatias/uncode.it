package join

// Join takes a joiner function and returns a function that spreads a slice
// of values as arguments to the joiner.
func Join(joiner func(args ...any) any) func([]any) any {
	return func(values []any) any {
		return joiner(values...)
	}
}
