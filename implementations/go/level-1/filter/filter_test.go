package filter

import (
	"testing"
)

func TestFilter(t *testing.T) {
	t.Run("S1: Basic filter", func(t *testing.T) {
		fn := Filter(func(x int, _ int) bool { return x > 2 })
		result := fn([]int{1, 2, 3, 4})
		expected := []int{3, 4}
		if len(result) != len(expected) {
			t.Fatalf("expected %v, got %v", expected, result)
		}
		for i, v := range expected {
			if result[i] != v {
				t.Errorf("index %d: expected %d, got %d", i, v, result[i])
			}
		}
	})

	t.Run("S2: No matches", func(t *testing.T) {
		fn := Filter(func(x int, _ int) bool { return x > 10 })
		result := fn([]int{1, 2, 3})
		if len(result) != 0 {
			t.Errorf("expected empty slice, got %v", result)
		}
	})

	t.Run("S3: All match — returns new slice with same elements", func(t *testing.T) {
		fn := Filter(func(x int, _ int) bool { return x > 0 })
		result := fn([]int{1, 2, 3})
		expected := []int{1, 2, 3}
		if len(result) != len(expected) {
			t.Fatalf("expected %v, got %v", expected, result)
		}
		for i, v := range expected {
			if result[i] != v {
				t.Errorf("index %d: expected %d, got %d", i, v, result[i])
			}
		}
	})

	t.Run("S4: Empty array", func(t *testing.T) {
		fn := Filter(func(_ int, _ int) bool { return true })
		result := fn([]int{})
		if len(result) != 0 {
			t.Errorf("expected empty slice, got %v", result)
		}
	})

	t.Run("S5: Preserves order", func(t *testing.T) {
		fn := Filter(func(x int, _ int) bool { return x%2 == 0 })
		result := fn([]int{5, 4, 3, 2, 1})
		expected := []int{4, 2}
		if len(result) != len(expected) {
			t.Fatalf("expected %v, got %v", expected, result)
		}
		for i, v := range expected {
			if result[i] != v {
				t.Errorf("index %d: expected %d, got %d", i, v, result[i])
			}
		}
	})

	t.Run("S7: Index as second argument", func(t *testing.T) {
		fn := Filter(func(_ string, i int) bool { return i%2 == 0 })
		result := fn([]string{"a", "b", "c", "d"})
		expected := []string{"a", "c"}
		if len(result) != len(expected) {
			t.Fatalf("expected %v, got %v", expected, result)
		}
		for i, v := range expected {
			if result[i] != v {
				t.Errorf("index %d: expected %s, got %s", i, v, result[i])
			}
		}
	})

	t.Run("S8: Does not mutate original", func(t *testing.T) {
		arr := []int{1, 2, 3}
		fn := Filter(func(x int, _ int) bool { return x > 1 })
		fn(arr)
		expected := []int{1, 2, 3}
		for i, v := range expected {
			if arr[i] != v {
				t.Errorf("input mutated at index %d", i)
			}
		}
	})

	t.Run("S9: Returns new reference even when all match", func(t *testing.T) {
		arr := []int{1, 2}
		fn := Filter(func(_ int, _ int) bool { return true })
		result := fn(arr)
		// They should not be the same slice header (different backing array)
		// We verify by changing result and checking arr is unaffected
		if len(result) > 0 {
			result[0] = 999
		}
		if arr[0] == 999 {
			t.Error("result shares backing array with input — should be a new slice")
		}
	})

	t.Run("S10: Predicate throws — filter panics", func(t *testing.T) {
		defer func() {
			if r := recover(); r == nil {
				t.Error("expected panic when predicate panics")
			}
		}()
		fn := Filter(func(x int, _ int) bool {
			if x == 2 {
				panic("boom")
			}
			return true
		})
		fn([]int{1, 2, 3})
	})

	t.Run("S12: Objects", func(t *testing.T) {
		type item struct {
			id     int
			active bool
		}
		fn := Filter(func(x item, _ int) bool { return x.active })
		result := fn([]item{{id: 1, active: true}, {id: 2, active: false}})
		if len(result) != 1 || result[0].id != 1 {
			t.Errorf("expected [{id:1, active:true}], got %v", result)
		}
	})
}

func TestFilterSimple(t *testing.T) {
	t.Run("S6: Truthy-style filter", func(t *testing.T) {
		// In Go, truthy means non-zero for each specific type.
		// Test with ints: 0 is falsy, non-zero is truthy.
		fn := FilterSimple(func(x int) bool { return x != 0 })
		result := fn([]int{0, 1, 0, 2})
		expected := []int{1, 2}
		if len(result) != len(expected) {
			t.Fatalf("expected %v, got %v", expected, result)
		}
	})

	t.Run("S11: Composable in pipe", func(t *testing.T) {
		// pipe(filter(x => x > 1), result should be [2, 3])
		filterFn := Filter(func(x int, _ int) bool { return x > 1 })
		result := filterFn([]int{1, 2, 3})
		expected := []int{2, 3}
		if len(result) != len(expected) {
			t.Fatalf("expected %v, got %v", expected, result)
		}
		for i, v := range expected {
			if result[i] != v {
				t.Errorf("index %d: expected %d, got %d", i, v, result[i])
			}
		}
	})
}

// Spec S13: the predicate is called exactly once per element (23 Nov 2026).
// Lean: filter_calls_the_test_once_per_element, filter_first_time_keeps_no_repeats.
func TestProvedRules(t *testing.T) {
	t.Run("spec S13: a predicate that remembers what it has seen", func(t *testing.T) {
		seen := map[int]bool{}
		calls := 0
		firstOfEach := func(x int) bool {
			calls++
			if seen[x] {
				return false
			}
			seen[x] = true
			return true
		}
		got := FilterSimple(firstOfEach)([]int{1, 2, 1, 3, 2})
		if len(got) != 3 || got[0] != 1 || got[1] != 2 || got[2] != 3 || calls != 5 {
			t.Fatalf("got %v after %d calls", got, calls)
		}
	})
	t.Run("no match gives an empty, non-nil slice", func(t *testing.T) {
		got := FilterSimple(func(int) bool { return false })([]int{1, 2})
		if got == nil || len(got) != 0 {
			t.Fatalf("got %v", got)
		}
	})
}
