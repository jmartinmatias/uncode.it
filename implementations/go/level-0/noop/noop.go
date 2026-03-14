package noop

// Noop accepts any number of arguments, ignores them all, and returns nothing.
// It is the zero element of side-effect composition.
//
// Noop returns void (no value) rather than an any-typed nil because its
// purpose is side-effect suppression, not value transformation. In Go,
// a void return is idiomatic for callbacks that produce no result
// (e.g., event handlers, forEach callbacks, tap side-effects).
//
// For pipeline use where a return value is needed, wrap with an identity:
//
//	func NoopIdentity(x any) any { Noop(x); return x }
func Noop(_ ...any) {}
