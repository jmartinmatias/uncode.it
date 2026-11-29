// Added 29 Nov 2026 (Go mutation sweep, scripts/mutation_sweep_go.py): each test here fails under a
// one-token change to the code that the other tests let through.
package guard

import "testing"

func TestSweepTypedGuardPassesGoodInput(t *testing.T) {
	g := GuardTyped([]TypedCondition[int]{{Check: func(n int) bool { return n > 0 }, Message: "positive"}})
	if r := g(5); !r.Ok || r.Value != 5 || len(r.Errors) != 0 {
		t.Fatalf("5 passes, got %+v", r)
	}
	if r := g(-1); r.Ok || len(r.Errors) != 1 {
		t.Fatalf("-1 fails with one message, got %+v", r)
	}
}
