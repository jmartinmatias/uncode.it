// Added 29 Nov 2026 (Go mutation sweep, scripts/mutation_sweep_go.py): each test here fails under a
// one-token change to the code that the other tests let through.
package validator

import "testing"

func TestSweepAndKeepsTheOtherSidesChange(t *testing.T) {
	pos := NewRule(func(n int) bool { return n > 0 }, "positive")
	v := New(pos).And(New(pos).Map(func(n int) int { return n * 2 }))
	if r := v.Validate(3); !r.IsOk() || r.GetValue() != 6 {
		t.Fatalf("3 passes and is doubled by the right side, got %v %v", r.IsOk(), r.GetValue())
	}
}
