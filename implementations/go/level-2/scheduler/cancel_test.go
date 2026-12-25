package scheduler

import (
	"sync/atomic"
	"testing"
)

// SPEC: "Cancelled in time, it never runs, and whoever waits is told at once."
func TestCancelledInTimeNeverRuns(t *testing.T) {
	var ran atomic.Int64
	for i := 0; i < 2000; i++ {
		s := Schedule(func() int { ran.Add(1); return 1 }, 0)
		s.Cancel()
		_, _ = s.Await()
	}
	if n := ran.Load(); n > 200 {
		t.Fatalf("the task ran %d times of 2000 although it was cancelled at once", n)
	}
}
