package scheduler

import (
	"math"
	"sync/atomic"
	"testing"
	"time"
)

// A wait beyond what a duration can hold used to wrap round to a negative one.
func TestLongestWaitDoesNotRunAtOnce(t *testing.T) {
	var ran atomic.Int64
	once := Schedule(func() int { ran.Add(1); return 1 }, math.MaxInt64)
	defer once.Cancel()
	again := ScheduleRepeating(func() { ran.Add(1) }, 18446744073710)
	defer again.Stop()
	select {
	case <-Delay(math.MaxInt64):
		t.Error("Delay ended at once")
	case <-time.After(30 * time.Millisecond):
	}
	if ran.Load() != 0 {
		t.Errorf("ran %d times at once", ran.Load())
	}
}
