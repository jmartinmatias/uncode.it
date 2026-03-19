// Package noop provides the "do nothing" function, the identity element
// for side-effect composition.
package noop

// Noop accepts any number of arguments, ignores them all, and returns nothing.
// It is the zero element of side-effect composition: composing any side-effect
// function with Noop yields the original function's behavior.
//
// Use as a default callback where a function is required but no action is needed.
func Noop(_ ...any) {}

// NoopOf is a typed no-op that accepts a single argument and returns nothing.
// Useful where a typed callback signature is required.
func NoopOf[T any](_ T) {}

// NoopIdentity accepts a value and returns it unchanged, performing no
// side effects. Useful in pipelines where a tap slot exists but no observer.
func NoopIdentity[T any](x T) T { return x }
