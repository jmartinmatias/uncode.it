// Package selectpkg provides pattern matching: maps an input to one of N
// branches based on matching conditions.
package selectpkg

// Case is a single pattern branch: a predicate and a handler.
//
// When and Then use func(any) because Go does not support generic fields
// in non-generic structs, and a slice of Cases with heterogeneous type
// parameters is not expressible. For type safety, use SelectTyped.
type Case struct {
	When func(any) bool
	Then func(any) any
}

// Select evaluates cases in order, short-circuiting on the first match.
// If no case matches and a defaultCase is provided, it is called.
// If no case matches and no default, nil is returned.
//
//	dispatch := Select([]Case{
//	    {When: isNumber, Then: handleNumber},
//	    {When: isString, Then: handleString},
//	}, handleDefault)
func Select(cases []Case, defaultCase ...func(any) any) func(any) any {
	return func(input any) any {
		for _, c := range cases {
			if c.When(input) {
				return c.Then(input)
			}
		}
		if len(defaultCase) > 0 {
			return defaultCase[0](input)
		}
		return nil
	}
}

// TypedCase is a type-safe pattern branch.
type TypedCase[T, R any] struct {
	When func(T) bool
	Then func(T) R
}

// SelectTyped evaluates typed cases in order with compile-time type safety.
// Returns the zero value of R when no case matches and no default is given.
func SelectTyped[T, R any](cases []TypedCase[T, R], defaultCase ...func(T) R) func(T) R {
	return func(input T) R {
		for _, c := range cases {
			if c.When(input) {
				return c.Then(input)
			}
		}
		if len(defaultCase) > 0 {
			return defaultCase[0](input)
		}
		var zero R
		return zero
	}
}
