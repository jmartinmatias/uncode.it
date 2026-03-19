// Package not provides logical negation for values and predicates.
package not

// Predicate tests a value and returns true or false.
type Predicate = func(any) bool

// Not returns the logical negation of a boolean value.
func Not(val bool) bool {
	return !val
}

// NotFn wraps a predicate to invert its result.
//
//	isOdd := NotFn(isEven)
//
// Composes naturally with AndFn, OrFn, and filter pipelines.
func NotFn(pred Predicate) Predicate {
	return func(x any) bool {
		return !pred(x)
	}
}

// NotTyped wraps a typed predicate to invert its result.
//
//	isOdd := NotTyped(func(n int) bool { return n%2 == 0 })
func NotTyped[T any](pred func(T) bool) func(T) bool {
	return func(x T) bool {
		return !pred(x)
	}
}
