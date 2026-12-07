package queue

import (
	"context"
	"errors"
	"reflect"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

func TestPushAndSize(t *testing.T) {
	t.Run("push increases size", func(t *testing.T) {
		q := New[int](nil)
		defer q.Close()
		q.Push(1)
		q.Push(2)
		if q.Size() != 2 {
			t.Errorf("expected size 2, got %d", q.Size())
		}
	})

	t.Run("push rejects when full", func(t *testing.T) {
		q := New[int](&Options{MaxSize: 2})
		defer q.Close()
		q.Push(1)
		q.Push(2)
		ok := q.Push(3)
		if ok {
			t.Error("expected push to be rejected")
		}
		if q.Size() != 2 {
			t.Errorf("expected size 2, got %d", q.Size())
		}
	})
}

func TestPushBatch(t *testing.T) {
	t.Run("push batch adds all items", func(t *testing.T) {
		q := New[int](nil)
		defer q.Close()
		ok := q.PushBatch([]int{1, 2, 3})
		if !ok {
			t.Error("expected batch push to succeed")
		}
		if q.Size() != 3 {
			t.Errorf("expected size 3, got %d", q.Size())
		}
	})

	t.Run("push batch rejects when exceeds max size", func(t *testing.T) {
		q := New[int](&Options{MaxSize: 2})
		defer q.Close()
		ok := q.PushBatch([]int{1, 2, 3})
		if ok {
			t.Error("expected batch to be rejected")
		}
		if q.Size() != 0 {
			t.Errorf("expected size 0, got %d", q.Size())
		}
	})
}

func TestFIFOOrdering(t *testing.T) {
	t.Run("messages consumed in FIFO order", func(t *testing.T) {
		q := New[int](&Options{RetryDelay: time.Millisecond})
		defer q.Close()

		var mu sync.Mutex
		var received []int
		done := make(chan struct{})

		q.Push(1)
		q.Push(2)
		q.Push(3)

		q.Consume(func(item int) error {
			mu.Lock()
			received = append(received, item)
			if len(received) == 3 {
				mu.Unlock()
				close(done)
				return nil
			}
			mu.Unlock()
			return nil
		})

		select {
		case <-done:
		case <-time.After(time.Second):
			t.Fatal("timeout waiting for messages")
		}

		mu.Lock()
		defer mu.Unlock()
		if !reflect.DeepEqual(received, []int{1, 2, 3}) {
			t.Errorf("expected [1 2 3], got %v", received)
		}
	})
}

func TestPeek(t *testing.T) {
	t.Run("peek returns first without consuming", func(t *testing.T) {
		q := New[string](nil)
		defer q.Close()
		q.Push("first")
		q.Push("second")

		val, ok := q.Peek()
		if !ok || val != "first" {
			t.Errorf("expected 'first', got %v", val)
		}
		if q.Size() != 2 {
			t.Errorf("peek should not change size")
		}
	})

	t.Run("peek on empty returns false", func(t *testing.T) {
		q := New[int](nil)
		defer q.Close()
		_, ok := q.Peek()
		if ok {
			t.Error("expected ok=false for empty queue")
		}
	})
}

func TestClear(t *testing.T) {
	t.Run("clear removes all pending messages", func(t *testing.T) {
		q := New[int](nil)
		defer q.Close()
		q.Push(1)
		q.Push(2)
		q.Clear()
		if q.Size() != 0 {
			t.Errorf("expected size 0 after clear, got %d", q.Size())
		}
	})
}

func TestConsume(t *testing.T) {
	t.Run("consumer processes messages", func(t *testing.T) {
		q := New[int](&Options{RetryDelay: time.Millisecond})
		defer q.Close()

		done := make(chan int, 1)
		q.Push(42)
		q.Consume(func(item int) error {
			done <- item
			return nil
		})

		select {
		case v := <-done:
			if v != 42 {
				t.Errorf("expected 42, got %d", v)
			}
		case <-time.After(time.Second):
			t.Fatal("timeout")
		}
	})

	t.Run("unsubscribe stops consumer", func(t *testing.T) {
		q := New[int](&Options{RetryDelay: time.Millisecond})
		defer q.Close()

		var count atomic.Int32
		unsub := q.Consume(func(item int) error {
			count.Add(1)
			return nil
		})
		unsub()

		q.Push(1)
		time.Sleep(50 * time.Millisecond)
		if count.Load() != 0 {
			t.Errorf("expected 0 after unsubscribe, got %d", count.Load())
		}
	})
}

func TestRoundRobin(t *testing.T) {
	t.Run("multiple consumers receive round-robin", func(t *testing.T) {
		q := New[int](&Options{RetryDelay: time.Millisecond})
		defer q.Close()

		var mu sync.Mutex
		c1 := []int{}
		c2 := []int{}
		done := make(chan struct{})
		var total atomic.Int32

		q.Consume(func(item int) error {
			mu.Lock()
			c1 = append(c1, item)
			mu.Unlock()
			if total.Add(1) == 4 {
				close(done)
			}
			return nil
		})
		q.Consume(func(item int) error {
			mu.Lock()
			c2 = append(c2, item)
			mu.Unlock()
			if total.Add(1) == 4 {
				close(done)
			}
			return nil
		})

		q.Push(1)
		q.Push(2)
		q.Push(3)
		q.Push(4)

		select {
		case <-done:
		case <-time.After(time.Second):
			t.Fatal("timeout waiting for round-robin")
		}

		mu.Lock()
		defer mu.Unlock()
		if len(c1)+len(c2) != 4 {
			t.Errorf("expected 4 total, got %d + %d", len(c1), len(c2))
		}
		// With round-robin, expect 2 each.
		if len(c1) != 2 || len(c2) != 2 {
			t.Errorf("expected 2 each, got c1=%v c2=%v", c1, c2)
		}
	})
}

func TestRetry(t *testing.T) {
	t.Run("message retries on handler error then succeeds", func(t *testing.T) {
		q := New[string](&Options{MaxRetries: 3, RetryDelay: 5 * time.Millisecond})
		defer q.Close()

		var attempts atomic.Int32
		done := make(chan struct{})

		q.Consume(func(item string) error {
			n := attempts.Add(1)
			if n < 3 {
				return errors.New("transient")
			}
			close(done)
			return nil
		})

		q.Push("msg")

		select {
		case <-done:
		case <-time.After(2 * time.Second):
			t.Fatal("timeout waiting for retry")
		}

		if attempts.Load() != 3 {
			t.Errorf("expected 3 attempts, got %d", attempts.Load())
		}
	})
}

func TestDeadLetter(t *testing.T) {
	t.Run("message goes to dead-letter after max retries", func(t *testing.T) {
		q := New[string](&Options{MaxRetries: 2, RetryDelay: 5 * time.Millisecond})
		defer q.Close()

		var dlEvent atomic.Int32
		q.OnDeadLetter(func(item string) {
			dlEvent.Add(1)
		})

		q.Consume(func(item string) error {
			return errors.New("always fails")
		})

		q.Push("doomed")

		// Wait for dead-letter to appear.
		deadline := time.After(2 * time.Second)
		for {
			select {
			case <-deadline:
				t.Fatal("timeout waiting for dead-letter")
			default:
			}
			// The listener is told after the list is written, so wait for both.
			dl := q.DeadLetters()
			if len(dl) == 1 && dl[0] == "doomed" && dlEvent.Load() >= 1 {
				break
			}
			time.Sleep(10 * time.Millisecond)
		}

		if dlEvent.Load() != 1 {
			t.Errorf("expected 1 dead-letter event, got %d", dlEvent.Load())
		}
	})
}

func TestPauseResume(t *testing.T) {
	t.Run("pause stops consumption, resume restarts", func(t *testing.T) {
		q := New[int](&Options{RetryDelay: time.Millisecond})
		defer q.Close()

		var mu sync.Mutex
		var received []int

		q.Consume(func(item int) error {
			mu.Lock()
			received = append(received, item)
			mu.Unlock()
			return nil
		})

		q.Pause()
		q.Push(1)
		q.Push(2)
		time.Sleep(50 * time.Millisecond)

		mu.Lock()
		if len(received) != 0 {
			t.Errorf("expected 0 received while paused, got %d", len(received))
		}
		mu.Unlock()

		done := make(chan struct{})
		go func() {
			for {
				mu.Lock()
				n := len(received)
				mu.Unlock()
				if n >= 2 {
					close(done)
					return
				}
				time.Sleep(5 * time.Millisecond)
			}
		}()

		q.Resume()

		select {
		case <-done:
		case <-time.After(time.Second):
			t.Fatal("timeout waiting for resumed consumption")
		}

		mu.Lock()
		defer mu.Unlock()
		if !reflect.DeepEqual(received, []int{1, 2}) {
			t.Errorf("expected [1 2], got %v", received)
		}
	})
}

func TestDrain(t *testing.T) {
	t.Run("drain waits until queue is empty", func(t *testing.T) {
		q := New[int](&Options{RetryDelay: time.Millisecond})
		defer q.Close()

		q.Consume(func(item int) error {
			time.Sleep(5 * time.Millisecond)
			return nil
		})

		q.Push(1)
		q.Push(2)
		q.Push(3)

		ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
		defer cancel()

		err := q.Drain(ctx)
		if err != nil {
			t.Fatalf("drain error: %v", err)
		}
		if q.Size() != 0 {
			t.Errorf("expected empty queue after drain, got %d", q.Size())
		}
	})

	t.Run("drain returns immediately if queue is empty", func(t *testing.T) {
		q := New[int](nil)
		defer q.Close()

		ctx, cancel := context.WithTimeout(context.Background(), 100*time.Millisecond)
		defer cancel()

		err := q.Drain(ctx)
		if err != nil {
			t.Fatalf("drain error: %v", err)
		}
	})

	t.Run("drain respects context cancellation", func(t *testing.T) {
		q := New[int](&Options{RetryDelay: time.Millisecond})
		defer q.Close()

		q.Push(1)
		// No consumer, so drain will block.

		ctx, cancel := context.WithTimeout(context.Background(), 20*time.Millisecond)
		defer cancel()

		err := q.Drain(ctx)
		if err == nil {
			t.Error("expected context cancellation error")
		}
	})
}

func TestEvents(t *testing.T) {
	t.Run("enqueue event fires on push", func(t *testing.T) {
		q := New[int](nil)
		defer q.Close()

		var got int
		q.OnEnqueue(func(item int) {
			got = item
		})
		q.Push(42)

		if got != 42 {
			t.Errorf("expected enqueue event with 42, got %d", got)
		}
	})

	t.Run("dequeue event fires on successful consumption", func(t *testing.T) {
		q := New[string](&Options{RetryDelay: time.Millisecond})
		defer q.Close()

		done := make(chan string, 1)
		q.OnDequeue(func(item string) {
			done <- item
		})

		q.Consume(func(item string) error { return nil })
		q.Push("hello")

		select {
		case v := <-done:
			if v != "hello" {
				t.Errorf("expected 'hello', got %v", v)
			}
		case <-time.After(time.Second):
			t.Fatal("timeout waiting for dequeue event")
		}
	})

	t.Run("retry event fires on handler error", func(t *testing.T) {
		q := New[int](&Options{MaxRetries: 2, RetryDelay: 5 * time.Millisecond})
		defer q.Close()

		var retryCount atomic.Int32
		q.OnRetry(func(item int, attempt int) {
			retryCount.Add(1)
		})

		var attempts atomic.Int32
		q.Consume(func(item int) error {
			if attempts.Add(1) <= 1 {
				return errors.New("fail")
			}
			return nil
		})
		q.Push(1)

		time.Sleep(200 * time.Millisecond)
		if retryCount.Load() < 1 {
			t.Errorf("expected at least 1 retry event, got %d", retryCount.Load())
		}
	})
}

func TestConcurrentPush(t *testing.T) {
	t.Run("concurrent pushes are safe", func(t *testing.T) {
		q := New[int](nil)
		defer q.Close()

		var wg sync.WaitGroup
		for i := 0; i < 100; i++ {
			wg.Add(1)
			go func(v int) {
				defer wg.Done()
				q.Push(v)
			}(i)
		}
		wg.Wait()

		if q.Size() != 100 {
			t.Errorf("expected size 100, got %d", q.Size())
		}
	})
}

func TestDefaultOptions(t *testing.T) {
	t.Run("nil options uses defaults", func(t *testing.T) {
		q := New[int](nil)
		defer q.Close()
		if q.opts.MaxRetries != 3 {
			t.Errorf("expected default MaxRetries=3, got %d", q.opts.MaxRetries)
		}
		if q.opts.RetryDelay != time.Second {
			t.Errorf("expected default RetryDelay=1s, got %v", q.opts.RetryDelay)
		}
		if q.opts.MaxSize != 0 {
			t.Errorf("expected default MaxSize=0, got %d", q.opts.MaxSize)
		}
	})
}
