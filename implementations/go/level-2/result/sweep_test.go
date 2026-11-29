// Added 29 Nov 2026 (Go mutation sweep, scripts/mutation_sweep_go.py): each test here fails under a
// one-token change to the code that the other tests let through.
package result

import "testing"

func TestSweepEqualsFuncOkAgainstErr(t *testing.T) {
	eq := func(a, b int) bool { return true }
	if EqualsFunc(Ok[int, int](1), Err[int, int](1), eq, eq) {
		t.Error("an Ok never equals an Err, whatever the equality functions say")
	}
}
