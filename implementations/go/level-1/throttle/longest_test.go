package throttle

import (
	"math"
	"testing"
)

// An interval beyond what a duration can hold used to wrap round to a negative one.
func TestLongestIntervalLetsOneCallThrough(t *testing.T) {
	fired := 0
	th := Throttle(func(...any) { fired++ }, math.MaxInt64)
	for i := 0; i < 5; i++ {
		th.Call(i)
	}
	if fired != 1 {
		t.Fatalf("fired %d times, want 1", fired)
	}
}
