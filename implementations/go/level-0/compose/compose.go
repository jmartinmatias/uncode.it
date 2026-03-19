// Package compose provides function composition primitives.
package compose

// Compose applies f first, then g to the result (left-to-right).
//
//	toUpper := Compose(strings.TrimSpace, strings.ToUpper)
func Compose[A, B, C any](f func(A) B, g func(B) C) func(A) C {
	return func(x A) C {
		return g(f(x))
	}
}

// ComposeRight applies g first, then f (right-to-left, mathematical convention).
func ComposeRight[A, B, C any](f func(B) C, g func(A) B) func(A) C {
	return func(x A) C {
		return f(g(x))
	}
}

// Compose3 composes three typed functions left-to-right: h(g(f(x))).
func Compose3[A, B, C, D any](f func(A) B, g func(B) C, h func(C) D) func(A) D {
	return func(x A) D {
		return h(g(f(x)))
	}
}

// ComposeAll composes N functions left-to-right.
// With zero functions, returns identity. With one, returns that function.
//
// Uses func(any) any because Go generics cannot express a variadic chain
// of heterogeneous function types. For type-safe composition, use Compose
// or Compose3.
func ComposeAll(fns ...func(any) any) func(any) any {
	if len(fns) == 0 {
		return func(x any) any { return x }
	}
	if len(fns) == 1 {
		return fns[0]
	}
	return func(x any) any {
		r := x
		for _, fn := range fns {
			r = fn(r)
		}
		return r
	}
}
