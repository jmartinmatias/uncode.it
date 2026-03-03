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
