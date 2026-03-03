package matcher

import (
	"errors"
	"testing"
)

func TestMatch(t *testing.T) {
	t.Run("S1: first match wins (positive)", func(t *testing.T) {
		result, ok := Match(5).
			Case(func(v any) bool { return v.(int) > 0 }, func(v any) any { return "positive" }).
			Case(func(v any) bool { return v.(int) < 0 }, func(v any) any { return "negative" }).
			Default(func(v any) any { return "zero" }).
			Exec()
		if !ok || result != "positive" {
			t.Errorf("expected (positive, true), got (%v, %v)", result, ok)
		}
	})

	t.Run("S2: second match (negative)", func(t *testing.T) {
		result, ok := Match(-3).
			Case(func(v any) bool { return v.(int) > 0 }, func(v any) any { return "positive" }).
			Case(func(v any) bool { return v.(int) < 0 }, func(v any) any { return "negative" }).
			Default(func(v any) any { return "zero" }).
			Exec()
		if !ok || result != "negative" {
			t.Errorf("expected (negative, true), got (%v, %v)", result, ok)
		}
	})

	t.Run("S3: default case", func(t *testing.T) {
		result, ok := Match(0).
			Case(func(v any) bool { return v.(int) > 0 }, func(v any) any { return "positive" }).
			Case(func(v any) bool { return v.(int) < 0 }, func(v any) any { return "negative" }).
			Default(func(v any) any { return "zero" }).
			Exec()
		if !ok || result != "zero" {
			t.Errorf("expected (zero, true), got (%v, %v)", result, ok)
		}
	})

	t.Run("S4: no match without default returns false", func(t *testing.T) {
		result, ok := Match(5).
			Case(func(v any) bool { return false }, func(v any) any { return "nope" }).
			Exec()
		if ok {
			t.Errorf("expected (nil, false), got (%v, %v)", result, ok)
		}
	})

	t.Run("S5: value equality matching via Eq", func(t *testing.T) {
		result, ok := Match("hello").
			Case(Eq("hello"), func(v any) any { return "greeting" }).
			Case(Eq("bye"), func(v any) any { return "farewell" }).
			Exec()
		if !ok || result != "greeting" {
			t.Errorf("expected (greeting, true), got (%v, %v)", result, ok)
		}
	})

	t.Run("S6: handler receives input value", func(t *testing.T) {
		result, ok := Match(5).
			Case(func(v any) bool { return true }, func(v any) any { return v.(int) * 2 }).
			Exec()
		if !ok || result != 10 {
			t.Errorf("expected (10, true), got (%v, %v)", result, ok)
		}
	})

	t.Run("S7: short-circuits on first match", func(t *testing.T) {
		count := 0
		Match(1).
			Case(func(v any) bool { count++; return true }, func(v any) any { return "a" }).
			Case(func(v any) bool { count++; return true }, func(v any) any { return "b" }).
			Exec()
		if count != 1 {
			t.Errorf("expected 1 predicate call, got %d", count)
		}
	})

	t.Run("S8: immutability — match does not mutate value", func(t *testing.T) {
		original := 42
		Match(original).
			Case(func(v any) bool { return true }, func(v any) any { return v.(int) + 1 }).
			Exec()
		if original != 42 {
			t.Errorf("original was mutated: expected 42, got %d", original)
		}
	})

	t.Run("S9: type matching — IsString", func(t *testing.T) {
		result, ok := Match("hello").
			Case(IsString(), func(v any) any { return "string" }).
			Case(IsInt(), func(v any) any { return "int" }).
			Default(func(v any) any { return "other" }).
			Exec()
		if !ok || result != "string" {
			t.Errorf("expected (string, true), got (%v, %v)", result, ok)
		}
	})

	t.Run("S10: complex patterns — array/string/other", func(t *testing.T) {
		run := func(v any) any {
			r, _ := Match(v).
				Case(IsSlice(), func(v any) any { return "array" }).
				Case(IsString(), func(v any) any { return "string" }).
				Default(func(v any) any { return "other" }).
				Exec()
			return r
		}
		if run([]any{1}) != "array" {
			t.Errorf("expected 'array' for slice input")
		}
		if run("hi") != "string" {
			t.Errorf("expected 'string' for string input")
		}
		if run(42) != "other" {
			t.Errorf("expected 'other' for int input")
		}
	})
}

func TestMatcherBuilder(t *testing.T) {
	t.Run("S1: Matcher().When().Otherwise().Build() — positive", func(t *testing.T) {
		m := Matcher().
			When(func(v any) bool { return v.(int) > 0 }, func(v any) any { return "positive" }).
			When(func(v any) bool { return v.(int) < 0 }, func(v any) any { return "negative" }).
			Otherwise(func(v any) any { return "zero" }).
			Build()
		r, err := m(5)
		if err != nil || r != "positive" {
			t.Errorf("expected (positive, nil), got (%v, %v)", r, err)
		}
	})

	t.Run("No match without otherwise — ErrNoMatch", func(t *testing.T) {
		m := Matcher().
			When(func(v any) bool { return false }, func(v any) any { return "nope" }).
			Build()
		_, err := m(1)
		if !errors.Is(err, ErrNoMatch) {
			t.Errorf("expected ErrNoMatch, got %v", err)
		}
	})

	t.Run("Value equality via When with non-func", func(t *testing.T) {
		m := Matcher().
			When("hello", func(v any) any { return "greeting" }).
			When("bye", func(v any) any { return "farewell" }).
			Build()
		r, err := m("hello")
		if err != nil || r != "greeting" {
			t.Errorf("expected (greeting, nil), got (%v, %v)", r, err)
		}
	})

	t.Run("Immutable builder — Build snapshots cases", func(t *testing.T) {
		mb := Matcher().When(func(v any) bool { return v.(int) > 0 }, func(v any) any { return "pos" })
		m1 := mb.Build()
		// Adding another case after Build should not affect m1
		mb.When(func(v any) bool { return true }, func(v any) any { return "always" })

		_, err := m1(0) // 0 is not > 0, no otherwise — should fail
		if !errors.Is(err, ErrNoMatch) {
			t.Errorf("expected ErrNoMatch from snapshot build, got %v", err)
		}
	})

	t.Run("Handler receives value", func(t *testing.T) {
		m := Matcher().
			When(func(v any) bool { return true }, func(v any) any { return v.(int) * 2 }).
			Build()
		r, err := m(5)
		if err != nil || r != 10 {
			t.Errorf("expected (10, nil), got (%v, %v)", r, err)
		}
	})
}

func TestEqHelper(t *testing.T) {
	t.Run("Eq matches equal values", func(t *testing.T) {
		if !Eq(42)(42) {
			t.Error("Eq(42)(42) should be true")
		}
		if Eq(42)(43) {
			t.Error("Eq(42)(43) should be false")
		}
	})
}
