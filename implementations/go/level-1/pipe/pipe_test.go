package pipe

import (
	"fmt"
	"testing"
)

func TestPipe(t *testing.T) {
	t.Run("S1: Two functions", func(t *testing.T) {
		// pipe(x => x + 1, x => x * 2)(5) → 12
		fn := Pipe(
			func(x any) any { return x.(int) + 1 },
			func(x any) any { return x.(int) * 2 },
		)
		result := fn(5)
		if result != 12 {
			t.Errorf("expected 12, got %v", result)
		}
	})

	t.Run("S3: Single function", func(t *testing.T) {
		fn := Pipe(
			func(x any) any { return x.(int) * 2 },
		)
		result := fn(5)
		if result != 10 {
			t.Errorf("expected 10, got %v", result)
		}
	})

	t.Run("S4: Empty pipe (identity)", func(t *testing.T) {
		fn := Pipe()
		result := fn(5)
		if result != 5 {
			t.Errorf("expected 5, got %v", result)
		}
	})

	t.Run("S6: Functions with different types at each stage", func(t *testing.T) {
		// pipe(n => ({ value: n }), obj => obj.value > 0, b => b ? "yes" : "no")(5) → "yes"
		type box struct{ value int }
		fn := Pipe(
			func(x any) any { return box{value: x.(int)} },
			func(x any) any { return x.(box).value > 0 },
			func(x any) any {
				if x.(bool) {
					return "yes"
				}
				return "no"
			},
		)
		result := fn(5)
		if result != "yes" {
			t.Errorf("expected yes, got %v", result)
		}
	})

	t.Run("S7: Does not execute eagerly", func(t *testing.T) {
		executed := false
		_ = Pipe(
			func(x any) any { executed = true; return x },
		)
		if executed {
			t.Error("pipe should not execute until called")
		}
	})

	t.Run("S8: Left-to-right (not right-to-left)", func(t *testing.T) {
		fn := Pipe(
			func(x any) any { return x.(string) + "A" },
			func(x any) any { return x.(string) + "B" },
		)
		result := fn("")
		if result != "AB" {
			t.Errorf("expected AB, got %v", result)
		}
	})

	t.Run("S11: Error propagation — panic stops chain", func(t *testing.T) {
		called := false
		fn := Pipe(
			func(x any) any { panic("boom") },
			func(x any) any { called = true; return x },
		)
		defer func() {
			if r := recover(); r == nil {
				t.Error("expected panic")
			}
			if called {
				t.Error("second function should not have been called")
			}
		}()
		fn(1)
	})

	t.Run("S12: Large chain (8 functions)", func(t *testing.T) {
		add1 := func(x any) any { return x.(int) + 1 }
		fn := Pipe(add1, add1, add1, add1, add1, add1, add1, add1)
		result := fn(0)
		if result != 8 {
			t.Errorf("expected 8, got %v", result)
		}
	})
}

func TestPipeTyped(t *testing.T) {
	t.Run("S2: Three functions with int", func(t *testing.T) {
		fn := PipeTyped(
			func(x int) int { return x + 1 },
			func(x int) int { return x * 2 },
			func(x int) int { return x - 3 },
		)
		// (5+1)*2-3 = 9
		result := fn(5)
		if result != 9 {
			t.Errorf("expected 9, got %v", result)
		}
	})

	t.Run("S5: Type flows through chain (string→string)", func(t *testing.T) {
		fn := PipeTyped(
			func(s string) string { return s + "!" },
			func(s string) string { return fmt.Sprintf("[%s]", s) },
		)
		result := fn("hello")
		if result != "[hello!]" {
			t.Errorf("expected [hello!], got %v", result)
		}
	})

	t.Run("Empty PipeTyped is identity", func(t *testing.T) {
		fn := PipeTyped[int]()
		result := fn(42)
		if result != 42 {
			t.Errorf("expected 42, got %v", result)
		}
	})
}
