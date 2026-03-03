package tap

// Tap executes a side-effect function with the value, then returns the value unchanged.
// The return value of fn is ignored. The original value passes through.
func Tap[T any](fn func(T)) func(T) T {
	return func(x T) T {
		fn(x)
		return x
	}
}
