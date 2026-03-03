package and

// And returns the logical conjunction of two boolean values.
// Short-circuits: if a is false, b is not evaluated (when using the function form).
func And(a, b bool) bool {
	return a && b
}

// AndFn combines two predicates: the result is true only if both predicates are true for x.
func AndFn(p1, p2 func(any) bool) func(any) bool {
	return func(x any) bool {
		return p1(x) && p2(x)
	}
}

// AndAll combines N predicates: the result is true only if ALL predicates return true for x.
// Short-circuits: stops at the first false predicate.
// With zero predicates, returns true (vacuous truth).
func AndAll(preds ...func(any) bool) func(any) bool {
	return func(x any) bool {
		for _, p := range preds {
			if !p(x) {
				return false
			}
		}
		return true
	}
}
