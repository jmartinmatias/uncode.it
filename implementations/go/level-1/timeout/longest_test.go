package timeout

import (
	"context"
	"math"
	"testing"
	"time"
)

// A limit beyond what a duration can hold used to wrap round to a negative one.
func TestLongestLimitIsKept(t *testing.T) {
	work := func() (string, error) { time.Sleep(20 * time.Millisecond); return "ok", nil }
	if v, err := Timeout(work, math.MaxInt64); v != "ok" || err != nil {
		t.Errorf("Timeout: %q, %v", v, err)
	}
	inner := func(context.Context) (string, error) { return work() }
	if v, err := TimeoutWithContext(context.Background(), inner, math.MaxInt64); v != "ok" || err != nil {
		t.Errorf("TimeoutWithContext: %q, %v", v, err)
	}
}
