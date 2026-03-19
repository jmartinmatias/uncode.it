// Package partial provides partial application primitives that fix some
// arguments of a function and return a new function accepting the rest.
package partial

// Partial fixes the first N arguments of a variadic function.
//
//	add5 := Partial(add, 5)
//	add5(3) // 8
//
// Uses func(...any) any because Go generics cannot express "fix the
// first N parameters of an arbitrary-arity function."
func Partial(fn func(args ...any) any, fixed ...any) func(args ...any) any {
	return func(rest ...any) any {
		all := make([]any, 0, len(fixed)+len(rest))
		all = append(all, fixed...)
		all = append(all, rest...)
		return fn(all...)
	}
}

// Partial2 fixes the first argument of a 2-argument function with full type safety.
//
//	inc := Partial2(add, 1)
//	inc(5) // 6
func Partial2[A, B, C any](fn func(A, B) C, a A) func(B) C {
	return func(b B) C {
		return fn(a, b)
	}
}

// Partial3 fixes the first argument of a 3-argument function with full type safety.
func Partial3[A, B, C, D any](fn func(A, B, C) D, a A) func(B, C) D {
	return func(b B, c C) D {
		return fn(a, b, c)
	}
}

// Partial3of2 fixes the first two arguments of a 3-argument function.
func Partial3of2[A, B, C, D any](fn func(A, B, C) D, a A, b B) func(C) D {
	return func(c C) D {
		return fn(a, b, c)
	}
}
