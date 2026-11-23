// Package merge combines two or more values: deep merge for maps,
// concatenation for slices.
package merge

import (
	"fmt"
	"reflect"
)

// Merge deeply merges two map[string]any values.
// Right-side values win on conflict. Arrays within objects are replaced, not merged.
// Neither input is mutated; a new map is always returned.
// copyPlain copies plain data (map[string]any and []any, all the way down) so that the copy
// shares nothing with the original. Anything else is kept as it is.
func copyPlain(v any) any {
	switch x := v.(type) {
	case map[string]any:
		out := make(map[string]any, len(x))
		for k, e := range x {
			out[k] = copyPlain(e)
		}
		return out
	case []any:
		out := make([]any, len(x))
		for i, e := range x {
			out[i] = copyPlain(e)
		}
		return out
	default:
		return v
	}
}

func Merge(a, b map[string]any) map[string]any {
	// The result shares nothing with either input: changing it later never changes what was
	// passed in. (Nested maps used to be shared with the result.)
	out := make(map[string]any, len(a)+len(b))
	for k, v := range a {
		out[k] = copyPlain(v)
	}
	for k, bv := range b {
		if av, ok := out[k]; ok {
			am, aOK := av.(map[string]any)
			bm, bOK := bv.(map[string]any)
			if aOK && bOK {
				out[k] = Merge(am, bm)
				continue
			}
		}
		out[k] = copyPlain(bv)
	}
	return out
}

// MergeArrays concatenates two slices into a new slice without mutating either.
func MergeArrays[T any](a, b []T) []T {
	out := make([]T, 0, len(a)+len(b))
	out = append(out, a...)
	out = append(out, b...)
	return out
}

// MergeAll applies Merge left-to-right across multiple maps. Nil maps are skipped.
func MergeAll(maps ...map[string]any) map[string]any {
	out := make(map[string]any)
	for _, m := range maps {
		if m != nil {
			out = Merge(out, m)
		}
	}
	return out
}

// MergeAny merges two values of the same kind (both maps or both slices).
// Returns a TypeError if types are mismatched or unsupported.
// Nil values are treated as empty (skipped).
func MergeAny(a, b any) (any, error) {
	if a == nil && b == nil {
		return nil, nil
	}
	if a == nil {
		return copyPlain(b), nil
	}
	if b == nil {
		return copyPlain(a), nil
	}

	// Both map[string]any — common fast path.
	am, aMap := a.(map[string]any)
	bm, bMap := b.(map[string]any)
	if aMap && bMap {
		return Merge(am, bm), nil
	}

	av, bv := reflect.ValueOf(a), reflect.ValueOf(b)
	ak, bk := av.Kind(), bv.Kind()

	if ak == reflect.Slice && bk == reflect.Slice {
		if av.Type() != bv.Type() {
			return nil, fmt.Errorf("TypeError: cannot merge %T with %T (slice element type mismatch)", a, b)
		}
		out := reflect.MakeSlice(av.Type(), 0, av.Len()+bv.Len())
		out = reflect.AppendSlice(out, av)
		out = reflect.AppendSlice(out, bv)
		return out.Interface(), nil
	}

	return nil, fmt.Errorf("TypeError: cannot merge %T with %T", a, b)
}
