package merge

import (
	"strings"
	"testing"
)

func TestMerge(t *testing.T) {
	t.Run("S1: Simple object merge", func(t *testing.T) {
		result := Merge(
			map[string]any{"a": 1},
			map[string]any{"b": 2},
		)
		if result["a"] != 1 || result["b"] != 2 {
			t.Errorf("expected {a:1, b:2}, got %v", result)
		}
	})

	t.Run("S2: Object conflict — right wins", func(t *testing.T) {
		result := Merge(
			map[string]any{"a": 1},
			map[string]any{"a": 2},
		)
		if result["a"] != 2 {
			t.Errorf("expected a=2, got %v", result["a"])
		}
	})

	t.Run("S3: Deep merge", func(t *testing.T) {
		result := Merge(
			map[string]any{"a": map[string]any{"x": 1, "y": 2}},
			map[string]any{"a": map[string]any{"y": 3, "z": 4}},
		)
		inner, ok := result["a"].(map[string]any)
		if !ok {
			t.Fatalf("expected nested map, got %T", result["a"])
		}
		if inner["x"] != 1 {
			t.Errorf("expected x=1, got %v", inner["x"])
		}
		if inner["y"] != 3 {
			t.Errorf("expected y=3 (right wins), got %v", inner["y"])
		}
		if inner["z"] != 4 {
			t.Errorf("expected z=4, got %v", inner["z"])
		}
	})

	t.Run("S5: Three-way merge via MergeAll", func(t *testing.T) {
		result := MergeAll(
			map[string]any{"a": 1},
			map[string]any{"b": 2},
			map[string]any{"c": 3},
		)
		if result["a"] != 1 || result["b"] != 2 || result["c"] != 3 {
			t.Errorf("expected {a:1, b:2, c:3}, got %v", result)
		}
	})

	t.Run("S6: Three-way conflict — rightmost wins", func(t *testing.T) {
		result := MergeAll(
			map[string]any{"a": 1},
			map[string]any{"a": 2},
			map[string]any{"a": 3},
		)
		if result["a"] != 3 {
			t.Errorf("expected a=3, got %v", result["a"])
		}
	})

	t.Run("S7: Nil/undefined skipped in MergeAll", func(t *testing.T) {
		result := MergeAll(
			map[string]any{"a": 1},
			nil,
			map[string]any{"b": 2},
		)
		if result["a"] != 1 || result["b"] != 2 {
			t.Errorf("expected {a:1, b:2}, got %v", result)
		}
	})

	t.Run("S8: Does not mutate inputs", func(t *testing.T) {
		a := map[string]any{"x": 1}
		b := map[string]any{"y": 2}
		_ = Merge(a, b)
		if _, exists := a["y"]; exists {
			t.Error("a was mutated")
		}
		if _, exists := b["x"]; exists {
			t.Error("b was mutated")
		}
		if a["x"] != 1 {
			t.Error("a[x] was changed")
		}
		if b["y"] != 2 {
			t.Error("b[y] was changed")
		}
	})

	t.Run("S9: Arrays inside objects are replaced, not merged", func(t *testing.T) {
		result := Merge(
			map[string]any{"items": []int{1, 2}},
			map[string]any{"items": []int{3, 4}},
		)
		items, ok := result["items"].([]int)
		if !ok {
			t.Fatalf("expected []int, got %T", result["items"])
		}
		if len(items) != 2 || items[0] != 3 || items[1] != 4 {
			t.Errorf("expected [3,4] (replaced), got %v", items)
		}
	})

	t.Run("S11: Empty inputs", func(t *testing.T) {
		r1 := Merge(map[string]any{}, map[string]any{"a": 1})
		if r1["a"] != 1 {
			t.Errorf("expected {a:1}, got %v", r1)
		}
	})

	t.Run("S12: Deeply nested (3+ levels)", func(t *testing.T) {
		result := Merge(
			map[string]any{"a": map[string]any{"b": map[string]any{"c": 1}}},
			map[string]any{"a": map[string]any{"b": map[string]any{"d": 2}}},
		)
		a, _ := result["a"].(map[string]any)
		b, _ := a["b"].(map[string]any)
		if b["c"] != 1 {
			t.Errorf("expected c=1, got %v", b["c"])
		}
		if b["d"] != 2 {
			t.Errorf("expected d=2, got %v", b["d"])
		}
	})
}

func TestMergeArrays(t *testing.T) {
	t.Run("S4: Array concatenation", func(t *testing.T) {
		result := MergeArrays([]int{1, 2}, []int{3, 4})
		expected := []int{1, 2, 3, 4}
		if len(result) != len(expected) {
			t.Fatalf("expected %v, got %v", expected, result)
		}
		for i, v := range expected {
			if result[i] != v {
				t.Errorf("index %d: expected %d, got %d", i, v, result[i])
			}
		}
	})

	t.Run("S11: Empty array merge", func(t *testing.T) {
		result := MergeArrays([]int{}, []int{1, 2})
		if len(result) != 2 || result[0] != 1 || result[1] != 2 {
			t.Errorf("expected [1,2], got %v", result)
		}
	})
}

func TestMergeAny(t *testing.T) {
	t.Run("S10: Mismatched types — returns error", func(t *testing.T) {
		_, err := MergeAny(map[string]any{"a": 1}, []int{1, 2})
		if err == nil {
			t.Error("expected TypeError")
		}
		if !strings.Contains(err.Error(), "TypeError") {
			t.Errorf("expected TypeError message, got %v", err)
		}
	})

	t.Run("Nil inputs handled", func(t *testing.T) {
		result, err := MergeAny(nil, map[string]any{"a": 1})
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		m, ok := result.(map[string]any)
		if !ok || m["a"] != 1 {
			t.Errorf("expected {a:1}, got %v", result)
		}

		result, err = MergeAny(map[string]any{"a": 1}, nil)
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		m, ok = result.(map[string]any)
		if !ok || m["a"] != 1 {
			t.Errorf("expected {a:1}, got %v", result)
		}
	})

	t.Run("Both nil", func(t *testing.T) {
		result, err := MergeAny(nil, nil)
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if result != nil {
			t.Errorf("expected nil, got %v", result)
		}
	})
}

// Spec S13, S14 and S16: the rules proved in Lean (23 Nov 2026). S15 is settled by Go's types.
func TestProvedRules(t *testing.T) {
	t.Run("spec S13: the result shares nothing with the inputs", func(t *testing.T) {
		a := map[string]any{"keep": map[string]any{"x": 1}, "list": []any{1, 2}}
		b := map[string]any{"other": map[string]any{"y": 2}, "arr": []any{map[string]any{"z": 1}}}
		r := Merge(a, b)
		r["keep"].(map[string]any)["x"] = 99
		r["other"].(map[string]any)["y"] = 99
		r["arr"].([]any)[0].(map[string]any)["z"] = 99
		r["list"].([]any)[0] = 99
		if a["keep"].(map[string]any)["x"] != 1 || a["list"].([]any)[0] != 1 ||
			b["other"].(map[string]any)["y"] != 2 || b["arr"].([]any)[0].(map[string]any)["z"] != 1 {
			t.Fatalf("an input changed: %v %v", a, b)
		}
		same, _ := MergeAny(a, nil)
		same.(map[string]any)["added"] = true
		if _, changed := a["added"]; changed {
			t.Fatal("MergeAny(a, nil) handed back a itself")
		}
	})
	t.Run("spec S14: deep merge runs left to right, and the grouping matters", func(t *testing.T) {
		A := map[string]any{"k": map[string]any{"x": 1}}
		B := map[string]any{"k": 5}
		C := map[string]any{"k": map[string]any{"y": 2}}
		left := Merge(Merge(A, B), C)["k"].(map[string]any)
		right := Merge(A, Merge(B, C))["k"].(map[string]any)
		all := MergeAll(A, B, C)["k"].(map[string]any)
		if len(left) != 1 || left["y"] != 2 || len(all) != 1 || len(right) != 2 || right["x"] != 1 || right["y"] != 2 {
			t.Fatalf("left %v all %v right %v", left, all, right)
		}
	})
	t.Run("spec S16: with no key in common the order does not matter", func(t *testing.T) {
		one, two := Merge(map[string]any{"a": 1}, map[string]any{"b": 2}), Merge(map[string]any{"b": 2}, map[string]any{"a": 1})
		if len(one) != 2 || len(two) != 2 || one["a"] != two["a"] || one["b"] != two["b"] {
			t.Fatalf("%v %v", one, two)
		}
	})
}
