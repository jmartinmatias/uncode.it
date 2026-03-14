package nothing

// nothingType is the private singleton type representing absence of a value.
type nothingType struct{}

// IsNothing implements the NothingLike interface for cross-module type detection.
func (nothingType) IsNothing() bool { return true }

// Nothing is the singleton value representing absence. It is distinct from nil.
var Nothing = nothingType{}

// IsNothing returns true if val is the Nothing singleton.
// Returns false for nil, 0, "", false, or any other value.
func IsNothing(val any) bool {
	_, ok := val.(nothingType)
	return ok
}

// WithDefault returns val if it is not Nothing; otherwise returns fallback.
// withDefault(nothing, 42) → 42
// withDefault(5, 42) → 5
// withDefault(false, true) → false (false is a value, not nothing)
//
// This is the any-typed variant, necessary because the val may be a Nothing
// (which is its own type) or any other type. For type-safe usage when the
// value type is known, use WithDefaultTyped.
func WithDefault(val any, fallback any) any {
	if IsNothing(val) {
		return fallback
	}
	return val
}

// WithDefaultTyped is a generic variant of WithDefault for type-safe usage.
// If val is nil (indicating absence in typed contexts), returns fallback.
// Otherwise returns val.
//
// Use this when the value type is known at compile time to avoid type assertions.
//
//	name := WithDefaultTyped(lookupName(), "anonymous")
func WithDefaultTyped[T any](val *T, fallback T) T {
	if val == nil {
		return fallback
	}
	return *val
}
