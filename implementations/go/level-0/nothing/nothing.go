// Package nothing provides the absence-of-value primitive and related utilities.
package nothing

// nothingType is the private singleton type representing absence of a value.
type nothingType struct{}

// IsNothing implements the NothingLike interface for cross-module type detection.
func (nothingType) IsNothing() bool { return true }

// String makes Nothing print readably.
func (nothingType) String() string { return "nothing" }

// Nothing is the singleton value representing absence. It is distinct from nil.
var Nothing = nothingType{}

// IsNothing returns true if val is the Nothing singleton.
// Returns false for nil, 0, "", false, or any other value.
func IsNothing(val any) bool {
	_, ok := val.(nothingType)
	return ok
}

// WithDefault returns val if it is not Nothing; otherwise returns fallback.
//
//	WithDefault(Nothing, 42)   // 42
//	WithDefault(5, 42)         // 5
//	WithDefault(false, true)   // false (false is a value, not nothing)
func WithDefault(val, fallback any) any {
	if IsNothing(val) {
		return fallback
	}
	return val
}

// WithDefaultTyped returns *val if non-nil, otherwise fallback.
// Use when the value type is known at compile time.
//
//	name := WithDefaultTyped(lookupName(), "anonymous")
func WithDefaultTyped[T any](val *T, fallback T) T {
	if val == nil {
		return fallback
	}
	return *val
}

// Map applies fn to the value if it is not Nothing, returning the result.
// If val is Nothing, returns Nothing without calling fn.
//
//	Map(5, func(v any) any { return v.(int) * 2 })       // 10
//	Map(Nothing, func(v any) any { return v.(int) * 2 }) // Nothing
func Map(val any, fn func(any) any) any {
	if IsNothing(val) {
		return Nothing
	}
	return fn(val)
}
