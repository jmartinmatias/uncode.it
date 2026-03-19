// Package curry provides currying primitives that transform multi-argument
// functions into chains of single-argument functions.
package curry

// Curry2 transforms a 2-argument function into curried form: f(a)(b).
//
//	add := Curry2(func(a, b int) int { return a + b })
//	inc := add(1)
//	inc(5) // 6
func Curry2[A, B, C any](fn func(A, B) C) func(A) func(B) C {
	return func(a A) func(B) C {
		return func(b B) C {
			return fn(a, b)
		}
	}
}

// Curry3 transforms a 3-argument function into curried form: f(a)(b)(c).
func Curry3[A, B, C, D any](fn func(A, B, C) D) func(A) func(B) func(C) D {
	return func(a A) func(B) func(C) D {
		return func(b B) func(C) D {
			return func(c C) D {
				return fn(a, b, c)
			}
		}
	}
}

// Curry4 transforms a 4-argument function into curried form: f(a)(b)(c)(d).
func Curry4[A, B, C, D, E any](fn func(A, B, C, D) E) func(A) func(B) func(C) func(D) E {
	return func(a A) func(B) func(C) func(D) E {
		return func(b B) func(C) func(D) E {
			return func(c C) func(D) E {
				return func(d D) E {
					return fn(a, b, c, d)
				}
			}
		}
	}
}

// CurryVariadic provides general currying for variadic functions.
// The arity parameter specifies how many args to collect before invoking fn.
// Supports partial application at each step: f(a, b)(c) == f(a)(b)(c).
func CurryVariadic(fn func(...any) any, arity int) func(...any) any {
	if arity <= 0 {
		return func(...any) any { return fn() }
	}
	var acc func(collected []any) func(...any) any
	acc = func(collected []any) func(...any) any {
		return func(args ...any) any {
			all := append(collected[:len(collected):len(collected)], args...)
			if len(all) >= arity {
				return fn(all[:arity]...)
			}
			return acc(all)
		}
	}
	return acc(nil)
}
