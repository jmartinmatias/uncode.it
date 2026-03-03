package mapfn

import (
	"fmt"
	"testing"
)

func TestMap(t *testing.T) {
	t.Run("S1: Basic transformation", func(t *testing.T) {
		fn := MapSimple(func(x int) int { return x * 2 })
		result := fn([]int{1, 2, 3})
		expected := []int{2, 4, 6}
		if len(result) != len(expected) {
			t.Fatalf("expected %v, got %v", expected, result)
		}
		for i, v := range expected {
			if result[i] != v {
				t.Errorf("index %d: expected %d, got %d", i, v, result[i])
			}
		}
	})

	t.Run("S2: Type change — int to string", func(t *testing.T) {
		fn := MapSimple(func(x int) string { return fmt.Sprintf("%d", x) })
		result := fn([]int{1, 2, 3})
		expected := []string{"1", "2", "3"}
		if len(result) != len(expected) {
			t.Fatalf("expected %v, got %v", expected, result)
		}
		for i, v := range expected {
			if result[i] != v {
				t.Errorf("index %d: expected %s, got %s", i, v, result[i])
			}
		}
	})

	t.Run("S3: Empty array", func(t *testing.T) {
		fn := MapSimple(func(x int) int { return x * 2 })
		result := fn([]int{})
		if len(result) != 0 {
			t.Errorf("expected empty slice, got %v", result)
		}
	})

	t.Run("S4: Single element", func(t *testing.T) {
		fn := MapSimple(func(x int) int { return x + 1 })
		result := fn([]int{5})
		if len(result) != 1 || result[0] != 6 {
			t.Errorf("expected [6], got %v", result)
		}
	})

	t.Run("S5: Preserves order", func(t *testing.T) {
		fn := MapSimple(func(s string) string {
			if len(s) > 0 {
				return string([]byte{s[0] - 32}) + s[1:] // simple uppercase first char
			}
			return s
		})
		result := fn([]string{"c", "a", "b"})
		expected := []string{"C", "A", "B"}
		if len(result) != len(expected) {
			t.Fatalf("expected %v, got %v", expected, result)
		}
		for i, v := range expected {
			if result[i] != v {
				t.Errorf("index %d: expected %s, got %s", i, v, result[i])
			}
		}
	})

	t.Run("S6: Index as second argument", func(t *testing.T) {
		fn := Map(func(x string, i int) string { return fmt.Sprintf("%d:%s", i, x) })
		result := fn([]string{"a", "b", "c"})
		expected := []string{"0:a", "1:b", "2:c"}
		if len(result) != len(expected) {
			t.Fatalf("expected %v, got %v", expected, result)
		}
		for i, v := range expected {
			if result[i] != v {
				t.Errorf("index %d: expected %s, got %s", i, v, result[i])
			}
		}
	})

	t.Run("S7: Does not mutate original", func(t *testing.T) {
		arr := []int{1, 2, 3}
		fn := MapSimple(func(x int) int { return x * 2 })
		fn(arr)
		expected := []int{1, 2, 3}
		for i, v := range expected {
			if arr[i] != v {
				t.Errorf("input mutated at index %d: expected %d, got %d", i, v, arr[i])
			}
		}
	})

	t.Run("S8: Fn panics — map panics, no partial results", func(t *testing.T) {
		defer func() {
			if r := recover(); r == nil {
				t.Error("expected panic when fn panics")
			}
		}()
		fn := Map(func(x int, _ int) int {
			if x == 2 {
				panic("boom")
			}
			return x
		})
		fn([]int{1, 2, 3})
	})

	t.Run("S9: Composable in pipe", func(t *testing.T) {
		// pipe(map(x => x + 1), map(x => x * 2))([1, 2, 3]) → [4, 6, 8]
		addOne := MapSimple(func(x int) int { return x + 1 })
		double := MapSimple(func(x int) int { return x * 2 })
		result := double(addOne([]int{1, 2, 3}))
		expected := []int{4, 6, 8}
		if len(result) != len(expected) {
			t.Fatalf("expected %v, got %v", expected, result)
		}
		for i, v := range expected {
			if result[i] != v {
				t.Errorf("index %d: expected %d, got %d", i, v, result[i])
			}
		}
	})

	t.Run("S10: Objects in, objects out", func(t *testing.T) {
		type item struct {
			id   int
			done bool
		}
		fn := MapSimple(func(x item) item { return item{id: x.id, done: true} })
		result := fn([]item{{id: 1}, {id: 2}})
		if len(result) != 2 {
			t.Fatalf("expected 2 items, got %d", len(result))
		}
		for i, v := range result {
			if !v.done {
				t.Errorf("index %d: done should be true", i)
			}
		}
		if result[0].id != 1 || result[1].id != 2 {
			t.Errorf("ids mismatch: %v", result)
		}
	})

	t.Run("S12: Large collection (1000 elements)", func(t *testing.T) {
		input := make([]int, 1000)
		for i := range input {
			input[i] = i
		}
		fn := MapSimple(func(x int) int { return x + 1 })
		result := fn(input)
		if len(result) != 1000 {
			t.Fatalf("expected 1000 elements, got %d", len(result))
		}
		for i, v := range result {
			if v != i+1 {
				t.Errorf("index %d: expected %d, got %d", i, i+1, v)
			}
		}
	})
}
