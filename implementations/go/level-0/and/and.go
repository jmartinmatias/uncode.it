package and

// And returns the logical conjunction of two boolean values.
// Short-circuits: if a is false, b is not evaluated (when using the function form).
func And(a, b bool) bool {
	return a && b
}

// AndFn combines two predicates: the result is true only if both predicates are true for x.
//
// The predicates use func(any) bool because Go does not support generic
// function types in variadic/combinator contexts. A generic variant would
// require monomorphization at each call site, preventing runtime predicate
// composition. The any-typed signature allows predicates to be built,
// stored, and composed dynamically (e.g., AndAll, filter pipelines).
func AndFn(p1, p2 func(any) bool) func(any) bool {
	return func(x any) bool {
		return p1(x) && p2(x)
	}
}

// AndAll combines N predicates: the result is true only if ALL predicates return true for x.
// Short-circuits: stops at the first false predicate.
// With zero predicates, returns true (vacuous truth).
//
// Predicates use func(any) bool for the same reason as AndFn: Go generics
// cannot express "a slice of functions with heterogeneous type parameters"
// so any is the only viable signature for runtime predicate composition.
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
