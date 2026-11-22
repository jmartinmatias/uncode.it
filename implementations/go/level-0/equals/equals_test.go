package equals

import (
	"math"
	"testing"
)

func TestEquals(t *testing.T) {
	tests := []struct {
		name string
		a, b any
		want bool
	}{
		{"S1: Same number", 42, 42, true},
		{"S2: Different numbers", 42, 43, false},
		{"S3: Same string", "hello", "hello", true},
		{"S4: null equals null", nil, nil, true},
		{"S5: NaN equals NaN", math.NaN(), math.NaN(), true},
		{"S6: Different types", 42, "42", false},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			got := Equals(tt.a, tt.b)
			if got != tt.want {
				t.Errorf("Equals(%v, %v) = %v, want %v", tt.a, tt.b, got, tt.want)
			}
		})
	}
}

func TestEqualsTo(t *testing.T) {
	t.Run("S7a: equalsTo(5)(5) → true", func(t *testing.T) {
		isFive := EqualsTo(5)
		if !isFive(5) {
			t.Errorf("EqualsTo(5)(5) = false, want true")
		}
	})
	t.Run("S7b: equalsTo(5)(3) → false", func(t *testing.T) {
		isFive := EqualsTo(5)
		if isFive(3) {
			t.Errorf("EqualsTo(5)(3) = true, want false")
		}
	})
}

func TestDeepEquals(t *testing.T) {
	t.Run("S8a: deepEquals — flat maps equal", func(t *testing.T) {
		a := map[string]int{"a": 1, "b": 2}
		b := map[string]int{"a": 1, "b": 2}
		if !DeepEquals(a, b) {
			t.Errorf("DeepEquals({a:1,b:2}, {a:1,b:2}) = false, want true")
		}
	})

	t.Run("S8b: deepEquals — flat maps unequal", func(t *testing.T) {
		a := map[string]int{"a": 1, "b": 2}
		c := map[string]int{"a": 1, "b": 3}
		if DeepEquals(a, c) {
			t.Errorf("DeepEquals({a:1,b:2}, {a:1,b:3}) = true, want false")
		}
	})

	t.Run("S9a: deepEquals — nested equal", func(t *testing.T) {
		a := map[string]any{"a": map[string]any{"b": map[string]int{"c": 1}}}
		b := map[string]any{"a": map[string]any{"b": map[string]int{"c": 1}}}
		if !DeepEquals(a, b) {
			t.Errorf("DeepEquals nested equal: got false, want true")
		}
	})

	t.Run("S9b: deepEquals — nested unequal", func(t *testing.T) {
		a := map[string]any{"a": map[string]any{"b": map[string]int{"c": 1}}}
		c := map[string]any{"a": map[string]any{"b": map[string]int{"c": 2}}}
		if DeepEquals(a, c) {
			t.Errorf("DeepEquals nested unequal: got true, want false")
		}
	})

	t.Run("S10a: deepEquals — slices equal", func(t *testing.T) {
		if !DeepEquals([]int{1, 2, 3}, []int{1, 2, 3}) {
			t.Errorf("DeepEquals([1,2,3], [1,2,3]) = false, want true")
		}
	})

	t.Run("S10b: deepEquals — slices unequal length", func(t *testing.T) {
		if DeepEquals([]int{1, 2, 3}, []int{1, 2}) {
			t.Errorf("DeepEquals([1,2,3], [1,2]) = true, want false")
		}
	})

	t.Run("S11: deepEquals — circular reference (must not infinite loop)", func(t *testing.T) {
		a := map[string]any{"x": 1}
		a["self"] = a
		b := map[string]any{"x": 1}
		b["self"] = b
		// Just must not panic or infinite loop
		_ = DeepEquals(a, b)
	})
}

func TestEqualsToComposable(t *testing.T) {
	t.Run("S12: equalsTo composable — filter", func(t *testing.T) {
		isZero := EqualsTo(0)
		nums := []int{0, 1, 0, 2}
		result := []int{}
		for _, n := range nums {
			if isZero(n) {
				result = append(result, n)
			}
		}
		if len(result) != 2 {
			t.Errorf("filter by equalsTo(0) on [0,1,0,2] = %v, want [0 0]", result)
		}
	})
}

// Rules proved in proofs/lean (deepEq_*), checked against this code
func TestLeanDeepEqualsRules(t *testing.T) {
	nan := math.NaN()
	vals := []any{1, 1.0, true, false, 0, 0.0, nan, "1", nil}
	for _, a := range vals {
		for _, b := range vals {
			if DeepEquals(a, b) != Equals(a, b) {
				t.Errorf("deepEq_agrees_with_equals: DeepEquals(%v,%v)=%v, Equals=%v", a, b, DeepEquals(a, b), Equals(a, b))
			}
		}
	}
	objs := []any{
		map[string]any{"a": 1}, map[string]any{"a": 1, "b": 2},
		[]any{1, []any{2}}, map[string]any{"x": []any{nan}}, nil, "s",
	}
	for _, a := range objs {
		for _, b := range objs {
			if DeepEquals(a, b) != DeepEquals(b, a) {
				t.Errorf("deepEq_symmetric fails for %v and %v", a, b)
			}
		}
	}
	if DeepEquals(map[string]any{"a": 1}, map[string]any{"a": 1, "b": 2}) || DeepEquals(map[string]any{"a": 1, "b": 2}, map[string]any{"a": 1}) {
		t.Error("deepEq_extra_key: an extra key on either side must not be equal")
	}
	if !DeepEquals(map[string]any{"x": []any{nan}}, map[string]any{"x": []any{nan}}) {
		t.Error("deepEq_nan_inside_a_list: NaN inside a list must be equal")
	}
}
