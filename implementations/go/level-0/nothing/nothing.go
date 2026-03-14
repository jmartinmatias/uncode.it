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
func WithDefault(val any, fallback any) any {
	if IsNothing(val) {
		return fallback
	}
	return val
}
