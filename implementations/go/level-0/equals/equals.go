package equals

import (
	"math"
	"reflect"
)

// Equals performs reference equality for primitives, reference equality for objects.
// Special case: NaN == NaN returns true (pragmatic, unlike IEEE 754).
func Equals(a, b any) bool {
	// Handle NaN specially
	if af, ok := a.(float64); ok {
		if bf, ok2 := b.(float64); ok2 {
			if math.IsNaN(af) && math.IsNaN(bf) {
				return true
			}
		}
	}
	if af, ok := a.(float32); ok {
		if bf, ok2 := b.(float32); ok2 {
			if math.IsNaN(float64(af)) && math.IsNaN(float64(bf)) {
				return true
			}
		}
	}
	return a == b
}

// EqualsTo returns a predicate that checks if a value equals the given value.
// equalsTo(5)(5) → true, equalsTo(5)(3) → false
func EqualsTo(val any) func(any) bool {
	return func(x any) bool {
		return Equals(x, val)
	}
}

// DeepEquals performs recursive structural equality comparison.
// Two objects are deeply equal if all keys match and all values are deeply equal.
// Handles circular references (detects and avoids infinite loops).
// NaN == NaN returns true.
//
// NOTE: reflect is required because Go has no runtime-polymorphic way to
// inspect arbitrary struct fields, map entries, and slice elements without it.
// Circular reference detection uses Pointer() on reference types (maps, pointers)
// which returns the internal pointer value without requiring addressability.
func DeepEquals(a, b any) bool {
	seen := make(map[visit]bool)
	return deepEqual(reflect.ValueOf(a), reflect.ValueOf(b), seen)
}

// visit represents a pair of pointers for circular reference tracking.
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

	// Handle NaN
	switch a.Kind() {
	case reflect.Float32, reflect.Float64:
		af := a.Float()
		bf := b.Float()
		if math.IsNaN(af) && math.IsNaN(bf) {
			return true
		}
		return af == bf
	}

	// For reference types, track circular references via Pointer().
	// Maps and pointers always support Pointer(). Slices support it when
	// non-nil and non-empty. CanAddr() is not used here because values
	// obtained via reflect.ValueOf() are typically not addressable;
	// Pointer() reads the internal pointer of the reference type directly.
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
		// Circular reference tracking for Ptr is handled above.
		return deepEqual(a.Elem(), b.Elem(), seen)
	case reflect.Struct:
		for i := 0; i < a.NumField(); i++ {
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
		// Track slice pointers for circular reference detection
		if a.Len() > 0 {
			v := visit{a.Pointer(), b.Pointer(), a.Type()}
			if seen[v] {
				return true
			}
			seen[v] = true
		}
		for i := 0; i < a.Len(); i++ {
			if !deepEqual(a.Index(i), b.Index(i), seen) {
				return false
			}
		}
		return true
	case reflect.Array:
		for i := 0; i < a.Len(); i++ {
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
		// Circular reference tracking for Map is handled above.
		for _, key := range a.MapKeys() {
			bVal := b.MapIndex(key)
			if !bVal.IsValid() {
				return false
			}
			if !deepEqual(a.MapIndex(key), bVal, seen) {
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
		// Functions are equal only if both are nil
		return a.IsNil() && b.IsNil()
	default:
		return reflect.DeepEqual(a.Interface(), b.Interface())
	}
}
