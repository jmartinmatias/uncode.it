package validator

import (
	"reflect"
	"strconv"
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
			input  string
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

// Rules proved in Lean (validator section of proofs/lean/Uncode/Level2.lean), about a model.
// These tests hold this code to them.
func TestProvedRules(t *testing.T) {
	rules := []Rule[int]{
		NewRule(func(x int) bool { return x > 0 }, "positive"),
		NewRuleDynamic(func(x int) bool { return x%2 == 0 }, func(x int) string { return strconv.Itoa(x) + " is odd" }),
		NewRule(func(x int) bool { return x < 100 }, "under 100"),
	}
	inputs := []int{-3, -2, 0, 1, 2, 50, 101, 200}
	failing := func(x int) []string {
		var out []string
		for _, r := range rules {
			if !r.Check(x) {
				out = append(out, r.Message(x))
			}
		}
		return out
	}
	a, b, c := New(rules[0]), New(rules[1]), New(rules[2])

	for _, x := range inputs {
		want := failing(x)
		all := New(rules...).Validate(x)
		if all.IsOk() != (len(want) == 0) || !reflect.DeepEqual(all.GetErrors(), want) {
			t.Errorf("collect-all(%d) = %v, want %v", x, all.GetErrors(), want)
		}
		if all.IsOk() && all.GetValue() != x {
			t.Errorf("collect-all(%d) gave back %d", x, all.GetValue())
		}
		first := New(rules...).ValidateShortCircuit(x)
		if first.IsOk() != all.IsOk() {
			t.Errorf("the two modes disagree on %d", x)
		}
		if !first.IsOk() && (len(first.GetErrors()) != 1 || first.GetErrors()[0] != want[0]) {
			t.Errorf("first error of %d = %v, want %q", x, first.GetErrors(), want[0])
		}
		if !reflect.DeepEqual(a.And(b).And(c).Validate(x).GetErrors(), want) || !reflect.DeepEqual(a.And(b.And(c)).Validate(x).GetErrors(), want) {
			t.Errorf("and bracketing on %d", x)
		}
		if !reflect.DeepEqual(New[int]().And(a).Validate(x).GetErrors(), a.Validate(x).GetErrors()) {
			t.Errorf("empty validator is not the identity of and on %d", x)
		}
		left, right := a.Or(b).Or(c).Validate(x), a.Or(b.Or(c)).Validate(x)
		anyPass := a.Validate(x).IsOk() || b.Validate(x).IsOk() || c.Validate(x).IsOk()
		if left.IsOk() != anyPass || right.IsOk() != anyPass || !reflect.DeepEqual(left.GetErrors(), right.GetErrors()) {
			t.Errorf("or bracketing on %d: %v / %v", x, left.GetErrors(), right.GetErrors())
		}
	}

	t.Run("or keeps every message when both sides fail", func(t *testing.T) {
		got := a.Or(b).Validate(-3).GetErrors()
		if !reflect.DeepEqual(got, []string{"positive", "-3 is odd"}) {
			t.Errorf("got %v", got)
		}
	})

	t.Run("or: the first pass wins and the second is not run", func(t *testing.T) {
		calls := 0
		spy := New(NewRule(func(int) bool { calls++; return true }, "never"))
		if !a.Or(spy).Validate(5).IsOk() || calls != 0 {
			t.Errorf("calls=%d", calls)
		}
	})

	t.Run("stop-at-first: nothing after the first failure runs", func(t *testing.T) {
		calls := 0
		spy := NewRule(func(int) bool { calls++; return true }, "never")
		New(rules[0], spy).ValidateShortCircuit(-3)
		if calls != 0 {
			t.Errorf("calls=%d", calls)
		}
	})

	t.Run("collect-all: every rule is looked at exactly once", func(t *testing.T) {
		calls := 0
		counted := make([]Rule[int], len(rules))
		for i, r := range rules {
			r := r
			counted[i] = NewRule(func(x int) bool { calls++; return r.Check(x) }, "m")
		}
		New(counted...).Validate(-3)
		if calls != len(rules) {
			t.Errorf("calls=%d", calls)
		}
	})
}

// The part added on 24 Nov 2026 so that every language has both modes: Map.
func TestMap(t *testing.T) {
	positive := New(NewRule(func(x int) bool { return x > 0 }, "positive"))
	under := New(NewRule(func(x int) bool { return x < 100 }, "under 100"))
	double := func(x int) int { return x * 2 }

	if r := positive.Map(double).Validate(4); !r.IsOk() || r.GetValue() != 8 {
		t.Errorf("map on a pass: %v %v", r.GetValue(), r.GetErrors())
	}
	ran := false
	if r := positive.Map(func(x int) int { ran = true; return x }).Validate(-4); r.IsOk() || ran || !reflect.DeepEqual(r.GetErrors(), []string{"positive"}) {
		t.Errorf("map on a failure: ok=%v ran=%v errors=%v", r.IsOk(), ran, r.GetErrors())
	}
	for _, x := range []int{-3, 0, 1, 50} {
		id := positive.Map(func(v int) int { return v })
		if !reflect.DeepEqual(id.Validate(x), positive.Validate(x)) {
			t.Errorf("map with identity changed the result for %d", x)
		}
	}
	// In a chain, the next validator sees what the one before gave back.
	if r := Validate(60, positive.Map(double), under); r.IsOk() || !reflect.DeepEqual(r.GetErrors(), []string{"under 100"}) {
		t.Errorf("chain after map: %v", r.GetErrors())
	}
	if r := Validate(40, positive.Map(double), under); !r.IsOk() || r.GetValue() != 80 {
		t.Errorf("chain after map: %v", r.GetValue())
	}
	// Stop-at-first applies the change too, and a validator with no change is left as it was.
	if r := positive.Map(double).ValidateShortCircuit(4); r.GetValue() != 8 {
		t.Errorf("short circuit after map: %v", r.GetValue())
	}
	calls := 0
	counted := New(NewRule(func(x int) bool { calls++; return x > 0 }, "positive"))
	counted.Or(under).Validate(5)
	if calls != 1 {
		t.Errorf("or ran its first side %d times", calls)
	}
}
