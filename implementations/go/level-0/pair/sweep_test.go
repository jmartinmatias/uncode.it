// Added 29 Nov 2026 (Go mutation sweep, scripts/mutation_sweep_go.py): each test here fails under a
// one-token change to the code that the other tests let through.
package pair

import "testing"

func TestSweepMarker(t *testing.T) {
	if !NewPair(1, "a").IsPair() {
		t.Error("IsPair() is true")
	}
}
