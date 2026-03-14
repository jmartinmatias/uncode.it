package clone

import (
	"reflect"
	"time"
	"unsafe"
)

// Clone creates a deep copy of val.
// Primitives (numbers, strings, bools, nil) are returned as-is.
// Objects, arrays/slices, maps are recursively copied.
// Functions are returned as-is (not cloned).
// Circular references are detected and preserved.
//
// NOTE: reflect is required here because Go's type system does not support
// runtime-polymorphic deep copying without it. There is no generic or
// interface-based alternative that can inspect arbitrary struct fields,
// map keys/values, and slice elements at runtime. The implementation
// fast-paths common concrete types (time.Time, primitive kinds) before
// falling back to the general reflect-based recursive clone.
//
// Unexported struct fields are cloned via unsafe.Pointer when possible.
// If cloning an unexported field panics, the field retains its zero value
// and the clone continues (graceful degradation over crash).
func Clone(val any) any {
	if val == nil {
		return nil
	}

	// Fast-path common concrete types to avoid full reflect traversal.
	switch v := val.(type) {
	case int, int8, int16, int32, int64,
		uint, uint8, uint16, uint32, uint64, uintptr,
		float32, float64,
		complex64, complex128,
		string, bool:
		return val
	case time.Time:
		// Preserve timezone and sub-second precision. time.Time stores a
		// monotonic clock offset and a *Location pointer internally. Using
		// t.In(t.Location()) with the original nanosecond timestamp preserves
		// the timezone, strips the monotonic reading (which is not meaningful
		// across copies), and retains full nanosecond precision.
		return time.Date(v.Year(), v.Month(), v.Day(),
			v.Hour(), v.Minute(), v.Second(), v.Nanosecond(), v.Location())
	case []int:
		cp := make([]int, len(v))
		copy(cp, v)
		return cp
	case []string:
		cp := make([]string, len(v))
		copy(cp, v)
		return cp
	case map[string]string:
		cp := make(map[string]string, len(v))
		for k, val := range v {
			cp[k] = val
		}
		return cp
	case map[string]int:
		cp := make(map[string]int, len(v))
		for k, val := range v {
			cp[k] = val
		}
		return cp
	}

	seen := make(map[uintptr]reflect.Value)
	result := deepClone(reflect.ValueOf(val), seen)
	if !result.IsValid() {
		return nil
	}
	return result.Interface()
}

func deepClone(v reflect.Value, seen map[uintptr]reflect.Value) reflect.Value {
	switch v.Kind() {
	case reflect.Invalid:
		return reflect.Value{}

	// Primitives — return as-is
	case reflect.Bool,
		reflect.Int, reflect.Int8, reflect.Int16, reflect.Int32, reflect.Int64,
		reflect.Uint, reflect.Uint8, reflect.Uint16, reflect.Uint32, reflect.Uint64, reflect.Uintptr,
		reflect.Float32, reflect.Float64,
		reflect.Complex64, reflect.Complex128,
		reflect.String:
		return v

	// Functions — return as-is (not cloned)
	case reflect.Func:
		return v

	// Chan — return as-is
	case reflect.Chan:
		return v

	// Pointer — clone the pointed-to value, handle circular refs
	case reflect.Ptr:
		if v.IsNil() {
			return reflect.Zero(v.Type())
		}
		ptr := v.Pointer()
		if existing, ok := seen[ptr]; ok {
			return existing
		}

		// Special case: *time.Time — preserve timezone and full precision.
		if v.Type() == reflect.TypeOf(&time.Time{}) {
			t := v.Interface().(*time.Time)
			cloned := time.Date(t.Year(), t.Month(), t.Day(),
				t.Hour(), t.Minute(), t.Second(), t.Nanosecond(), t.Location())
			result := reflect.New(v.Type().Elem())
			result.Elem().Set(reflect.ValueOf(cloned))
			seen[ptr] = result
			return result
		}

		newPtr := reflect.New(v.Type().Elem())
		seen[ptr] = newPtr
		cloned := deepClone(v.Elem(), seen)
		if cloned.IsValid() {
			newPtr.Elem().Set(cloned)
		}
		return newPtr

	// Struct — clone field by field
	case reflect.Struct:
		// Special case: time.Time — preserve timezone and full precision.
		if v.Type() == reflect.TypeOf(time.Time{}) {
			t := v.Interface().(time.Time)
			cloned := time.Date(t.Year(), t.Month(), t.Day(),
				t.Hour(), t.Minute(), t.Second(), t.Nanosecond(), t.Location())
			return reflect.ValueOf(cloned)
		}
		newStruct := reflect.New(v.Type()).Elem()
		for i := 0; i < v.NumField(); i++ {
			field := v.Field(i)
			newField := newStruct.Field(i)
			if newField.CanSet() {
				cloned := deepClone(field, seen)
				if cloned.IsValid() {
					newField.Set(cloned)
				}
			} else {
				// Unexported field: use unsafe.Pointer to copy the raw bytes.
				// Wrapped in recover() so a failure gracefully leaves the zero value.
				func() {
					defer func() { recover() }()
					srcPtr := unsafe.Pointer(field.UnsafeAddr())
					dstPtr := unsafe.Pointer(newField.UnsafeAddr())
					size := field.Type().Size()
					// Copy raw memory for the unexported field
					src := unsafe.Slice((*byte)(srcPtr), size)
					dst := unsafe.Slice((*byte)(dstPtr), size)
					copy(dst, src)
				}()
			}
		}
		return newStruct

	// Slice — clone each element
	case reflect.Slice:
		if v.IsNil() {
			return reflect.Zero(v.Type())
		}
		newSlice := reflect.MakeSlice(v.Type(), v.Len(), v.Cap())
		for i := 0; i < v.Len(); i++ {
			cloned := deepClone(v.Index(i), seen)
			if cloned.IsValid() {
				newSlice.Index(i).Set(cloned)
			}
		}
		return newSlice

	// Array — clone each element
	case reflect.Array:
		newArray := reflect.New(v.Type()).Elem()
		for i := 0; i < v.Len(); i++ {
			cloned := deepClone(v.Index(i), seen)
			if cloned.IsValid() {
				newArray.Index(i).Set(cloned)
			}
		}
		return newArray

	// Map — clone keys and values
	case reflect.Map:
		if v.IsNil() {
			return reflect.Zero(v.Type())
		}
		ptr := v.Pointer()
		if existing, ok := seen[ptr]; ok {
			return existing
		}
		newMap := reflect.MakeMap(v.Type())
		seen[ptr] = newMap
		for _, key := range v.MapKeys() {
			clonedKey := deepClone(key, seen)
			clonedVal := deepClone(v.MapIndex(key), seen)
			if clonedKey.IsValid() && clonedVal.IsValid() {
				newMap.SetMapIndex(clonedKey, clonedVal)
			}
		}
		return newMap

	// Interface — clone the underlying value
	case reflect.Interface:
		if v.IsNil() {
			return reflect.Zero(v.Type())
		}
		cloned := deepClone(v.Elem(), seen)
		if !cloned.IsValid() {
			return reflect.Zero(v.Type())
		}
		result := reflect.New(v.Type()).Elem()
		result.Set(cloned)
		return result

	default:
		// For anything else, return a zero value
		return reflect.Zero(v.Type())
	}
}
