// Added 29 Nov 2026 (Go mutation sweep, scripts/mutation_sweep_go.py): each test here fails under a
// one-token change to the code that the other tests let through.
package option

import "testing"

func TestSweepEqualsFuncNones(t *testing.T) {
	eq := func(a, b int) bool { return a == b }
	never := func(a, b int) bool { return false }
	if !EqualsFunc(None[int](), None[int](), never) {
		t.Error("two Nones are equal, without asking the equality function")
	}
	if EqualsFunc(None[int](), Some(1), eq) {
		t.Error("None is not Some(1)")
	}
}
