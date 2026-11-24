package queue

// Rules proved in Lean (proofs/lean/Uncode/Level3.lean, queue).
// The rules are proved on a model; these tests check this code against them.

import (
	"context"
	"errors"
	"reflect"
	"sort"
	"sync"
	"testing"
	"time"
)

func drainOrFail(t *testing.T, q *Queue[int]) {
	t.Helper()
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	if err := q.Drain(ctx); err != nil {
		t.Fatalf("drain did not finish: %v", err)
	}
}

// queue_every_message_ends_in_one_place, queue_attempts_per_message,
// queue_dead_letter_was_tried_every_time, queue_first_success_is_one_attempt
func TestRuleEveryMessageEndsInOnePlace(t *testing.T) {
	const maxRetries = 2
	q := New[int](&Options{MaxRetries: maxRetries, RetryDelay: time.Millisecond})
	defer q.Close()
	var mu sync.Mutex
	tries := map[int]int{}
	var consumed []int
	q.OnDequeue(func(m int) { mu.Lock(); consumed = append(consumed, m); mu.Unlock() })
	// message n succeeds on its n-th attempt; 4 and 5 never get that many
	q.Consume(func(m int) error {
		mu.Lock()
		defer mu.Unlock()
		tries[m]++
		if tries[m] < m {
			return errors.New("not yet")
		}
		return nil
	})
	q.PushBatch([]int{1, 2, 3, 4, 5})
	drainOrFail(t, q)

	mu.Lock()
	defer mu.Unlock()
	dead := q.DeadLetters()
	all := append(append([]int{}, consumed...), dead...)
	sort.Ints(all)
	if !reflect.DeepEqual(all, []int{1, 2, 3, 4, 5}) {
		t.Fatalf("every message must end in exactly one place, got consumed %v dead %v", consumed, dead)
	}
	sort.Ints(dead)
	if !reflect.DeepEqual(dead, []int{4, 5}) {
		t.Errorf("dead letters: got %v", dead)
	}
	for m, n := range tries {
		if n < 1 || n > maxRetries+1 {
			t.Errorf("message %d was tried %d times", m, n)
		}
	}
	for _, m := range dead {
		if tries[m] != maxRetries+1 {
			t.Errorf("dead letter %d was tried %d times, not every time", m, tries[m])
		}
	}
	if tries[1] != 1 {
		t.Errorf("a message that succeeds at once is tried once, got %d", tries[1])
	}
}

// queue_keeps_the_order, queue_nothing_fails
func TestRuleNothingFailsKeepsOrder(t *testing.T) {
	q := New[int](nil)
	defer q.Close()
	var mu sync.Mutex
	var got []int
	q.Consume(func(m int) error { mu.Lock(); got = append(got, m); mu.Unlock(); return nil })
	sent := make([]int, 50)
	for i := range sent {
		sent[i] = i
	}
	q.PushBatch(sent)
	drainOrFail(t, q)
	mu.Lock()
	defer mu.Unlock()
	if !reflect.DeepEqual(got, sent) || len(q.DeadLetters()) != 0 {
		t.Errorf("got %v", got)
	}
}

// found by reading: Drain returned while a message was still being handled
func TestDrainWaitsForTheMessageBeingHandled(t *testing.T) {
	q := New[int](nil)
	defer q.Close()
	var mu sync.Mutex
	finished := false
	q.Consume(func(int) error {
		time.Sleep(80 * time.Millisecond)
		mu.Lock()
		finished = true
		mu.Unlock()
		return nil
	})
	q.Push(1)
	time.Sleep(20 * time.Millisecond)
	drainOrFail(t, q)
	mu.Lock()
	defer mu.Unlock()
	if !finished {
		t.Error("Drain returned before the handler finished")
	}
}

// found by reading: Drain returned while a message was waiting for its retry
func TestDrainWaitsForAMessageWaitingToRetry(t *testing.T) {
	q := New[int](&Options{MaxRetries: 1, RetryDelay: 80 * time.Millisecond})
	defer q.Close()
	var mu sync.Mutex
	calls := 0
	q.Consume(func(int) error {
		mu.Lock()
		defer mu.Unlock()
		calls++
		if calls == 1 {
			return errors.New("once")
		}
		return nil
	})
	q.Push(1)
	time.Sleep(20 * time.Millisecond)
	drainOrFail(t, q)
	mu.Lock()
	defer mu.Unlock()
	if calls != 2 || len(q.DeadLetters()) != 0 {
		t.Errorf("calls %d, dead %v", calls, q.DeadLetters())
	}
}

// found by reading: Clear did not stop a message that was waiting for its retry
func TestClearDropsAMessageWaitingToRetry(t *testing.T) {
	q := New[int](&Options{MaxRetries: 2, RetryDelay: 60 * time.Millisecond})
	defer q.Close()
	var mu sync.Mutex
	calls := 0
	q.Consume(func(int) error { mu.Lock(); calls++; mu.Unlock(); return errors.New("always") })
	q.Push(1)
	time.Sleep(20 * time.Millisecond)
	q.Clear()
	time.Sleep(300 * time.Millisecond)
	mu.Lock()
	defer mu.Unlock()
	if calls != 1 || len(q.DeadLetters()) != 0 || q.Size() != 0 {
		t.Errorf("calls %d, dead %v, size %d", calls, q.DeadLetters(), q.Size())
	}
}

// found by reading: there was no way to ask for no retries (0 means "the default")
func TestNegativeMaxRetriesMeansNoRetries(t *testing.T) {
	q := New[int](&Options{MaxRetries: -1, RetryDelay: time.Millisecond})
	defer q.Close()
	var mu sync.Mutex
	calls := 0
	q.Consume(func(int) error { mu.Lock(); calls++; mu.Unlock(); return errors.New("always") })
	q.Push(7)
	drainOrFail(t, q)
	mu.Lock()
	defer mu.Unlock()
	if calls != 1 || !reflect.DeepEqual(q.DeadLetters(), []int{7}) {
		t.Errorf("calls %d, dead %v", calls, q.DeadLetters())
	}
}

func TestPushBatchOverTheLimitAddsNothing(t *testing.T) {
	q := New[int](&Options{MaxSize: 3})
	defer q.Close()
	q.Pause()
	q.Push(1)
	if q.PushBatch([]int{2, 3, 4}) {
		t.Error("a batch that does not fit must be refused")
	}
	if q.Size() != 1 {
		t.Errorf("size %d, want 1", q.Size())
	}
}

// queue_keeps_the_order with failures: a message that is retried keeps its place.
// Before, Go put it at the back of the line; unified with TypeScript and Python at the owner's word.
func TestRuleARetriedMessageKeepsItsPlace(t *testing.T) {
	q := New[int](&Options{MaxRetries: 3, RetryDelay: 5 * time.Millisecond})
	defer q.Close()
	var mu sync.Mutex
	var got []int
	failedOnce := false
	q.OnDequeue(func(m int) { mu.Lock(); got = append(got, m); mu.Unlock() })
	q.Consume(func(m int) error {
		mu.Lock()
		defer mu.Unlock()
		if m == 1 && !failedOnce {
			failedOnce = true
			return errors.New("once")
		}
		return nil
	})
	q.PushBatch([]int{1, 2, 3})
	drainOrFail(t, q)
	mu.Lock()
	defer mu.Unlock()
	if !reflect.DeepEqual(got, []int{1, 2, 3}) {
		t.Errorf("got %v, want [1 2 3]", got)
	}
}

// Clear and Close end a long retry wait at once.
func TestClearEndsALongRetryWait(t *testing.T) {
	q := New[int](&Options{MaxRetries: 2, RetryDelay: time.Hour})
	calls := 0
	var mu sync.Mutex
	q.Consume(func(int) error { mu.Lock(); calls++; mu.Unlock(); return errors.New("always") })
	q.Push(1)
	time.Sleep(20 * time.Millisecond)
	q.Clear()
	drainOrFail(t, q)
	q.Push(2)
	time.Sleep(20 * time.Millisecond)
	done := make(chan struct{})
	go func() { q.Close(); close(done) }()
	select {
	case <-done:
	case <-time.After(5 * time.Second):
		t.Fatal("Close waited for the retry delay")
	}
	mu.Lock()
	defer mu.Unlock()
	if calls != 2 {
		t.Errorf("calls %d, want 2", calls)
	}
}

// The queue as a machine (qm* in Level3.lean). The tests above about Drain, Clear, the batch and
// the retried message are the code's side of queue_not_drained_while_a_message_is_out,
// queue_cleared_message_never_comes_back, queue_batch_is_all_or_nothing and
// queue_retried_message_keeps_its_place.

// queue_at_most_one_over_the_limit, queue_one_over_the_limit_can_happen. Found by the Lean model,
// not by reading: the limit is checked when a message is pushed, not when one comes back for
// its retry.
func TestRuleTheSizeLimitHoldsUpToOne(t *testing.T) {
	q := New[int](&Options{MaxSize: 1, MaxRetries: 1, RetryDelay: 60 * time.Millisecond})
	defer q.Close()
	var mu sync.Mutex
	first := true
	var got []int
	q.OnDequeue(func(m int) { mu.Lock(); got = append(got, m); mu.Unlock() })
	q.Consume(func(m int) error {
		mu.Lock()
		defer mu.Unlock()
		if m == 7 && first {
			first = false
			return errors.New("once")
		}
		return nil
	})
	q.Push(7)
	time.Sleep(20 * time.Millisecond) // 7 is out, waiting for its retry: the line is empty
	if !q.Push(8) {                   // so 8 is accepted
		t.Fatal("8 should fit: the line is empty while 7 is out")
	}
	if q.Push(9) { // and the line is full again
		t.Error("9 should be refused")
	}
	q.Pause()
	time.Sleep(120 * time.Millisecond) // 7 comes back to the front of a full line
	if n := q.Size(); n != 2 {
		t.Errorf("size %d, want 2: one over the limit of 1", n)
	}
	q.Resume()
	drainOrFail(t, q)
	mu.Lock()
	defer mu.Unlock()
	if !reflect.DeepEqual(got, []int{7, 8}) {
		t.Errorf("got %v, want [7 8]", got)
	}
}
