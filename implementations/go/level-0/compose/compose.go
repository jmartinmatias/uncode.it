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
//
// ComposeAll uses func(any) any because Go generics cannot express a
// variadic chain of functions where each output type flows into the next
// input type. The any-typed signature is the only way to compose an
// arbitrary number of functions at runtime. For type-safe 2- or 3-function
// composition, use Compose or ComposeRight with concrete type parameters.
func ComposeAll(fns ...func(any) any) func(any) any {
	return func(x any) any {
		result := x
		for _, fn := range fns {
			result = fn(result)
		}
		return result
	}
}
