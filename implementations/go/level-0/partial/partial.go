package partial

// Partial fixes the first N arguments of a variadic function, returning a new function
// that accepts the remaining arguments.
//
// This is the any-typed variant, necessary because Go generics cannot express
// "fix the first N parameters of an arbitrary-arity function." The any-typed
// variadic signature is the only way to support partial application with a
// dynamic number of fixed arguments. For type-safe partial application with
// known arity, use Partial2 or Partial3.
func Partial(fn func(args ...any) any, fixedArgs ...any) func(args ...any) any {
	return func(remainingArgs ...any) any {
		allArgs := make([]any, 0, len(fixedArgs)+len(remainingArgs))
		allArgs = append(allArgs, fixedArgs...)
		allArgs = append(allArgs, remainingArgs...)
		return fn(allArgs...)
	}
}

// Partial2 fixes the first argument of a 2-argument function, returning a
// type-safe unary function. This is the generic typed variant.
func Partial2[A, B, C any](fn func(A, B) C, a A) func(B) C {
	return func(b B) C {
		return fn(a, b)
	}
}

// Partial3 fixes the first argument of a 3-argument function, returning a
// type-safe function that accepts the remaining two arguments.
func Partial3[A, B, C, D any](fn func(A, B, C) D, a A) func(B, C) D {
	return func(b B, c C) D {
		return fn(a, b, c)
	}
}
