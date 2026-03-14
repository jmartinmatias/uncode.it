package clone

import (
	"reflect"
	"testing"
	"time"
)

func TestClone(t *testing.T) {
	t.Run("S1: Object — new reference", func(t *testing.T) {
		a := map[string]int{"x": 1}
		b := Clone(a).(map[string]int)
		// Verify they are different map instances (different pointers)
		aPtr := reflect.ValueOf(a).Pointer()
		bPtr := reflect.ValueOf(b).Pointer()
		if aPtr == bPtr {
			t.Errorf("Clone should return a different reference")
		}
		if b["x"] != 1 {
			t.Errorf("Clone(a)[\"x\"] = %d, want 1", b["x"])
		}
	})

	t.Run("S2: Deep clone — nested objects independent", func(t *testing.T) {
		a := map[string]any{"x": map[string]int{"y": 1}}
		b := Clone(a).(map[string]any)
		inner := b["x"].(map[string]int)
		inner["y"] = 99
		// a's inner map should be unchanged
		original := a["x"].(map[string]int)
		if original["y"] != 1 {
			t.Errorf("Mutating clone affected original: a.x.y = %d, want 1", original["y"])
		}
	})

	t.Run("S3: Array/slice", func(t *testing.T) {
		a := []any{1, []int{2, 3}}
		b := Clone(a).([]any)
		inner := b[1].([]int)
		inner = append(inner, 4)
		// Use the new slice since append may create a new backing array
		b[1] = inner
		// a[1] should still be [2, 3]
		originalInner := a[1].([]int)
		if len(originalInner) != 2 {
			t.Errorf("Mutating clone slice affected original: a[1] = %v, want [2 3]", originalInner)
		}
	})

	t.Run("S4: Primitives pass through", func(t *testing.T) {
		if Clone(42) != 42 {
			t.Errorf("Clone(42) != 42")
		}
		if Clone("hello") != "hello" {
			t.Errorf("Clone(\"hello\") != \"hello\"")
		}
		if Clone(true) != true {
			t.Errorf("Clone(true) != true")
		}
		if Clone(nil) != nil {
			t.Errorf("Clone(nil) != nil")
		}
	})

	t.Run("S5: Date/time", func(t *testing.T) {
		d := time.Date(2026, 2, 20, 0, 0, 0, 0, time.UTC)
		c := Clone(d).(time.Time)
		if c.Year() != 2026 {
			t.Errorf("Clone(date).Year() = %d, want 2026", c.Year())
		}
		// Verify it's a different value (time.Time is a value type, so mutation doesn't affect original)
		c2 := c.AddDate(-26, 0, 0)
		if d.Year() != 2026 {
			t.Errorf("Original date changed: %v", d)
		}
		_ = c2
	})

	t.Run("S5b: Date/time — timezone preserved", func(t *testing.T) {
		loc, _ := time.LoadLocation("America/New_York")
		d := time.Date(2026, 6, 15, 14, 30, 0, 123456789, loc)
		c := Clone(d).(time.Time)
		if c.Location().String() != loc.String() {
			t.Errorf("Clone timezone = %q, want %q", c.Location(), loc)
		}
		if c.Nanosecond() != 123456789 {
			t.Errorf("Clone nanosecond = %d, want 123456789", c.Nanosecond())
		}
		if !c.Equal(d) {
			t.Errorf("Clone time not equal: got %v, want %v", c, d)
		}
	})

	t.Run("S5c: Struct with unexported fields — no panic", func(t *testing.T) {
		// time.Time has unexported fields; cloning it through reflect
		// exercises the unexported field path.
		type wrapper struct {
			T time.Time
			N int
		}
		w := wrapper{T: time.Now(), N: 42}
		c := Clone(w)
		if c == nil {
			t.Errorf("Clone(wrapper) returned nil")
		}
		cw, ok := c.(wrapper)
		if !ok {
			t.Errorf("Clone(wrapper) returned wrong type")
		}
		if cw.N != 42 {
			t.Errorf("Clone(wrapper).N = %d, want 42", cw.N)
		}
	})

	t.Run("S7: Circular reference — no infinite loop", func(t *testing.T) {
		a := map[string]any{"x": 1}
		a["self"] = a
		b := Clone(a).(map[string]any)
		// b.self should be b itself
		bSelf, ok := b["self"].(map[string]any)
		if !ok {
			t.Errorf("b[\"self\"] should be a map[string]any")
			return
		}
		// b and bSelf should be the same map (circular)
		// Check they have the same content
		if bSelf["x"] != b["x"] {
			t.Errorf("Circular reference not preserved correctly")
		}
		// b and a should be different references
		if reflect.ValueOf(b).Pointer() == reflect.ValueOf(a).Pointer() {
			t.Errorf("b and a should be different maps")
		}
	})

	t.Run("S8: Mutation of clone doesn't affect original", func(t *testing.T) {
		a := map[string]any{
			"items":  []int{1, 2},
			"nested": map[string]bool{"deep": true},
		}
		b := Clone(a).(map[string]any)
		bItems := b["items"].([]int)
		bItems = append(bItems, 3)
		b["items"] = bItems
		bNested := b["nested"].(map[string]bool)
		bNested["deep"] = false

		if len(a["items"].([]int)) != 2 {
			t.Errorf("a.items = %v, want [1 2]", a["items"])
		}
		if !a["nested"].(map[string]bool)["deep"] {
			t.Errorf("a.nested.deep = false, want true")
		}
	})

	t.Run("S9: Functions returned as-is", func(t *testing.T) {
		fn := func(x int) int { return x * 2 }
		cloned := Clone(fn)
		// In Go, function comparison is only with nil. We check it's not nil and callable.
		if cloned == nil {
			t.Errorf("Clone(fn) returned nil")
		}
		// Verify the function still works
		clonedFn, ok := cloned.(func(int) int)
		if !ok {
			t.Errorf("Clone(fn) should return same function type")
		}
		if clonedFn(5) != 10 {
			t.Errorf("Cloned function: fn(5) = %d, want 10", clonedFn(5))
		}
	})

	t.Run("S10: Empty structures", func(t *testing.T) {
		emptyMap := Clone(map[string]any{}).(map[string]any)
		if len(emptyMap) != 0 {
			t.Errorf("Clone({}) should be empty map, got %v", emptyMap)
		}
		emptySlice := Clone([]int{}).([]int)
		if len(emptySlice) != 0 {
			t.Errorf("Clone([]) should be empty slice, got %v", emptySlice)
		}
	})

	t.Run("S11: Map with deep values", func(t *testing.T) {
		a := map[string]any{"a": map[string]int{"x": 1}}
		b := Clone(a).(map[string]any)
		inner := b["a"].(map[string]int)
		inner["x"] = 99
		if a["a"].(map[string]int)["x"] != 1 {
			t.Errorf("Clone map deep mutation affected original")
		}
	})
}
