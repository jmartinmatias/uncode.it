package apply

// Apply calls fn with val and returns the result.
func Apply[A, B any](fn func(A) B, val A) B {
	return fn(val)
}

// ApplyTo returns a function that applies the given value to a provided function.
// applyTo(x)(fn) = fn(x) — useful for applying many functions to one value.
func ApplyTo[A, B any](val A) func(func(A) B) B {
	return func(fn func(A) B) B {
		return fn(val)
	}
}

// ApplyAll calls fn with all values in the vals slice spread as arguments.
// Uses a variadic function signature.
func ApplyAll(fn func(...any) any, vals []any) any {
	return fn(vals...)
}

// ApplyLater returns a thunk: a zero-argument function that, when called, applies fn to val.
func ApplyLater[A, B any](fn func(A) B, val A) func() B {
	return func() B {
		return fn(val)
	}
}
