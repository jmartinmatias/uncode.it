package tap

// Tap calls fn for its side effect and returns the original value unchanged.
func Tap[T any](fn func(T)) func(T) T {
	return func(value T) T {
		fn(value)
		return value
	}
}

// TapAsync calls fn for its side effect (which may return an error)
// and returns the original value along with any error from fn.
func TapAsync[T any](fn func(T) error) func(T) (T, error) {
	return func(value T) (T, error) {
		err := fn(value)
		return value, err
	}
}
