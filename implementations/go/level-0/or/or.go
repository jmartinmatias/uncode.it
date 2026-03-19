// Package or provides logical disjunction primitives for values and predicates.
package or

// Predicate tests a value and returns true or false.
type Predicate = func(any) bool

// Or returns the logical disjunction of two boolean values.
// Short-circuits: if a is true, b is not evaluated (in function form).
func Or(a, b bool) bool {
	return a || b
}

// OrFn combines two predicates: result is true if at least one returns true for x.
// Short-circuits: if p1 returns true, p2 is not called.
//
//	hasAccess := OrFn(isPremium, isAdmin)
func OrFn(p1, p2 Predicate) Predicate {
	return func(x any) bool {
		return p1(x) || p2(x)
	}
}

// OrAll combines N predicates into one that returns true if any returns true.
// Short-circuits at the first true. Zero predicates yields false.
//
//	anyMatch := OrAll(isAdmin, isModerator, isOwner)
func OrAll(preds ...Predicate) Predicate {
	return func(x any) bool {
		for _, p := range preds {
			if p(x) {
				return true
			}
		}
		return false
	}
}
