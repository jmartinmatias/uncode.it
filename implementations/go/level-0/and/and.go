// Package and provides logical conjunction primitives for values and predicates.
package and

// Predicate is a function that tests a value and returns true or false.
// Used throughout predicate combinators for runtime composition.
type Predicate = func(any) bool

// And returns the logical conjunction of two boolean values.
// Short-circuits: if a is false, b is not evaluated (when using the function form).
func And(a, b bool) bool {
	return a && b
}

// AndFn combines two predicates: the result is true only when both return true for x.
// Short-circuits: if p1 returns false, p2 is not called.
//
//	inRange := AndFn(isPositive, isSmall)
func AndFn(p1, p2 Predicate) Predicate {
	return func(x any) bool {
		return p1(x) && p2(x)
	}
}

// AndAll combines N predicates into one that requires all to return true.
// Short-circuits at the first false. Zero predicates yields true (vacuous truth).
//
//	valid := AndAll(isNotNull, isPositive, isEven)
func AndAll(preds ...Predicate) Predicate {
	return func(x any) bool {
		for _, p := range preds {
			if !p(x) {
				return false
			}
		}
		return true
	}
}
