// Added 29 Nov 2026 (Go mutation sweep, scripts/mutation_sweep_go.py): each test here fails under a
// one-token change to the code that the other tests let through.
package matcher

import (
	"math"
	"testing"
)

func TestSweepEqFloat32NaNAndGTBoundary(t *testing.T) {
	nan := float32(math.NaN())
	if !Eq(nan)(nan) || Eq(nan)(float32(1)) || Eq(float32(1))(nan) {
		t.Error("float32 NaN matches NaN only")
	}
	if GT(5)(5) || !GT(5)(6) {
		t.Error("GT(5) is strictly greater, for an int")
	}
}
