package queue

import (
	"sync/atomic"
	"testing"
	"time"
)

// OnDrain had no test until 29 Nov 2026; then it was found to fire only while someone waited in
// Drain, so a listener never heard the queue empty by itself.
func TestOnDrainHearsTheQueueEmptyWithNobodyWaiting(t *testing.T) {
	q := New[int](nil)
	defer q.Close()
	var drained atomic.Int32
	stop := q.OnDrain(func() { drained.Add(1) })
	var handled atomic.Int32
	q.Consume(func(int) error { handled.Add(1); return nil })
	q.Push(1)
	q.Push(2)
	deadline := time.Now().Add(2 * time.Second)
	for drained.Load() == 0 && time.Now().Before(deadline) {
		time.Sleep(5 * time.Millisecond)
	}
	if drained.Load() == 0 || handled.Load() != 2 {
		t.Fatalf("drained %d times, handled %d", drained.Load(), handled.Load())
	}
	stop()
	n := drained.Load()
	q.Push(3)
	time.Sleep(50 * time.Millisecond)
	if drained.Load() != n {
		t.Fatal("an unsubscribed listener was called")
	}
}
