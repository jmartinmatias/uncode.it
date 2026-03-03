// Package lens provides functional optics (lenses) for immutable, composable
// data access and transformation.
//
// A Lens[S, A] focuses on a value of type A within a larger structure S.
// All operations produce new values; the originals are never mutated.
package lens

import "strings"

// Lens focuses on a value of type A inside a structure of type S.
type Lens[S, A any] struct {
	getter func(S) A
	setter func(S, A) S
}

// NewLens constructs a Lens from an explicit getter and setter.
func NewLens[S, A any](getter func(S) A, setter func(S, A) S) Lens[S, A] {
	return Lens[S, A]{getter: getter, setter: setter}
}

// Get retrieves the focused value from obj.
func Get[S, A any](l Lens[S, A], obj S) A {
	return l.getter(obj)
}

// Set returns a copy of obj with the focused field replaced by val.
func Set[S, A any](l Lens[S, A], obj S, val A) S {
	return l.setter(obj, val)
}

// Modify applies fn to the focused value and returns the updated structure.
func Modify[S, A any](l Lens[S, A], obj S, fn func(A) A) S {
	return l.setter(obj, fn(l.getter(obj)))
}

// Compose chains two lenses: outer focuses on A inside S, inner focuses on B
// inside A; the result focuses on B inside S.
func Compose[S, A, B any](outer Lens[S, A], inner Lens[A, B]) Lens[S, B] {
	return Lens[S, B]{
		getter: func(s S) B { return inner.getter(outer.getter(s)) },
		setter: func(s S, b B) S {
			return outer.setter(s, inner.setter(outer.getter(s), b))
		},
	}
}

// ---------------------------------------------------------------------------
// map-based lenses — the SCENARIOS use map[string]any as the "struct"
// ---------------------------------------------------------------------------

// MapLens is a lens that focuses on a key in a map[string]any.
// It provides Get, Set, Modify, Compose, Path and Index builder methods.
type MapLens struct {
	getter func(map[string]any) any
	setter func(map[string]any, any) map[string]any
}

// prop creates a MapLens focused on key.
func prop(key string) MapLens {
	return MapLens{
		getter: func(m map[string]any) any {
			if m == nil {
				return nil
			}
			return m[key]
		},
		setter: func(m map[string]any, val any) map[string]any {
			out := shallowCopyMap(m)
			out[key] = val
			return out
		},
	}
}

// Prop is the public constructor for a property lens.
func Prop(key string) MapLens { return prop(key) }

// Get retrieves the focused value.
func (l MapLens) Get(obj map[string]any) any {
	return l.getter(obj)
}

// Set returns a new map with the focused key updated to val.
func (l MapLens) Set(val any, obj map[string]any) map[string]any {
	return l.setter(obj, val)
}

// Modify applies fn to the focused value and returns the updated map.
func (l MapLens) Modify(fn func(any) any, obj map[string]any) map[string]any {
	return l.setter(obj, fn(l.getter(obj)))
}

// Compose chains this lens with inner, producing a lens that focuses on
// inner's key inside the nested map.
func (l MapLens) Compose(inner MapLens) MapLens {
	return MapLens{
		getter: func(m map[string]any) any {
			nested, _ := l.getter(m).(map[string]any)
			return inner.getter(nested)
		},
		setter: func(m map[string]any, val any) map[string]any {
			nested, _ := l.getter(m).(map[string]any)
			return l.setter(m, inner.setter(nested, val))
		},
	}
}

// ---------------------------------------------------------------------------
// path — dot-separated shorthand
// ---------------------------------------------------------------------------

// path returns a MapLens for a dot-separated path like "a.b.c".
func path(dotPath string) MapLens {
	parts := strings.Split(dotPath, ".")
	if len(parts) == 0 {
		return prop("")
	}
	l := prop(parts[0])
	for _, p := range parts[1:] {
		l = l.Compose(prop(p))
	}
	return l
}

// Path is the public constructor for a dot-path lens.
func Path(dotPath string) MapLens { return path(dotPath) }

// ---------------------------------------------------------------------------
// index — slice element access
// ---------------------------------------------------------------------------

// IndexLens focuses on element idx inside a []any.
type IndexLens struct {
	idx int
}

// Index creates an IndexLens for element idx.
func Index(idx int) IndexLens { return IndexLens{idx: idx} }

// Get returns the element at the index, or nil if out of range.
func (il IndexLens) Get(slice []any) any {
	if il.idx < 0 || il.idx >= len(slice) {
		return nil
	}
	return slice[il.idx]
}

// Set returns a new slice with element idx replaced by val.
func (il IndexLens) Set(val any, slice []any) []any {
	out := make([]any, len(slice))
	copy(out, slice)
	if il.idx >= 0 && il.idx < len(out) {
		out[il.idx] = val
	}
	return out
}

// ---------------------------------------------------------------------------
// CustomLens — generic map-based lens with arbitrary getter/setter
// ---------------------------------------------------------------------------

// CustomLens wraps user-supplied getter/setter functions operating on
// map[string]any values.
type CustomLens struct {
	getterFn func(map[string]any) any
	setterFn func(any, map[string]any) map[string]any
}

// NewCustomLens creates a lens from explicit getter and setter functions.
func NewCustomLens(
	getter func(map[string]any) any,
	setter func(any, map[string]any) map[string]any,
) CustomLens {
	return CustomLens{getterFn: getter, setterFn: setter}
}

// Get retrieves the focused value.
func (cl CustomLens) Get(obj map[string]any) any { return cl.getterFn(obj) }

// Set returns a new map with the focused value updated.
func (cl CustomLens) Set(val any, obj map[string]any) map[string]any {
	return cl.setterFn(val, obj)
}

// ---------------------------------------------------------------------------
// internal helpers
// ---------------------------------------------------------------------------

func shallowCopyMap(m map[string]any) map[string]any {
	out := make(map[string]any, len(m))
	for k, v := range m {
		out[k] = v
	}
	return out
}
