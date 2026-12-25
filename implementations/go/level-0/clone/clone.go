// Package clone provides deep-copy functionality for arbitrary Go values.
package clone

import (
	"reflect"
	"time"
	"unsafe"
)

// Clone creates a deep copy of val that shares no mutable references with the original.
//
// Primitives (numbers, strings, bools) and functions are returned as-is.
// Slices, maps, structs, and pointers are recursively copied.
// Private struct fields are copied in the same way.
// Circular references are detected and preserved without infinite recursion.
// A reflect.Type and a *time.Location are returned as-is: they never change and are told apart by address.
// A pointer into a struct or slice that is copied too gets a copy of its own of what it points to.
func Clone(val any) any {
	if val == nil {
		return nil
	}

	// Fast-path concrete types to avoid reflect overhead.
	switch v := val.(type) {
	case int, int8, int16, int32, int64,
		uint, uint8, uint16, uint32, uint64, uintptr,
		float32, float64,
		complex64, complex128,
		string, bool:
		return val
	case time.Time:
		return cloneTime(v)
	case []int:
		return cloneSlice(v)
	case []string:
		return cloneSlice(v)
	case map[string]string:
		return cloneMap(v)
	case map[string]int:
		return cloneMap(v)
	}

	seen := make(map[place]reflect.Value)
	out := deepClone(reflect.ValueOf(val), seen)
	if !out.IsValid() {
		return nil
	}
	return out.Interface()
}

// cloneTime produces a new time.Time preserving timezone and nanosecond precision.
func cloneTime(t time.Time) time.Time {
	return time.Date(
		t.Year(), t.Month(), t.Day(),
		t.Hour(), t.Minute(), t.Second(), t.Nanosecond(),
		t.Location(),
	)
}

// cloneSlice copies a slice of any comparable element type.
func cloneSlice[T any](s []T) []T {
	cp := make([]T, len(s))
	copy(cp, s)
	return cp
}

// cloneMap copies a map with simple key/value types.
func cloneMap[K comparable, V any](m map[K]V) map[K]V {
	cp := make(map[K]V, len(m))
	for k, v := range m {
		cp[k] = v
	}
	return cp
}

var timeType = reflect.TypeOf(time.Time{})
var timePtrType = reflect.TypeOf(&time.Time{})
var locationPtrType = reflect.TypeOf(time.UTC)
var typeType = reflect.TypeOf((*reflect.Type)(nil)).Elem()

// place says which pointer, map or slice was copied already. The address alone is not enough: a
// struct has the address of its first field, and a slice that of its first element.
type place struct {
	at       uintptr
	typ      reflect.Type
	len, cap int
}

// open gives a struct field that can be read and set, private ones too. The struct must have an address.
func open(field reflect.Value) reflect.Value {
	return reflect.NewAt(field.Type(), unsafe.Pointer(field.UnsafeAddr())).Elem()
}

func deepClone(v reflect.Value, seen map[place]reflect.Value) reflect.Value {
	switch v.Kind() {
	case reflect.Invalid:
		return reflect.Value{}

	case reflect.Bool,
		reflect.Int, reflect.Int8, reflect.Int16, reflect.Int32, reflect.Int64,
		reflect.Uint, reflect.Uint8, reflect.Uint16, reflect.Uint32, reflect.Uint64, reflect.Uintptr,
		reflect.Float32, reflect.Float64,
		reflect.Complex64, reflect.Complex128,
		reflect.String:
		return v

	case reflect.Func, reflect.Chan, reflect.UnsafePointer:
		return v

	case reflect.Ptr:
		if v.IsNil() || v.Type() == locationPtrType || v.Type().Implements(typeType) {
			return v
		}
		ptr := place{at: v.Pointer(), typ: v.Type()}
		if existing, ok := seen[ptr]; ok {
			return existing
		}
		if v.Type() == timePtrType {
			t := v.Interface().(*time.Time)
			ct := cloneTime(*t)
			result := reflect.New(timeType)
			result.Elem().Set(reflect.ValueOf(ct))
			seen[ptr] = result
			return result
		}
		np := reflect.New(v.Type().Elem())
		seen[ptr] = np
		cloned := deepClone(v.Elem(), seen)
		if cloned.IsValid() {
			np.Elem().Set(cloned)
		}
		return np

	case reflect.Struct:
		if v.Type() == timeType {
			t := v.Interface().(time.Time)
			return reflect.ValueOf(cloneTime(t))
		}
		if !v.CanAddr() {
			held := reflect.New(v.Type()).Elem()
			held.Set(v)
			v = held
		}
		ns := reflect.New(v.Type()).Elem()
		for i := range v.NumField() {
			if c := deepClone(open(v.Field(i)), seen); c.IsValid() {
				open(ns.Field(i)).Set(c)
			}
		}
		return ns

	case reflect.Slice:
		if v.IsNil() {
			return reflect.Zero(v.Type())
		}
		at := place{v.Pointer(), v.Type(), v.Len(), v.Cap()}
		if existing, ok := seen[at]; ok {
			return existing
		}
		ns := reflect.MakeSlice(v.Type(), v.Len(), v.Cap())
		seen[at] = ns
		for i := range v.Len() {
			c := deepClone(v.Index(i), seen)
			if c.IsValid() {
				ns.Index(i).Set(c)
			}
		}
		return ns

	case reflect.Array:
		na := reflect.New(v.Type()).Elem()
		for i := range v.Len() {
			c := deepClone(v.Index(i), seen)
			if c.IsValid() {
				na.Index(i).Set(c)
			}
		}
		return na

	case reflect.Map:
		if v.IsNil() {
			return reflect.Zero(v.Type())
		}
		ptr := place{at: v.Pointer(), typ: v.Type()}
		if existing, ok := seen[ptr]; ok {
			return existing
		}
		nm := reflect.MakeMapWithSize(v.Type(), v.Len())
		seen[ptr] = nm
		iter := v.MapRange()
		for iter.Next() {
			ck := deepClone(iter.Key(), seen)
			cv := deepClone(iter.Value(), seen)
			if ck.IsValid() && cv.IsValid() {
				nm.SetMapIndex(ck, cv)
			}
		}
		return nm

	case reflect.Interface:
		if v.IsNil() {
			return reflect.Zero(v.Type())
		}
		c := deepClone(v.Elem(), seen)
		if !c.IsValid() {
			return reflect.Zero(v.Type())
		}
		r := reflect.New(v.Type()).Elem()
		r.Set(c)
		return r

	default:
		return reflect.Zero(v.Type())
	}
}
