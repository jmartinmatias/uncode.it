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
// Circular references are detected and preserved without infinite recursion.
// Unexported struct fields are copied via unsafe.Pointer when possible;
// if that fails the field retains its zero value.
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

	seen := make(map[uintptr]reflect.Value)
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

func deepClone(v reflect.Value, seen map[uintptr]reflect.Value) reflect.Value {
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

	case reflect.Func, reflect.Chan:
		return v

	case reflect.Ptr:
		if v.IsNil() {
			return reflect.Zero(v.Type())
		}
		ptr := v.Pointer()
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
		ns := reflect.New(v.Type()).Elem()
		for i := range v.NumField() {
			src := v.Field(i)
			dst := ns.Field(i)
			if dst.CanSet() {
				c := deepClone(src, seen)
				if c.IsValid() {
					dst.Set(c)
				}
				continue
			}
			// Unexported field: copy raw bytes via unsafe.
			func() {
				defer func() { recover() }()
				srcPtr := unsafe.Pointer(src.UnsafeAddr())
				dstPtr := unsafe.Pointer(dst.UnsafeAddr())
				sz := src.Type().Size()
				copy(
					unsafe.Slice((*byte)(dstPtr), sz),
					unsafe.Slice((*byte)(srcPtr), sz),
				)
			}()
		}
		return ns

	case reflect.Slice:
		if v.IsNil() {
			return reflect.Zero(v.Type())
		}
		ns := reflect.MakeSlice(v.Type(), v.Len(), v.Cap())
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
		ptr := v.Pointer()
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
