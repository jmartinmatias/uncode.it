// Package apply provides function application primitives.
package apply

// Apply calls fn with val and returns the result.
//
//	result := Apply(double, 5) // 10
func Apply[A, B any](fn func(A) B, val A) B {
	return fn(val)
}

// ApplyTo returns a function that applies a given value to any function.
// Useful for applying many functions to a single value.
//
//	applyFive := ApplyTo[int, string](5)
//	result := applyFive(strconv.Itoa) // "5"
func ApplyTo[A, B any](val A) func(func(A) B) B {
	return func(fn func(A) B) B {
		return fn(val)
	}
}

// ApplyAll calls fn with all values spread as arguments.
//
// Uses func(...any) any because Go generics cannot express a function
// with an arbitrary number of type-safe parameters.
func ApplyAll(fn func(...any) any, vals []any) any {
	return fn(vals...)
}

// ApplyLater returns a thunk that defers the application of fn to val.
//
//	later := ApplyLater(double, 5)
//	result := later() // 10
func ApplyLater[A, B any](fn func(A) B, val A) func() B {
	return func() B {
		return fn(val)
	}
}
