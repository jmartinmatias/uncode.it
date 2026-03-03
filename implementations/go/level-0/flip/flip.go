package flip

// Flip reverses the argument order of a two-argument function.
// flip(fn)(b, a) = fn(a, b)
func Flip[A, B, C any](fn func(A, B) C) func(B, A) C {
	return func(b B, a A) C {
		return fn(a, b)
	}
}
