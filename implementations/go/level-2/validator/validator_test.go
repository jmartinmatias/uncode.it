package validator

import (
	"reflect"
	"testing"
)

func TestAllPass(t *testing.T) {
	t.Run("all rules pass returns ok", func(t *testing.T) {
		v := New(
			NewRule(func(x int) bool { return x > 0 }, "positive"),
			NewRule(func(x int) bool { return x < 100 }, "under 100"),
		)
		result := v.Validate(50)
		if !result.IsOk() {
			t.Errorf("expected Ok, got errors: %v", result.GetErrors())
		}
	})
}

func TestOneFails(t *testing.T) {
	t.Run("one rule fails returns error", func(t *testing.T) {
		v := New(
			NewRule(func(x int) bool { return x > 0 }, "must be positive"),
		)
		result := v.Validate(-1)
		if result.IsOk() {
			t.Error("expected Err")
		}
		if len(result.GetErrors()) != 1 || result.GetErrors()[0] != "must be positive" {
			t.Errorf("errors = %v, want [must be positive]", result.GetErrors())
		}
	})
}

func TestMultipleFail_AllErrorsCollected(t *testing.T) {
	t.Run("multiple failures collected - no short circuit", func(t *testing.T) {
		v := New(
			NewRule(func(x int) bool { return x > 0 }, "positive"),
			NewRule(func(x int) bool { return x%2 == 0 }, "even"),
		)
		result := v.Validate(-3)
		if result.IsOk() {
			t.Error("expected Err")
		}
		errs := result.GetErrors()
		if len(errs) != 2 {
			t.Errorf("expected 2 errors, got %d: %v", len(errs), errs)
		}
		if !reflect.DeepEqual(errs, []string{"positive", "even"}) {
			t.Errorf("errors = %v, want [positive, even]", errs)
		}
	})
}

func TestDoesNotShortCircuit(t *testing.T) {
	t.Run("does not short circuit - all checks run", func(t *testing.T) {
		count := 0
		v := New(
			NewRule(func(x int) bool { count++; return false }, "a"),
			NewRule(func(x int) bool { count++; return false }, "b"),
		)
		v.Validate(1)
		if count != 2 {
			t.Errorf("count = %d, want 2 (no short circuit)", count)
		}
	})
}

func TestDynamicMessage(t *testing.T) {
	t.Run("dynamic error message", func(t *testing.T) {
		v := New(
			NewRuleDynamic(
				func(s string) bool { return len(s) > 3 },
				func(s string) string { return `"` + s + `" too short` },
			),
		)
		result := v.Validate("ab")
		if result.IsOk() {
			t.Error("expected Err")
		}
		errs := result.GetErrors()
		if len(errs) != 1 || errs[0] != `"ab" too short` {
			t.Errorf("errors = %v, want [\"ab\" too short]", errs)
		}
	})
}

func TestEmptyValidator(t *testing.T) {
	t.Run("empty validator always ok", func(t *testing.T) {
		v := New[int]()
		result := v.Validate(42)
		if !result.IsOk() {
			t.Errorf("empty validator should be ok, got errors: %v", result.GetErrors())
		}
	})
}

func TestComposingValidators(t *testing.T) {
	t.Run("and composition both pass", func(t *testing.T) {
		v1 := New(NewRule(func(x int) bool { return x > 0 }, "positive"))
		v2 := New(NewRule(func(x int) bool { return x < 100 }, "under 100"))
		combined := v1.And(v2)
		result := combined.Validate(50)
		if !result.IsOk() {
			t.Errorf("expected Ok, got errors: %v", result.GetErrors())
		}
	})

	t.Run("and composition first fails", func(t *testing.T) {
		v1 := New(NewRule(func(x int) bool { return x > 0 }, "positive"))
		v2 := New(NewRule(func(x int) bool { return x < 100 }, "under 100"))
		combined := v1.And(v2)
		result := combined.Validate(-1)
		if result.IsOk() {
			t.Error("expected Err")
		}
		errs := result.GetErrors()
		if len(errs) != 1 || errs[0] != "positive" {
			t.Errorf("errors = %v, want [positive]", errs)
		}
	})
}

func TestObjectValidation(t *testing.T) {
	type user struct {
		Name string
		Age  int
	}

	t.Run("object validation collects all errors", func(t *testing.T) {
		v := New(
			NewRule(func(u user) bool { return u.Name != "" }, "name required"),
			NewRule(func(u user) bool { return u.Age > 0 }, "age positive"),
		)
		result := v.Validate(user{Name: "", Age: -1})
		if result.IsOk() {
			t.Error("expected Err")
		}
		errs := result.GetErrors()
		if !reflect.DeepEqual(errs, []string{"name required", "age positive"}) {
			t.Errorf("errors = %v, want [name required, age positive]", errs)
		}
	})
}

func TestOkReturnsOriginalInput(t *testing.T) {
	t.Run("ok returns original input value", func(t *testing.T) {
		v := New(NewRule(func(x int) bool { return true }, "ok"))
		result := v.Validate(42)
		got := result.GetOrElse(0)
		if got != 42 {
			t.Errorf("GetOrElse = %d, want 42", got)
		}
	})
}

func TestOrValidator(t *testing.T) {
	t.Run("or: either passes", func(t *testing.T) {
		v1 := New(NewRule(func(x int) bool { return x > 100 }, "greater than 100"))
		v2 := New(NewRule(func(x int) bool { return x < 0 }, "negative"))
		combined := v1.Or(v2)

		result1 := combined.Validate(-5)
		if !result1.IsOk() {
			t.Errorf("expected Ok for -5 (negative passes): %v", result1.GetErrors())
		}

		result2 := combined.Validate(200)
		if !result2.IsOk() {
			t.Errorf("expected Ok for 200 (greater than 100 passes): %v", result2.GetErrors())
		}

		result3 := combined.Validate(50)
		if result3.IsOk() {
			t.Error("expected Err for 50 (neither passes)")
		}
	})
}

func TestValidateFunction(t *testing.T) {
	t.Run("validate function short circuits", func(t *testing.T) {
		v1 := New(NewRule(func(x int) bool { return x > 0 }, "positive"))
		v2 := New(NewRule(func(x int) bool { return x%2 == 0 }, "even"))
		result := Validate(-1, v1, v2)
		if result.IsOk() {
			t.Error("expected Err")
		}
	})
}

func TestValidateAll(t *testing.T) {
	t.Run("validateAll collects from multiple validators", func(t *testing.T) {
		v1 := New(NewRule(func(x int) bool { return x > 0 }, "positive"))
		v2 := New(NewRule(func(x int) bool { return x%2 == 0 }, "even"))
		result := ValidateAll(-3, v1, v2)
		if result.IsOk() {
			t.Error("expected Err")
		}
		errs := result.GetErrors()
		if len(errs) != 2 {
			t.Errorf("expected 2 errors, got %d: %v", len(errs), errs)
		}
	})
}

func TestShortCircuitMode(t *testing.T) {
	t.Run("ValidateShortCircuit stops at first error", func(t *testing.T) {
		count := 0
		v := New(
			NewRule(func(x int) bool { count++; return false }, "a"),
			NewRule(func(x int) bool { count++; return false }, "b"),
		)
		result := v.ValidateShortCircuit(1)
		if result.IsOk() {
			t.Error("expected Err")
		}
		if count != 1 {
			t.Errorf("count = %d, want 1 (short circuit)", count)
		}
		errs := result.GetErrors()
		if len(errs) != 1 || errs[0] != "a" {
			t.Errorf("errors = %v, want [a]", errs)
		}
	})
}

func TestStringValidation(t *testing.T) {
	t.Run("string length validation", func(t *testing.T) {
		minLen := New(NewRule(func(s string) bool { return len(s) >= 3 }, "min 3 chars"))
		maxLen := New(NewRule(func(s string) bool { return len(s) <= 10 }, "max 10 chars"))
		combined := minLen.And(maxLen)

		tests := []struct {
			input string
			wantOk bool
		}{
			{"hello", true},
			{"hi", false},
			{"this is too long string", false},
		}
		for _, tt := range tests {
			t.Run(tt.input, func(t *testing.T) {
				result := combined.Validate(tt.input)
				if result.IsOk() != tt.wantOk {
					t.Errorf("Validate(%q).IsOk() = %v, want %v, errors: %v",
						tt.input, result.IsOk(), tt.wantOk, result.GetErrors())
				}
			})
		}
	})
}
