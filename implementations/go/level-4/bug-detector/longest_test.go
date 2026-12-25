package bugdetector

import (
	"context"
	"errors"
	"math"
	"testing"
)

// A wait beyond what a duration can hold used to wrap round to a negative one.
func TestLongestResetKeepsTheCircuitOpen(t *testing.T) {
	probes := 0
	d := New("x", func(context.Context) ProbeResult {
		probes++
		return ProbeResult{Err: errors.New("down")}
	}, nil, nil, WithCircuitBreaker(1, math.MaxInt64))
	for i := 0; i < 3; i++ {
		d.Check(context.Background())
	}
	if probes != 1 {
		t.Fatalf("%d probes, want 1: the circuit did not stay open", probes)
	}
}
