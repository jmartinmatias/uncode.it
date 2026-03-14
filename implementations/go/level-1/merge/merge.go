package merge

import (
	"fmt"
	"reflect"
)

// Merge deeply merges two map[string]any values.
// Right-side values win on conflict.
// Arrays within objects are replaced, not merged.
// Neither input is mutated; a new map is returned.
func Merge(a, b map[string]any) map[string]any {
	result := make(map[string]any)
	for k, v := range a {
		result[k] = v
	}
	for k, bv := range b {
		if av, exists := result[k]; exists {
			aMap, aIsMap := av.(map[string]any)
			bMap, bIsMap := bv.(map[string]any)
			if aIsMap && bIsMap {
				// Both are maps: recurse
				result[k] = Merge(aMap, bMap)
				continue
			}
		}
		result[k] = bv
	}
	return result
}

// MergeArrays concatenates two slices into a new slice without mutating either.
func MergeArrays[T any](a, b []T) []T {
	result := make([]T, 0, len(a)+len(b))
	result = append(result, a...)
	result = append(result, b...)
	return result
}

// MergeAll applies Merge left-to-right across multiple maps.
// Nil maps are skipped.
func MergeAll(maps ...map[string]any) map[string]any {
	result := make(map[string]any)
	for _, m := range maps {
		if m == nil {
			continue
		}
		result = Merge(result, m)
	}
	return result
}

// MergeAny merges two values of the same kind (both maps or both slices/arrays).
// Returns TypeError if types are mismatched or unsupported.
// Nil values are treated as empty (skipped).
// When both values are slices, their element types must match; a type mismatch
// returns a TypeError rather than panicking.
func MergeAny(a, b any) (any, error) {
	// Handle nil
	if a == nil && b == nil {
		return nil, nil
	}
	if a == nil {
		return b, nil
	}
	if b == nil {
		return a, nil
	}

	aKind := reflect.TypeOf(a).Kind()
	bKind := reflect.TypeOf(b).Kind()

	// Both maps
	aMap, aIsMap := a.(map[string]any)
	bMap, bIsMap := b.(map[string]any)
	if aIsMap && bIsMap {
		return Merge(aMap, bMap), nil
	}

	// Both slices
	if aKind == reflect.Slice && bKind == reflect.Slice {
		aVal := reflect.ValueOf(a)
		bVal := reflect.ValueOf(b)
		// Check element type compatibility before appending
		if aVal.Type() != bVal.Type() {
			return nil, fmt.Errorf("TypeError: cannot merge %T with %T (slice element type mismatch)", a, b)
		}
		result := reflect.MakeSlice(aVal.Type(), 0, aVal.Len()+bVal.Len())
		for i := 0; i < aVal.Len(); i++ {
			result = reflect.Append(result, aVal.Index(i))
		}
		for i := 0; i < bVal.Len(); i++ {
			result = reflect.Append(result, bVal.Index(i))
		}
		return result.Interface(), nil
	}

	// Mismatched types
	return nil, fmt.Errorf("TypeError: cannot merge %T with %T", a, b)
}
