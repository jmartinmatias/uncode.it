package reduce

import (
	"errors"
	"testing"
)

func TestReduce(t *testing.T) {
	t.Run("S1: Sum with initial value", func(t *testing.T) {
		fn := Reduce(func(acc int, x int, _ int) int { return acc + x }, 0)
		result := fn([]int{1, 2, 3, 4})
		if result != 10 {
			t.Errorf("expected 10, got %d", result)
		}
	})

	t.Run("S2: Sum without initial value", func(t *testing.T) {
		fn := ReduceNoInit(func(acc int, x int, _ int) int { return acc + x })
		result, err := fn([]int{1, 2, 3, 4})
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if result != 10 {
			t.Errorf("expected 10, got %d", result)
		}
	})

	t.Run("S3: String concatenation", func(t *testing.T) {
		fn := Reduce(func(acc string, x string, _ int) string { return acc + x }, "")
		result := fn([]string{"a", "b", "c"})
		if result != "abc" {
			t.Errorf("expected abc, got %s", result)
		}
	})

	t.Run("S4: Build object from array", func(t *testing.T) {
		fn := Reduce(func(acc map[string]bool, x string, _ int) map[string]bool {
			newAcc := make(map[string]bool)
			for k, v := range acc {
				newAcc[k] = v
			}
			newAcc[x] = true
			return newAcc
		}, map[string]bool{})
		result := fn([]string{"a", "b"})
		if !result["a"] || !result["b"] {
			t.Errorf("expected {a:true, b:true}, got %v", result)
		}
	})

	t.Run("S5: Empty array with initial value — returns initial", func(t *testing.T) {
		fn := Reduce(func(acc int, x int, _ int) int { return acc + x }, 0)
		result := fn([]int{})
		if result != 0 {
			t.Errorf("expected 0, got %d", result)
		}
	})

	t.Run("S6: Empty array without initial value — returns error", func(t *testing.T) {
		fn := ReduceNoInit(func(acc int, x int, _ int) int { return acc + x })
		_, err := fn([]int{})
		if err == nil {
			t.Error("expected error for empty slice with no initial value")
		}
		if !errors.Is(err, ErrEmptyCollection) {
			t.Errorf("expected ErrEmptyCollection, got %v", err)
		}
	})

	t.Run("S7: Single element, no initial value — returns element", func(t *testing.T) {
		fn := ReduceNoInit(func(acc int, x int, _ int) int { return acc + x })
		result, err := fn([]int{42})
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if result != 42 {
			t.Errorf("expected 42, got %d", result)
		}
	})

	t.Run("S8: Single element with initial value — calls reducer once", func(t *testing.T) {
		fn := Reduce(func(acc int, x int, _ int) int { return acc + x }, 10)
		result := fn([]int{5})
		if result != 15 {
			t.Errorf("expected 15, got %d", result)
		}
	})

	t.Run("S9: Index passed to reducer", func(t *testing.T) {
		// reduce((acc, x, i) => acc + i, 0)([10, 20, 30]) → 0 + 1 + 2 = 3
		fn := Reduce(func(acc int, _ int, i int) int { return acc + i }, 0)
		result := fn([]int{10, 20, 30})
		if result != 3 {
			t.Errorf("expected 3, got %d", result)
		}
	})

	t.Run("S11: Does not mutate original", func(t *testing.T) {
		arr := []int{1, 2, 3}
		fn := Reduce(func(acc int, x int, _ int) int { return acc + x }, 0)
		fn(arr)
		expected := []int{1, 2, 3}
		for i, v := range expected {
			if arr[i] != v {
				t.Errorf("input mutated at index %d", i)
			}
		}
	})

	t.Run("S12: Reducer panics — reduce panics", func(t *testing.T) {
		defer func() {
			if r := recover(); r == nil {
				t.Error("expected panic when reducer panics")
			}
		}()
		fn := Reduce(func(acc int, x int, _ int) int {
			if x == 2 {
				panic("boom")
			}
			return acc + x
		}, 0)
		fn([]int{1, 2, 3})
	})

	t.Run("S10: Composable in pipe", func(t *testing.T) {
		// pipe(filter(x => x > 1), reduce((a, x) => a + x, 0))([1, 2, 3]) → 5
		// Simulate with inline calls
		input := []int{1, 2, 3}
		// Filter
		filtered := []int{}
		for _, v := range input {
			if v > 1 {
				filtered = append(filtered, v)
			}
		}
		sumFn := Reduce(func(acc int, x int, _ int) int { return acc + x }, 0)
		result := sumFn(filtered)
		if result != 5 {
			t.Errorf("expected 5, got %d", result)
		}
	})
}

func TestReduceRight(t *testing.T) {
	t.Run("ReduceRight builds string right-to-left", func(t *testing.T) {
		fn := ReduceRight(func(acc string, x string, _ int) string { return acc + x }, "")
		result := fn([]string{"a", "b", "c"})
		// right-to-left: start with "", then c→"c", then b→"cb", then a→"cba"
		if result != "cba" {
			t.Errorf("expected cba, got %s", result)
		}
	})

	t.Run("ReduceRight empty slice returns initial", func(t *testing.T) {
		fn := ReduceRight(func(acc int, x int, _ int) int { return acc + x }, 99)
		result := fn([]int{})
		if result != 99 {
			t.Errorf("expected 99, got %d", result)
		}
	})
}
