package loop

import (
	"fmt"
	"testing"
)

func TestMapOver(t *testing.T) {
	t.Run("S1: Basic mapOver", func(t *testing.T) {
		fn := MapOver(func(x int, _ int) int { return x * 2 })
		result := fn([]int{1, 2, 3})
		expected := []int{2, 4, 6}
		for i, v := range expected {
			if result[i] != v {
				t.Errorf("index %d: expected %d, got %d", i, v, result[i])
			}
		}
	})

	t.Run("S2: mapOver empty array", func(t *testing.T) {
		fn := MapOver(func(x int, _ int) int { return x * 2 })
		result := fn([]int{})
		if len(result) != 0 {
			t.Errorf("expected empty, got %v", result)
		}
	})

	t.Run("S3: mapOver with index", func(t *testing.T) {
		fn := MapOver(func(x string, i int) string {
			return fmt.Sprintf("%d:%s", i, x)
		})
		result := fn([]string{"a", "b"})
		expected := []string{"0:a", "1:b"}
		for i, v := range expected {
			if result[i] != v {
				t.Errorf("index %d: expected %s, got %s", i, v, result[i])
			}
		}
	})

	t.Run("S10: Does not mutate input array", func(t *testing.T) {
		arr := []int{1, 2, 3}
		fn := MapOver(func(x int, _ int) int { return x * 2 })
		fn(arr)
		expected := []int{1, 2, 3}
		for i, v := range expected {
			if arr[i] != v {
				t.Errorf("input was mutated at index %d", i)
			}
		}
	})
}

func TestFilterBy(t *testing.T) {
	t.Run("S4: filterBy basic", func(t *testing.T) {
		fn := FilterBy(func(x int, _ int) bool { return x > 2 })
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

	t.Run("S5: filterBy none match", func(t *testing.T) {
		fn := FilterBy(func(x int, _ int) bool { return x > 100 })
		result := fn([]int{1, 2, 3})
		if len(result) != 0 {
			t.Errorf("expected empty, got %v", result)
		}
	})
}

func TestReduceInto(t *testing.T) {
	t.Run("S6: reduceInto sum", func(t *testing.T) {
		fn := ReduceInto(func(acc int, x int, _ int) int { return acc + x }, 0)
		result := fn([]int{1, 2, 3})
		if result != 6 {
			t.Errorf("expected 6, got %d", result)
		}
	})

	t.Run("S7: reduceInto with objects", func(t *testing.T) {
		type kv struct {
			key string
			val int
		}
		fn := ReduceInto(func(acc map[string]int, item kv, _ int) map[string]int {
			result := make(map[string]int)
			for k, v := range acc {
				result[k] = v
			}
			result[item.key] = item.val
			return result
		}, map[string]int{})
		result := fn([]kv{{key: "a", val: 1}})
		if result["a"] != 1 {
			t.Errorf("expected {a:1}, got %v", result)
		}
	})
}

func TestIterateUntil(t *testing.T) {
	t.Run("S8: iterateUntil — countdown", func(t *testing.T) {
		fn := IterateUntil(
			func(n int) int { return n - 1 },
			func(n int) bool { return n <= 0 },
		)
		result := fn(5)
		if result != 0 {
			t.Errorf("expected 0, got %d", result)
		}
	})

	t.Run("S9: iterateUntil — safety limit", func(t *testing.T) {
		fn := IterateUntil(
			func(n int) int { return n + 1 },
			func(n int) bool { return false },
			100,
		)
		result := fn(0)
		// After 100 iterations from 0, state should be 100
		if result != 100 {
			t.Errorf("expected 100, got %d", result)
		}
	})

	t.Run("Done immediately returns initial", func(t *testing.T) {
		fn := IterateUntil(
			func(n int) int { return n + 1 },
			func(n int) bool { return true }, // always done
		)
		result := fn(42)
		if result != 42 {
			t.Errorf("expected 42, got %d", result)
		}
	})
}

func TestCurried(t *testing.T) {
	t.Run("S11: Curried — pipe compatible", func(t *testing.T) {
		// Simulate pipe(filterBy(x => x > 0), mapOver(x => x * 2))([-1, 2, 3]) → [4, 6]
		filterPos := FilterBy(func(x int, _ int) bool { return x > 0 })
		doubler := MapOver(func(x int, _ int) int { return x * 2 })

		input := []int{-1, 2, 3}
		filtered := filterPos(input)
		result := doubler(filtered)
		expected := []int{4, 6}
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

// Spec S13 and S14: the rules proved in Lean (23 Nov 2026).
func TestProvedRules(t *testing.T) {
	t.Run("spec S13: the reporting form says how it ended", func(t *testing.T) {
		fin := IterateUntilReport(func(n int) int { return n - 1 }, func(n int) bool { return n <= 0 }, 100)(5)
		gaveUp := IterateUntilReport(func(n int) int { return n + 1 }, func(int) bool { return false }, 100)(0)
		if fin.State != 0 || !fin.Done || fin.Steps != 5 || gaveUp.State != 100 || gaveUp.Done || gaveUp.Steps != 100 {
			t.Fatalf("%+v %+v", fin, gaveUp)
		}
	})
	t.Run("spec S14: a state that already satisfies the condition is not stepped", func(t *testing.T) {
		steps := 0
		got := IterateUntil(func(n int) int { steps++; return n + 1 }, func(int) bool { return true })(7)
		if got != 7 || steps != 0 {
			t.Fatalf("got %d after %d steps", got, steps)
		}
	})
	t.Run("the plain form and the reporting form agree on the state", func(t *testing.T) {
		step, done := func(n int) int { return n * 2 }, func(n int) bool { return n > 50 }
		if IterateUntil(step, done, 20)(1) != IterateUntilReport(step, done, 20)(1).State {
			t.Fatal("they differ")
		}
	})
}
