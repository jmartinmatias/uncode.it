package statemachine

import "reflect"

// deepCopy gives a copy of v that shares no map, slice or pointer with it, so that what an
// action does to the copy is not done to v. Added 29 Nov 2026: the initial context, the one a
// reset goes back to and the one a failed move goes back to were plain Go copies, which share
// a map or slice inside the context; a reset after two increments of a counter in a map kept 2,
// and a move that failed after changing the map kept the change (SPEC: "back to initial state +
// context"; "a move happens whole or not at all"). TypeScript and Python copied deeply already.
// Unexported struct fields are copied as they are (reflect cannot set them), and a cycle of
// pointers is copied as a cycle.
func deepCopy[C any](v C) C {
	src := reflect.ValueOf(&v).Elem()
	dst := reflect.New(src.Type()).Elem()
	copyInto(dst, src, map[uintptr]reflect.Value{})
	return dst.Interface().(C)
}

func copyInto(dst, src reflect.Value, seen map[uintptr]reflect.Value) {
	switch src.Kind() {
	case reflect.Map:
		if src.IsNil() {
			return
		}
		if c, ok := seen[src.Pointer()]; ok {
			dst.Set(c)
			return
		}
		m := reflect.MakeMapWithSize(src.Type(), src.Len())
		seen[src.Pointer()] = m
		it := src.MapRange()
		for it.Next() {
			val := reflect.New(src.Type().Elem()).Elem()
			copyInto(val, it.Value(), seen)
			m.SetMapIndex(it.Key(), val)
		}
		dst.Set(m)
	case reflect.Slice:
		if src.IsNil() {
			return
		}
		s := reflect.MakeSlice(src.Type(), src.Len(), src.Len())
		for i := 0; i < src.Len(); i++ {
			copyInto(s.Index(i), src.Index(i), seen)
		}
		dst.Set(s)
	case reflect.Pointer:
		if src.IsNil() {
			return
		}
		if c, ok := seen[src.Pointer()]; ok {
			dst.Set(c)
			return
		}
		p := reflect.New(src.Type().Elem())
		seen[src.Pointer()] = p
		copyInto(p.Elem(), src.Elem(), seen)
		dst.Set(p)
	case reflect.Interface:
		if src.IsNil() {
			return
		}
		inner := reflect.New(src.Elem().Type()).Elem()
		copyInto(inner, src.Elem(), seen)
		dst.Set(inner)
	case reflect.Struct:
		dst.Set(src) // unexported fields as they are
		for i := 0; i < src.NumField(); i++ {
			if dst.Field(i).CanSet() {
				copyInto(dst.Field(i), src.Field(i), seen)
			}
		}
	case reflect.Array:
		for i := 0; i < src.Len(); i++ {
			copyInto(dst.Index(i), src.Index(i), seen)
		}
	default:
		dst.Set(src)
	}
}
