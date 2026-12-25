package queue

import (
	"context"
	"errors"
	"testing"
	"time"
)

// Added 25 Dec 2026. SPEC: Close waits for a handler that runs, not for a retry. A Close that came while
// the handler ran waited for the whole retry delay when the handler then failed.
func TestCloseWhileAHandlerRunsDoesNotWaitForTheRetry(t *testing.T) {
	q := New[int](&Options{RetryDelay: time.Hour})
	begun, gate := make(chan struct{}), make(chan struct{})
	q.Consume(func(int) error { close(begun); <-gate; return errors.New("no") })
	q.Push(1)
	q.Push(2)
	<-begun
	drained, closed := make(chan error, 1), make(chan struct{})
	go func() { drained <- q.Drain(context.Background()) }()
	go func() { q.Close(); close(closed) }()
	for q.Push(3) { // until the queue has been closed
		time.Sleep(time.Millisecond)
		q.mu.Lock()
		shut := q.closed
		q.mu.Unlock()
		if shut && q.Push(3) {
			t.Error("a push was accepted after Close")
			break
		}
	}
	close(gate)
	select {
	case <-closed:
	case <-time.After(3 * time.Second):
		t.Fatal("Close waits for the retry, an hour from now")
	}
	select {
	case err := <-drained:
		if !errors.Is(err, ErrClosed) {
			t.Errorf("Drain gave %v", err)
		}
	case <-time.After(3 * time.Second):
		t.Error("Drain waits for ever on a closed queue")
	}
	// Nothing is lost: what failed and was not tried again stands in its place.
	if first, ok := q.Peek(); !ok || first != 1 || q.Size() < 2 {
		t.Errorf("first %v %v, size %d", first, ok, q.Size())
	}
}

// A queue that was empty before Close gives Drain no error, whichever of the two Drain hears of first.
func TestDrainOfAQueueThatWasEmptyBeforeClose(t *testing.T) {
	for i := 0; i < 3000; i++ {
		q := New[int](nil)
		until := func(holds func() bool) {
			for ok := false; !ok; {
				q.mu.Lock()
				ok = holds()
				q.mu.Unlock()
			}
		}
		gate, drained := make(chan struct{}), make(chan error, 1)
		q.Consume(func(int) error { <-gate; return nil })
		q.Push(1)
		go func() { drained <- q.Drain(context.Background()) }()
		until(func() bool { return len(q.drainChs) > 0 })
		close(gate)
		until(func() bool { return q.items.Len() == 0 && q.busy == 0 })
		q.Close()
		if err := <-drained; err != nil {
			t.Fatalf("round %d: %v", i, err)
		}
	}
}
