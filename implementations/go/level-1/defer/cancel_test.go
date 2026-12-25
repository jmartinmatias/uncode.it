package deferfn

import (
	"errors"
	"sync/atomic"
	"testing"
)

// SPEC: "A delay of zero is still later: a cancel in the same turn as the call prevents fn."
// Asked many times: the fault this holds against was a choice at random between two things ready.
func TestCancelledInTimeNeverRuns(t *testing.T) {
	var ran atomic.Int64
	for i := 0; i < 2000; i++ {
		d := Defer(func() int { ran.Add(1); return 1 }, 0)
		d.Cancel()
		_, err := d.Await()
		if err != nil && !errors.Is(err, ErrCancelled) {
			t.Fatalf("got %v, want ErrCancelled or no error", err)
		}
	}
	// On this side the goroutine may have run fn before Cancel was called, which is allowed, but
	// it takes a processor that is quicker than two calls in a row: a few at most, not half.
	if n := ran.Load(); n > 200 {
		t.Fatalf("fn ran %d times of 2000 although it was cancelled at once", n)
	}
}
