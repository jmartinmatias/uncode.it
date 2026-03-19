// Package equals provides equality comparison primitives including
// reference equality, deep structural equality, and predicate builders.
package equals

import (
	"math"
	"reflect"
)

// Equals performs reference equality for primitives and objects.
// Special case: NaN == NaN returns true (pragmatic, unlike IEEE 754).
func Equals(a, b any) bool {
	if isNaN(a) && isNaN(b) {
		return true
	}
	return a == b
}

// EqualsTo returns a predicate that checks if a value equals the target.
//
//	isFive := EqualsTo(5)
//	isFive(5) // true
//	isFive(3) // false
func EqualsTo(val any) func(any) bool {
	return func(x any) bool {
		return Equals(x, val)
	}
}

// DeepEquals performs recursive structural equality comparison.
// Handles circular references without infinite loops.
// NaN == NaN returns true.
func DeepEquals(a, b any) bool {
	return deepEqual(reflect.ValueOf(a), reflect.ValueOf(b), make(map[visit]bool))
}

// DeepEqualsTo returns a predicate for deep structural equality.
//
//	match := DeepEqualsTo(expected)
//	match(actual) // true if structurally equal
func DeepEqualsTo(val any) func(any) bool {
	return func(x any) bool {
		return DeepEquals(x, val)
	}
}

func isNaN(v any) bool {
	switch f := v.(type) {
	case float64:
		return math.IsNaN(f)
	case float32:
		return math.IsNaN(float64(f))
	}
	return false
}

// visit tracks a pair of pointers for circular reference detection.
type visit struct {
	a, b uintptr
	typ  reflect.Type
}

func deepEqual(a, b reflect.Value, seen map[visit]bool) bool {
	if !a.IsValid() && !b.IsValid() {
		return true
	}
	if !a.IsValid() || !b.IsValid() {
		return false
	}
	if a.Type() != b.Type() {
		return false
	}

	// NaN handling for floats.
	switch a.Kind() {
	case reflect.Float32, reflect.Float64:
		af, bf := a.Float(), b.Float()
		if math.IsNaN(af) && math.IsNaN(bf) {
			return true
		}
		return af == bf
	}

	// Track circular references for pointer-based types.
	if a.Kind() == reflect.Ptr || a.Kind() == reflect.Map {
		if !a.IsNil() && !b.IsNil() {
			v := visit{a.Pointer(), b.Pointer(), a.Type()}
			if seen[v] {
				return true
			}
			seen[v] = true
		}
	}

	switch a.Kind() {
	case reflect.Bool:
		return a.Bool() == b.Bool()

	case reflect.Int, reflect.Int8, reflect.Int16, reflect.Int32, reflect.Int64:
		return a.Int() == b.Int()

	case reflect.Uint, reflect.Uint8, reflect.Uint16, reflect.Uint32, reflect.Uint64, reflect.Uintptr:
		return a.Uint() == b.Uint()

	case reflect.String:
		return a.String() == b.String()

	case reflect.Ptr:
		if a.IsNil() && b.IsNil() {
			return true
		}
		if a.IsNil() || b.IsNil() {
			return false
		}
		return deepEqual(a.Elem(), b.Elem(), seen)

	case reflect.Struct:
		for i := range a.NumField() {
			if !deepEqual(a.Field(i), b.Field(i), seen) {
				return false
			}
		}
		return true

	case reflect.Slice:
		if a.IsNil() && b.IsNil() {
			return true
		}
		if a.IsNil() || b.IsNil() {
			return false
		}
		if a.Len() != b.Len() {
			return false
		}
		if a.Len() > 0 {
			v := visit{a.Pointer(), b.Pointer(), a.Type()}
			if seen[v] {
				return true
			}
			seen[v] = true
		}
		for i := range a.Len() {
			if !deepEqual(a.Index(i), b.Index(i), seen) {
				return false
			}
		}
		return true

	case reflect.Array:
		for i := range a.Len() {
			if !deepEqual(a.Index(i), b.Index(i), seen) {
				return false
			}
		}
		return true

	case reflect.Map:
		if a.IsNil() && b.IsNil() {
			return true
		}
		if a.IsNil() || b.IsNil() {
			return false
		}
		if a.Len() != b.Len() {
			return false
		}
		iter := a.MapRange()
		for iter.Next() {
			bv := b.MapIndex(iter.Key())
			if !bv.IsValid() {
				return false
			}
			if !deepEqual(iter.Value(), bv, seen) {
				return false
			}
		}
		return true

	case reflect.Interface:
		if a.IsNil() && b.IsNil() {
			return true
		}
		if a.IsNil() || b.IsNil() {
			return false
		}
		return deepEqual(a.Elem(), b.Elem(), seen)

	case reflect.Func:
		return a.IsNil() && b.IsNil()

	default:
		return reflect.DeepEqual(a.Interface(), b.Interface())
	}
}
