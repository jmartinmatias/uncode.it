package curry

// Curry2 transforms a 2-argument function into a curried form.
// Returns a function that takes A and returns a function that takes B and returns C.
func Curry2[A, B, C any](fn func(A, B) C) func(A) func(B) C {
	return func(a A) func(B) C {
		return func(b B) C {
			return fn(a, b)
		}
	}
}

// Curry3 transforms a 3-argument function into a curried form.
func Curry3[A, B, C, D any](fn func(A, B, C) D) func(A) func(B) func(C) D {
	return func(a A) func(B) func(C) D {
		return func(b B) func(C) D {
			return func(c C) D {
				return fn(a, b, c)
			}
		}
	}
}

// Curry4 transforms a 4-argument function into a curried form.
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

// CurryVariadic provides a general curry for variadic functions.
// The arity parameter determines how many args to collect before calling.
// Returns a function that can be called one-at-a-time or in partial groups.
func CurryVariadic(fn func(...any) any, arity int) func(...any) any {
	var accumulate func(collected []any) func(...any) any
	accumulate = func(collected []any) func(...any) any {
		return func(args ...any) any {
			newCollected := make([]any, len(collected)+len(args))
			copy(newCollected, collected)
			copy(newCollected[len(collected):], args)

			if len(newCollected) >= arity {
				return fn(newCollected[:arity]...)
			}
			return accumulate(newCollected)
		}
	}
	return accumulate(nil)
}
