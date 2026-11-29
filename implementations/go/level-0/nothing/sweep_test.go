// Added 29 Nov 2026 (Go mutation sweep, scripts/mutation_sweep_go.py): each test here fails under a
// one-token change to the code that the other tests let through.
package nothing

import "testing"

func TestSweepMarker(t *testing.T) {
	if !Nothing.IsNothing() {
		t.Error("Nothing.IsNothing() is true")
	}
}
