package or

// Or returns the logical disjunction of two boolean values.
// Short-circuits: if a is true, b is not evaluated.
func Or(a, b bool) bool {
	return a || b
}

// OrFn combines two predicates: the result is true if at least one predicate is true for x.
//
// Predicates use func(any) bool because Go generics cannot express variadic
// generic function types. The any-typed signature enables runtime predicate
// composition (e.g., OrAll, filter chains) without monomorphization.
func OrFn(p1, p2 func(any) bool) func(any) bool {
	return func(x any) bool {
		return p1(x) || p2(x)
	}
}

// OrAll combines N predicates: the result is true if ANY predicate returns true for x.
// Short-circuits: stops at the first true predicate.
// With zero predicates, returns false (vacuous: no condition satisfied).
//
// Predicates use func(any) bool for the same reason as OrFn: Go generics
// cannot express a slice of functions with heterogeneous type parameters.
func OrAll(preds ...func(any) bool) func(any) bool {
	return func(x any) bool {
		for _, p := range preds {
			if p(x) {
				return true
			}
		}
		return false
	}
}
