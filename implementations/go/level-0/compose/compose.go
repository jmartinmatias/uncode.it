package compose

// Compose applies f first, then g to the result (left-to-right).
// compose(f, g)(x) = g(f(x))
func Compose[A, B, C any](f func(A) B, g func(B) C) func(A) C {
	return func(x A) C {
		return g(f(x))
	}
}

// ComposeRight applies g first, then f (right-to-left, mathematical convention).
// composeRight(f, g)(x) = f(g(x))
func ComposeRight[A, B, C any](f func(B) C, g func(A) B) func(A) C {
	return func(x A) C {
		return f(g(x))
	}
}

// ComposeAll composes multiple functions left-to-right.
// ComposeAll(f, g, h)(x) = h(g(f(x)))
// With no functions, returns the identity function.
// With one function, returns that function.
func ComposeAll(fns ...func(any) any) func(any) any {
	return func(x any) any {
		result := x
		for _, fn := range fns {
			result = fn(result)
		}
		return result
	}
}
