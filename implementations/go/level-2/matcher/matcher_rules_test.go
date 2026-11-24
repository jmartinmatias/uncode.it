package matcher

import (
	"math"
	"testing"
)

// Rules proved in Lean (matcher section of proofs/lean/Uncode/Level2.lean), about a model.
// These tests hold this code to them; they do not prove the code.

func say(s string) func(any) any { return func(any) any { return s } }
func over(n int) func(any) bool  { return func(v any) bool { return v.(int) > n } }
func under(n int) func(any) bool { return func(v any) bool { return v.(int) < n } }
func always(any) bool            { return true }

func run(t *testing.T, mb *MatcherBuilder, v any) any {
	t.Helper()
	out, err := mb.Build()(v)
	if err != nil {
		t.Fatalf("no match for %v", v)
	}
	return out
}

func TestRulesFirstMatchWinsAndDefault(t *testing.T) {
	m := Matcher().When(over(10), say("big")).When(over(0), say("pos")).When(over(10), say("never"))
	if run(t, m.Otherwise(say("d")), 50) != "big" || run(t, m.Otherwise(say("d")), 5) != "pos" || run(t, m.Otherwise(say("other")), 50) != "big" {
		t.Fatal("the first case that fits did not decide")
	}
	sign := Matcher().When(over(0), say("pos")).When(under(0), say("neg"))
	if _, err := sign.Build()(0); err != ErrNoMatch { // nothing fits, no default
		t.Fatalf("expected ErrNoMatch, got %v", err)
	}
	if run(t, sign.Otherwise(say("zero")), 0) != "zero" {
		t.Fatal("the default did not decide when nothing fitted")
	}
}

func TestRulesValuePatterns(t *testing.T) {
	m := Matcher().When(5, say("five")).Otherwise(say("no"))
	if run(t, m, 5) != "five" || run(t, m, 6) != "no" || run(t, m, "5") != "no" {
		t.Fatal("a value pattern must fit that value and no other")
	}
	if run(t, Matcher().When(math.NaN(), say("nan")).Otherwise(say("no")), math.NaN()) != "nan" { // a value fits itself
		t.Fatal("NaN did not fit NaN")
	}
	list := Matcher().When([]int{1, 2}, say("list")).Otherwise(say("no"))
	if run(t, list, []int{1, 2}) != "list" || run(t, list, []int{1, 3}) != "no" || run(t, list, 7) != "no" {
		t.Fatal("a value Go cannot compare with == must be compared by its contents, not end the program")
	}
	if !Eq(map[string]int{"a": 1})(map[string]int{"a": 1}) || Eq(nil)(0) || !Eq(nil)(nil) {
		t.Fatal("Eq")
	}
}

func TestRulesLaterAndShadowedCases(t *testing.T) {
	base := Matcher().When(over(0), say("pos")).When(under(0), say("neg"))
	more := base.When(always, say("late")).Otherwise(say("d"))
	for _, v := range []int{5, -5} {
		if run(t, base, v) != run(t, more, v) { // later cases change nothing already decided
			t.Fatalf("a later case changed the answer for %d", v)
		}
	}
	withDead := Matcher().When(always, say("all")).When(5, say("dead")).Otherwise(say("d"))
	without := Matcher().When(always, say("all")).Otherwise(say("d"))
	for _, v := range []int{5, 6, -1} {
		if run(t, withDead, v) != run(t, without, v) { // a shadowed case never decides
			t.Fatalf("a shadowed case decided for %d", v)
		}
	}
}

func TestRulesShortCircuitAndTheBuilderIsNotChanged(t *testing.T) {
	tests := 0
	count := func(answer bool) func(any) bool {
		return func(any) bool { tests++; return answer }
	}
	if run(t, Matcher().When(count(false), say("a")).When(count(true), say("b")).When(count(true), say("c")), 1) != "b" || tests != 2 {
		t.Fatalf("looked at %d tests", tests)
	}
	m1 := Matcher().When(over(0), say("pos"))
	m2 := m1.Otherwise(say("other"))
	m3 := m1.When(always, say("x"))
	if _, err := m1.Build()(0); err != ErrNoMatch { // scenario S9
		t.Fatal("building on a matcher changed it")
	}
	if run(t, m2, 0) != "other" || run(t, m3, 0) != "x" {
		t.Fatal("the two matchers built on m1 are not independent")
	}
}
