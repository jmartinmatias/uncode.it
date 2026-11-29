// Added 29 Nov 2026 (Go mutation sweep, scripts/mutation_sweep_go.py): each test here fails under a
// one-token change to the code that the other tests let through.
package istype

import "testing"

func TestSweepMarkersAndPredicate(t *testing.T) {
	if !NothingValue.IsNothing() || !(Pair{}).IsPair() {
		t.Error("the marker methods say yes")
	}
	if !TypePredicate("number")(42) || TypePredicate("string")(42) {
		t.Error("TypePredicate holds for its own type only")
	}
}
