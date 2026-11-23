package selectpkg

import (
	"testing"
)

func TestSelect(t *testing.T) {
	t.Run("S1: First match wins", func(t *testing.T) {
		fn := Select([]Case{
			{When: func(x any) bool { return x.(int) > 10 }, Then: func(x any) any { return "big" }},
			{When: func(x any) bool { return x.(int) > 5 }, Then: func(x any) any { return "medium" }},
			{When: func(x any) bool { return x.(int) > 0 }, Then: func(x any) any { return "small" }},
		})
		result := fn(7)
		if result != "medium" {
			t.Errorf("expected medium, got %v", result)
		}
	})

	t.Run("S2: No match, with default", func(t *testing.T) {
		fn := Select(
			[]Case{
				{When: func(x any) bool { return x.(int) > 100 }, Then: func(x any) any { return "huge" }},
			},
			func(x any) any { return "unknown" },
		)
		result := fn(5)
		if result != "unknown" {
			t.Errorf("expected unknown, got %v", result)
		}
	})

	t.Run("S3: No match, no default — returns nil", func(t *testing.T) {
		fn := Select([]Case{
			{When: func(x any) bool { return x.(int) > 100 }, Then: func(x any) any { return "huge" }},
		})
		result := fn(5)
		if result != nil {
			t.Errorf("expected nil, got %v", result)
		}
	})

	t.Run("S4: Empty cases array with default", func(t *testing.T) {
		fn := Select(
			[]Case{},
			func(x any) any { return "fallback" },
		)
		result := fn("anything")
		if result != "fallback" {
			t.Errorf("expected fallback, got %v", result)
		}
	})

	t.Run("S5: Short-circuit — later predicates not evaluated", func(t *testing.T) {
		called := false
		fn := Select([]Case{
			{When: func(x any) bool { return true }, Then: func(x any) any { return "first" }},
			{When: func(x any) bool { called = true; return true }, Then: func(x any) any { return "second" }},
		})
		result := fn(1)
		if result != "first" {
			t.Errorf("expected first, got %v", result)
		}
		if called {
			t.Error("second predicate should not have been called")
		}
	})

	t.Run("S7: Complex objects as input", func(t *testing.T) {
		type event struct {
			status string
			code   int
		}
		fn := Select([]Case{
			{
				When: func(x any) bool {
					e := x.(event)
					return e.status == "error" && e.code == 404
				},
				Then: func(x any) any { return "not found" },
			},
			{
				When: func(x any) bool {
					return x.(event).status == "error"
				},
				Then: func(x any) any { return "generic error" },
			},
		})
		result := fn(event{status: "error", code: 404})
		if result != "not found" {
			t.Errorf("expected not found, got %v", result)
		}
	})

	t.Run("S8: Single case — degenerates to ifThen", func(t *testing.T) {
		fn := Select([]Case{
			{When: func(x any) bool { return x.(int) > 0 }, Then: func(x any) any { return "positive" }},
		})
		if result := fn(5); result != "positive" {
			t.Errorf("expected positive, got %v", result)
		}
		if result := fn(-1); result != nil {
			t.Errorf("expected nil, got %v", result)
		}
	})

	t.Run("S9: Predicate receives exact input reference", func(t *testing.T) {
		type obj struct{ id int }
		input := &obj{id: 42}
		var receivedInThen any
		fn := Select([]Case{
			{
				When: func(x any) bool { return x.(*obj).id == 42 },
				Then: func(x any) any { receivedInThen = x; return "found" },
			},
		})
		fn(input)
		if receivedInThen != input {
			t.Error("then branch did not receive exact input reference")
		}
	})

	t.Run("S10: Composable — output can chain", func(t *testing.T) {
		stage1 := Select([]Case{
			{When: func(x any) bool { return x.(int) > 0 }, Then: func(x any) any { return "positive" }},
		}, func(x any) any { return "non-positive" })

		stage2 := Select([]Case{
			{When: func(x any) bool { return x.(string) == "positive" }, Then: func(x any) any { return 1 }},
		}, func(x any) any { return 0 })

		intermediate := stage1(5)
		result := stage2(intermediate)
		if result != 1 {
			t.Errorf("expected 1, got %v", result)
		}
	})
}

// Spec S11 and S12: the rules proved in Lean (23 Nov 2026). S13 is about promises and does not apply in Go.
func TestProvedRules(t *testing.T) {
	t.Run("spec S11: after the first match no later test is looked at", func(t *testing.T) {
		calls := []int{0, 0, 0}
		defaulted := false
		c := func(i int, hit bool) TypedCase[int, string] {
			return TypedCase[int, string]{
				When: func(int) bool { calls[i]++; return hit },
				Then: func(int) string { return "case" + string(rune('0'+i)) },
			}
		}
		got := SelectTyped([]TypedCase[int, string]{c(0, true), c(1, true), c(2, false)}, func(int) string { defaulted = true; return "default" })(1)
		if got != "case0" || calls[0] != 1 || calls[1] != 0 || calls[2] != 0 || defaulted {
			t.Fatalf("got %q calls %v defaulted %v", got, calls, defaulted)
		}
	})
	t.Run("spec S12: two lists of cases, one after the other", func(t *testing.T) {
		a := []TypedCase[int, string]{{When: func(x int) bool { return x < 0 }, Then: func(int) string { return "negative" }}}
		b := []TypedCase[int, string]{{When: func(x int) bool { return x > 100 }, Then: func(int) string { return "big" }}}
		d := func(int) string { return "other" }
		for _, x := range []int{-5, 500, 7} {
			want := SelectTyped(a)(x)
			if want == "" {
				want = SelectTyped(b, d)(x)
			}
			if got := SelectTyped(append(append([]TypedCase[int, string]{}, a...), b...), d)(x); got != want {
				t.Fatalf("x %d: got %q want %q", x, got, want)
			}
		}
	})
	t.Run("no match and no default: nil, and the zero value in the typed form", func(t *testing.T) {
		if Select([]Case{{When: func(any) bool { return false }, Then: func(any) any { return 1 }}})(1) != nil {
			t.Fatal("expected nil")
		}
		if SelectTyped([]TypedCase[int, int]{})(1) != 0 {
			t.Fatal("expected zero")
		}
	})
}
