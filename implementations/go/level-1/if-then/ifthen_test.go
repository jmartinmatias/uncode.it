package ifthen

import (
	"testing"
)

func TestIfThen(t *testing.T) {
	t.Run("S1: Basic true path", func(t *testing.T) {
		fn := IfThen(
			func(x int) bool { return x > 0 },
			func(x int) int { return x * 2 },
		)
		result, ok := fn(5)
		if !ok || result != 10 {
			t.Errorf("expected (10, true), got (%v, %v)", result, ok)
		}
	})

	t.Run("S2: Basic false path with else", func(t *testing.T) {
		fn := IfThen(
			func(x int) bool { return x > 0 },
			func(x int) string { return "positive" },
			func(x int) string { return "negative" },
		)
		result, ok := fn(-3)
		if !ok || result != "negative" {
			t.Errorf("expected (negative, true), got (%v, %v)", result, ok)
		}
	})

	t.Run("S3: False path without else", func(t *testing.T) {
		fn := IfThen(
			func(x int) bool { return x > 0 },
			func(x int) int { return x * 2 },
		)
		result, ok := fn(-1)
		if ok || result != 0 {
			t.Errorf("expected (0, false), got (%v, %v)", result, ok)
		}
	})

	t.Run("S4: Predicate receives exact input", func(t *testing.T) {
		type person struct{ age int }
		fn := IfThen(
			func(obj person) bool { return obj.age >= 18 },
			func(obj person) string { return "adult" },
			func(obj person) string { return "minor" },
		)
		result, ok := fn(person{age: 18})
		if !ok || result != "adult" {
			t.Errorf("expected (adult, true), got (%v, %v)", result, ok)
		}
	})

	t.Run("S5: Does not mutate input", func(t *testing.T) {
		type box struct{ value int }
		input := box{value: 5}
		fn := IfThen(
			func(b box) bool { return b.value > 0 },
			func(b box) box { return box{value: b.value * 2} },
		)
		fn(input)
		if input.value != 5 {
			t.Errorf("input was mutated: expected value=5, got value=%d", input.value)
		}
	})

	t.Run("S6: Composability — output feeds another IfThen", func(t *testing.T) {
		fn1 := IfThen(
			func(x int) bool { return x > 0 },
			func(x int) int { return x * 2 },
		)
		fn2 := IfThen(
			func(x int) bool { return x > 5 },
			func(x int) string { return "big" },
			func(x int) string { return "small" },
		)
		intermediate, _ := fn1(5) // 10
		result, ok := fn2(intermediate)
		if !ok || result != "big" {
			t.Errorf("expected (big, true), got (%v, %v)", result, ok)
		}
	})

	t.Run("S7: Generic types — works with strings", func(t *testing.T) {
		fn := IfThen(
			func(s string) bool { return len(s) > 3 },
			func(s string) string { return s + " (upper)" },
			func(s string) string { return s },
		)
		result, ok := fn("hi")
		if !ok || result != "hi" {
			t.Errorf("expected (hi, true), got (%v, %v)", result, ok)
		}
	})

	t.Run("S8: Generic types — works with arrays", func(t *testing.T) {
		fn := IfThen(
			func(arr []int) bool { return len(arr) > 0 },
			func(arr []int) int { return arr[0] },
			func(arr []int) int { return 0 },
		)
		result, ok := fn([]int{42, 7})
		if !ok || result != 42 {
			t.Errorf("expected (42, true), got (%v, %v)", result, ok)
		}
	})

	t.Run("S9: False predicate takes else branch", func(t *testing.T) {
		fn := IfThen(
			func(_ int) bool { return false },
			func(_ int) string { return "yes" },
			func(_ int) string { return "no" },
		)
		result, ok := fn(0)
		if !ok || result != "no" {
			t.Errorf("expected (no, true), got (%v, %v)", result, ok)
		}
	})

	t.Run("S12: Type safety — int output", func(t *testing.T) {
		fn := IfThen(
			func(_ int) bool { return true },
			func(x int) int { return 42 },
		)
		result, ok := fn(1)
		if !ok || result != 42 {
			t.Errorf("expected (42, true), got (%v, %v)", result, ok)
		}
	})

	t.Run("No match returns zero value", func(t *testing.T) {
		fn := IfThen(
			func(x int) bool { return x > 100 },
			func(x int) string { return "big" },
		)
		result, ok := fn(5)
		if ok || result != "" {
			t.Errorf("expected ('', false), got (%v, %v)", result, ok)
		}
	})
}

// Spec S13 and S14: the rules proved in Lean (23 Nov 2026). S15 is about promises and does not apply in Go.
func TestProvedRules(t *testing.T) {
	t.Run("spec S13: the test runs once and only the chosen branch runs", func(t *testing.T) {
		tests, thens, elses := 0, 0, 0
		f := IfThen(func(x int) bool { tests++; return x > 0 },
			func(int) string { thens++; return "pos" },
			func(int) string { elses++; return "neg" })
		a, okA := f(5)
		b, okB := f(-5)
		if a != "pos" || b != "neg" || !okA || !okB || tests != 2 || thens != 1 || elses != 1 {
			t.Fatalf("%q %q tests %d thens %d elses %d", a, b, tests, thens, elses)
		}
	})
	t.Run("spec S14: turning the test round swaps the branches", func(t *testing.T) {
		p := func(x int) bool { return x > 0 }
		f, g := func(x int) int { return x * 2 }, func(x int) int { return x - 1 }
		for _, x := range []int{5, -5} {
			a, _ := IfThen(func(y int) bool { return !p(y) }, f, g)(x)
			b, _ := IfThen(p, g, f)(x)
			if a != b {
				t.Fatalf("x %d: %d != %d", x, a, b)
			}
		}
	})
	t.Run("without an else, a failing test says there is no result", func(t *testing.T) {
		v, ok := IfThen(func(x int) bool { return x > 0 }, func(x int) int { return x })(-1)
		if ok || v != 0 {
			t.Fatalf("got %d %v", v, ok)
		}
	})
}
