package circuitbreaker

import (
	"errors"
	"math"
	"testing"
)

// A wait beyond what a duration can hold used to wrap round to a negative one.
func TestLongestWaitStaysOpen(t *testing.T) {
	cb := New(func(any) (any, error) { return nil, errors.New("down") }, Options{FailureThreshold: 1, TimeoutMs: math.MaxInt64})
	cb.Call(nil)
	if cb.State() != Open {
		t.Fatalf("state %v, want open", cb.State())
	}
}
