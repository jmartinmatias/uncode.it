// Added 29 Nov 2026 (Go mutation sweep, scripts/mutation_sweep_go.py): each test here fails under a
// one-token change to the code that the other tests let through.
package list

import (
	"math"
	"testing"
)

func TestSweepNaNEqualsOnlyNaN(t *testing.T) {
	nan := math.NaN()
	if !EqualsCmp(Of(nan), Of(nan)) {
		t.Error("[NaN] equals itself")
	}
	if EqualsCmp(Of(nan), Of(1.0)) || EqualsCmp(Of(1.0), Of(nan)) {
		t.Error("[NaN] does not equal [1]")
	}
}
