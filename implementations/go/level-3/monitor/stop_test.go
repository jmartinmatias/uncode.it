// Added 29 Nov 2026 (SCENARIOS S10): after Stop, no new readings. The first reading, taken by the
// polling goroutine, could land after Stop had returned.
package monitor

import (
	"testing"
	"time"
)

func TestNoReadingIsKeptAfterStop(t *testing.T) {
	for i := 0; i < 50; i++ {
		m := New(func() (int, error) { time.Sleep(time.Millisecond); return 1, nil }, Options[int]{Interval: 50 * time.Millisecond})
		m.Start()
		m.Stop()
		count := len(m.History(0))
		time.Sleep(10 * time.Millisecond)
		if got := len(m.History(0)); got != count {
			t.Fatalf("run %d: %d readings at Stop, %d after", i, count, got)
		}
	}
}
