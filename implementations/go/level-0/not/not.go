package not

// Not returns the logical negation of a boolean value.
func Not(val bool) bool {
	return !val
}

// NotFn wraps a predicate to invert its result.
// notFn(pred)(x) = not(pred(x))
//
// The predicate uses func(any) bool because Go generics cannot express
// higher-order generic function combinators. The any-typed signature
// allows NotFn to compose with AndFn, OrFn, and filter pipelines.
func NotFn(pred func(any) bool) func(any) bool {
	return func(x any) bool {
		return !pred(x)
	}
}
