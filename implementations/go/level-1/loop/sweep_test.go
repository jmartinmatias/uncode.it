// Added 29 Nov 2026 (Go mutation sweep, scripts/mutation_sweep_go.py): each test here fails under a
// one-token change to the code that the other tests let through.
package loop

import "testing"

func TestSweepIterateUntilReportLimits(t *testing.T) {
	inc := func(n int) int { return n + 1 }
	never := func(int) bool { return false }
	if r := IterateUntilReport(inc, never, 3)(0); r.Steps != 3 || r.Done {
		t.Errorf("limit 3: got %+v", r)
	}
	if r := IterateUntilReport(inc, never)(0); r.Steps != defaultMaxIter {
		t.Errorf("no limit given: the default, got %d", r.Steps)
	}
	if r := IterateUntilReport(inc, never, 0)(0); r.Steps != defaultMaxIter {
		t.Errorf("limit 0: the default, got %d", r.Steps)
	}
}
