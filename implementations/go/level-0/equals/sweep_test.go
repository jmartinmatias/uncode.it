// Added 29 Nov 2026 (Go mutation sweep, scripts/mutation_sweep_go.py): each test here fails under a
// one-token change to the code that the other tests let through.
package equals

import "testing"

func TestSweepDeepPointers(t *testing.T) {
	x, y := 1, 1
	var n *int
	if !DeepEquals(n, (*int)(nil)) {
		t.Error("two nil pointers are equal")
	}
	if DeepEquals(&x, n) || DeepEquals(n, &x) {
		t.Error("a nil pointer and a pointer to 1 are not equal")
	}
	if !DeepEquals(&x, &y) {
		t.Error("pointers to equal values are equal")
	}
}
