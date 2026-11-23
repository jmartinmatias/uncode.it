// Package guard provides precondition validation that evaluates all conditions
// and collects errors rather than short-circuiting.
package guard

import "fmt"

// run calls one check. A check that panics has not passed: guard never panics. A check written
// for good input used to bring the whole guard down on the very input it is there to catch.
func run(check func() bool, message string) (msg string, failed bool) {
	defer func() {
		if r := recover(); r != nil {
			msg, failed = fmt.Sprintf("%s (check failed: %v)", message, r), true
		}
	}()
	if !check() {
		return message, true
	}
	return "", false
}

// Condition is a single validation check with a failure message.
//
// Check uses func(any) bool because Go does not support generic fields in
// non-generic structs. For compile-time type safety, wrap Guard in a typed
// helper that delegates to strongly-typed predicates.
type Condition struct {
	Check   func(any) bool
	Message string
}

// Result is the outcome of running a guard.
type Result struct {
	// Ok is true when all conditions passed.
	Ok bool
	// Value holds the original input when Ok is true.
	Value any
	// Errors holds the failure messages when Ok is false.
	Errors []string
}

// GuardResult is an alias for backward compatibility.
type GuardResult = Result

// Guard returns a function that validates input against all conditions.
// All conditions are evaluated (no short-circuit); errors are collected.
// Pure: no side effects, no exceptions thrown.
//
//	validate := Guard([]Condition{
//	    {Check: isPositive, Message: "must be positive"},
//	    {Check: isEven,     Message: "must be even"},
//	})
//	result := validate(42) // Result{Ok: true, Value: 42}
func Guard(conditions []Condition) func(any) Result {
	return func(input any) Result {
		var errs []string
		for _, c := range conditions {
			if msg, failed := run(func() bool { return c.Check(input) }, c.Message); failed {
				errs = append(errs, msg)
			}
		}
		if len(errs) > 0 {
			return Result{Ok: false, Errors: errs}
		}
		return Result{Ok: true, Value: input}
	}
}

// GuardTyped returns a typed guard function. The conditions use the concrete
// input type, avoiding type assertions inside each check.
func GuardTyped[T any](conditions []TypedCondition[T]) func(T) TypedResult[T] {
	return func(input T) TypedResult[T] {
		var errs []string
		for _, c := range conditions {
			if msg, failed := run(func() bool { return c.Check(input) }, c.Message); failed {
				errs = append(errs, msg)
			}
		}
		if len(errs) > 0 {
			return TypedResult[T]{Ok: false, Errors: errs}
		}
		return TypedResult[T]{Ok: true, Value: input}
	}
}

// TypedCondition is a type-safe condition for GuardTyped.
type TypedCondition[T any] struct {
	Check   func(T) bool
	Message string
}

// TypedResult is the type-safe outcome of GuardTyped.
type TypedResult[T any] struct {
	Ok     bool
	Value  T
	Errors []string
}
