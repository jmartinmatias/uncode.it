package guard

import (
	"testing"
)

func TestGuard(t *testing.T) {
	t.Run("S1: All conditions pass", func(t *testing.T) {
		g := Guard([]Condition{
			{Check: func(v any) bool { return v.(int) > 0 }, Message: "Must be > 0"},
			{Check: func(v any) bool { return v.(int) < 100 }, Message: "Must be < 100"},
		})
		result := g(50)
		if !result.Ok {
			t.Errorf("expected Ok=true, got %v", result)
		}
		if result.Value != 50 {
			t.Errorf("expected Value=50, got %v", result.Value)
		}
		if len(result.Errors) != 0 {
			t.Errorf("expected no errors, got %v", result.Errors)
		}
	})

	t.Run("S2: One condition fails", func(t *testing.T) {
		g := Guard([]Condition{
			{Check: func(v any) bool { return v.(int) > 0 }, Message: "Must be > 0"},
			{Check: func(v any) bool { return v.(int) < 10 }, Message: "Must be less than 10"},
		})
		result := g(50)
		if result.Ok {
			t.Error("expected Ok=false")
		}
		if len(result.Errors) != 1 || result.Errors[0] != "Must be less than 10" {
			t.Errorf("expected ['Must be less than 10'], got %v", result.Errors)
		}
	})

	t.Run("S3: Multiple conditions fail", func(t *testing.T) {
		// -3: fails "> 0", fails ">= 0" (using -3 < 0), fails "Must be even"
		// To get 3 failures: use value=15, conditions: >100, <10, even
		g := Guard([]Condition{
			{Check: func(v any) bool { return v.(int) > 100 }, Message: "Must be > 100"},
			{Check: func(v any) bool { return v.(int) < 10 }, Message: "Must be < 10"},
			{Check: func(v any) bool { return v.(int)%2 == 0 }, Message: "Must be even"},
		})
		result := g(15)
		if result.Ok {
			t.Error("expected Ok=false")
		}
		if len(result.Errors) != 3 {
			t.Errorf("expected 3 errors, got %d: %v", len(result.Errors), result.Errors)
		}
	})

	t.Run("S4: Empty conditions — everything passes", func(t *testing.T) {
		g := Guard([]Condition{})
		result := g("anything")
		if !result.Ok {
			t.Error("expected Ok=true for empty conditions")
		}
		if result.Value != "anything" {
			t.Errorf("expected Value='anything', got %v", result.Value)
		}
	})

	t.Run("S5: Does not short-circuit — collects all errors", func(t *testing.T) {
		callCount := 0
		g := Guard([]Condition{
			{Check: func(v any) bool { callCount++; return false }, Message: "Fail 1"},
			{Check: func(v any) bool { callCount++; return false }, Message: "Fail 2"},
			{Check: func(v any) bool { callCount++; return false }, Message: "Fail 3"},
		})
		result := g(0)
		if result.Ok {
			t.Error("expected Ok=false")
		}
		if callCount != 3 {
			t.Errorf("expected all 3 conditions evaluated, got %d", callCount)
		}
		if len(result.Errors) != 3 {
			t.Errorf("expected 3 errors, got %d", len(result.Errors))
		}
	})

	t.Run("S6: Preserves input reference", func(t *testing.T) {
		type obj struct{ id int }
		input := &obj{id: 42}
		g := Guard([]Condition{
			{Check: func(v any) bool { return v.(*obj).id > 0 }, Message: "Must be positive"},
		})
		result := g(input)
		if !result.Ok {
			t.Error("expected Ok=true")
		}
		if result.Value != input {
			t.Error("expected Value to be the same reference as input")
		}
	})

	t.Run("S7: String validation — empty string fails", func(t *testing.T) {
		g := Guard([]Condition{
			{Check: func(v any) bool { return len(v.(string)) > 0 }, Message: "Must not be empty"},
			{Check: func(v any) bool { return len(v.(string)) < 255 }, Message: "Must be < 255 chars"},
		})
		result := g("")
		if result.Ok {
			t.Error("expected Ok=false")
		}
		if len(result.Errors) != 1 || result.Errors[0] != "Must not be empty" {
			t.Errorf("unexpected errors: %v", result.Errors)
		}
	})

	t.Run("S8: Nil input — condition can check for nil", func(t *testing.T) {
		g := Guard([]Condition{
			{Check: func(v any) bool { return v != nil }, Message: "Must not be null"},
		})
		result := g(nil)
		if result.Ok {
			t.Error("expected Ok=false")
		}
		if len(result.Errors) != 1 || result.Errors[0] != "Must not be null" {
			t.Errorf("unexpected errors: %v", result.Errors)
		}
	})

	t.Run("S9: Composable — guard result can be used with IfThen", func(t *testing.T) {
		g := Guard([]Condition{
			{Check: func(v any) bool { return v.(int) > 0 }, Message: "Must be > 0"},
		})
		// Simulate feeding into pattern match
		result := g(5)
		var final string
		if result.Ok {
			final = "processed"
		} else {
			final = "errors"
		}
		if final != "processed" {
			t.Errorf("expected processed, got %v", final)
		}
	})
}
