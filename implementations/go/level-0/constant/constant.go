package constant

// Constant creates a function that always returns the given value, ignoring its input.
// constant(x)() → x
// constant(x)(y) → x (ignores y)
func Constant[T any](val T) func(any) T {
	return func(_ any) T {
		return val
	}
}
