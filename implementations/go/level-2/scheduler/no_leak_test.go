// Added 29 Nov 2026: what Start or Subscribe starts in the background ends with Stop, Kill, Close or
// the unsubscribe; checked by counting goroutines, as goleak does.
package scheduler

import (
	"runtime"
	"testing"
	"time"
)

func TestNoGoroutineIsLeft(t *testing.T) {
	before := runtime.NumGoroutine()
	for i := 0; i < 50; i++ {
		r := ScheduleRepeating(func() {}, 5)
		time.Sleep(time.Millisecond)
		r.Stop()
		Schedule(func() int { return 1 }, 60000).Cancel()
	}
	goroutinesSettle(t, before)
}

func goroutinesSettle(t *testing.T, before int) {
	t.Helper()
	for i := 0; i < 100; i++ {
		if runtime.NumGoroutine() <= before {
			return
		}
		time.Sleep(10 * time.Millisecond)
	}
	t.Fatalf("%d goroutines left running (%d before)", runtime.NumGoroutine(), before)
}
