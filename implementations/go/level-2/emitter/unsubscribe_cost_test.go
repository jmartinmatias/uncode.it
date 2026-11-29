// Added 29 Nov 2026: every unsubscribe built a new list of the event's listeners, so adding and then
// removing 10,000 took 1 s and 40,000 took 16 s. Now removed in place: 30,000 in about half a second.
package emitter

import (
	"testing"
	"time"
)

func TestManyListenersAreRemovedInTime(t *testing.T) {
	e := NewEmitter()
	unsubs := make([]func(), 0, 30000)
	t0 := time.Now()
	for i := 0; i < 30000; i++ {
		unsubs = append(unsubs, e.On("x", func(any) {}))
	}
	for _, u := range unsubs {
		u()
	}
	if d := time.Since(t0); d > 4*time.Second {
		t.Fatalf("30,000 listeners added and removed in %v", d)
	}
	if n := len(e.Listeners("x")); n != 0 {
		t.Fatalf("%d listeners left", n)
	}
}
