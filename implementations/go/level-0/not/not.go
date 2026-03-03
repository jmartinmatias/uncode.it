package not

// Not returns the logical negation of a boolean value.
func Not(val bool) bool {
	return !val
}

// NotFn wraps a predicate to invert its result.
// notFn(pred)(x) ≡ not(pred(x))
func NotFn(pred func(any) bool) func(any) bool {
	return func(x any) bool {
		return !pred(x)
	}
}
