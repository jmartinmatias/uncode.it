package worker

import (
	"context"
	"errors"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

func TestBasicSubmitAndResult(t *testing.T) {
	w := New(func(ctx context.Context, n int) (int, error) {
		return n * 2, nil
	}, Options{Concurrency: 1})

	w.Start()
	defer w.Stop(context.Background())

	rc := w.Submit(5)
	r := <-rc

	if !r.IsOk {
		t.Fatalf("expected Ok, got error: %v", r.Err)
	}
	if r.Value != 10 {
		t.Fatalf("expected 10, got %d", r.Value)
	}
}

func TestConcurrencyLimit(t *testing.T) {
	var active int64
	var maxActive int64

	w := New(func(ctx context.Context, n int) (int, error) {
		cur := atomic.AddInt64(&active, 1)
		for {
			old := atomic.LoadInt64(&maxActive)
			if cur <= old {
				break
			}
			if atomic.CompareAndSwapInt64(&maxActive, old, cur) {
				break
			}
		}
		time.Sleep(20 * time.Millisecond)
		atomic.AddInt64(&active, -1)
		return n, nil
	}, Options{Concurrency: 3})

	w.Start()

	var channels []<-chan Result[int]
	for i := 0; i < 10; i++ {
		channels = append(channels, w.Submit(i))
	}

	for _, ch := range channels {
		<-ch
	}
	w.Stop(context.Background())

	if atomic.LoadInt64(&maxActive) > 3 {
		t.Fatalf("max concurrent should be <= 3, got %d", atomic.LoadInt64(&maxActive))
	}
}

func TestRetries(t *testing.T) {
	var attempts int64

	w := New(func(ctx context.Context, n int) (int, error) {
		a := atomic.AddInt64(&attempts, 1)
		if a < 3 {
			return 0, errors.New("fail")
		}
		return n, nil
	}, Options{Concurrency: 1, Retries: 3})

	w.Start()
	defer w.Stop(context.Background())

	rc := w.Submit(42)
	r := <-rc

	if !r.IsOk {
		t.Fatalf("expected success after retries, got error: %v", r.Err)
	}
	if r.Value != 42 {
		t.Fatalf("expected 42, got %d", r.Value)
	}
	if atomic.LoadInt64(&attempts) < 3 {
		t.Fatalf("expected at least 3 attempts, got %d", atomic.LoadInt64(&attempts))
	}
}

func TestRetriesExhausted(t *testing.T) {
	w := New(func(ctx context.Context, n int) (int, error) {
		return 0, errors.New("always fail")
	}, Options{Concurrency: 1, Retries: 2})

	w.Start()
	defer w.Stop(context.Background())

	rc := w.Submit(1)
	r := <-rc

	if r.IsOk {
		t.Fatal("expected error after exhausted retries")
	}
	if r.Err.Error() != "always fail" {
		t.Fatalf("expected 'always fail', got %q", r.Err.Error())
	}
}

func TestTaskTimeout(t *testing.T) {
	w := New(func(ctx context.Context, n int) (int, error) {
		select {
		case <-time.After(5 * time.Second):
			return n, nil
		case <-ctx.Done():
			return 0, ctx.Err()
		}
	}, Options{Concurrency: 1, Timeout: 20 * time.Millisecond})

	w.Start()
	defer w.Stop(context.Background())

	rc := w.Submit(1)
	r := <-rc

	if r.IsOk {
		t.Fatal("expected timeout error")
	}
}

func TestPerTaskOptions(t *testing.T) {
	var attempts int64

	w := New(func(ctx context.Context, n int) (int, error) {
		a := atomic.AddInt64(&attempts, 1)
		if a < 2 {
			return 0, errors.New("retry me")
		}
		return n, nil
	}, Options{Concurrency: 1})

	w.Start()
	defer w.Stop(context.Background())

	rc := w.SubmitWithOptions(7, TaskOptions{Retries: 3})
	r := <-rc

	if !r.IsOk {
		t.Fatalf("expected success with per-task retries, got error: %v", r.Err)
	}
}

func TestGracefulStop(t *testing.T) {
	w := New(func(ctx context.Context, n int) (int, error) {
		time.Sleep(30 * time.Millisecond)
		return n, nil
	}, Options{Concurrency: 2})

	w.Start()

	var results []<-chan Result[int]
	for i := 0; i < 4; i++ {
		results = append(results, w.Submit(i))
	}

	// Give tasks a moment to start.
	time.Sleep(10 * time.Millisecond)
	w.Stop(context.Background())

	if w.Status() != Stopped {
		t.Fatalf("expected Stopped, got %d", w.Status())
	}
}

func TestKill(t *testing.T) {
	w := New(func(ctx context.Context, n int) (int, error) {
		select {
		case <-time.After(10 * time.Second):
			return n, nil
		case <-ctx.Done():
			return 0, ctx.Err()
		}
	}, Options{Concurrency: 2})

	w.Start()
	w.Submit(1)
	w.Submit(2)

	time.Sleep(10 * time.Millisecond)
	w.Kill()

	if w.Status() != Stopped {
		t.Fatalf("expected Stopped after Kill, got %d", w.Status())
	}
}

func TestMetrics(t *testing.T) {
	var callCount int64
	w := New(func(ctx context.Context, n int) (int, error) {
		c := atomic.AddInt64(&callCount, 1)
		if c%3 == 0 {
			return 0, errors.New("fail")
		}
		return n, nil
	}, Options{Concurrency: 2})

	w.Start()

	var channels []<-chan Result[int]
	for i := 0; i < 9; i++ {
		channels = append(channels, w.Submit(i))
	}
	for _, ch := range channels {
		<-ch
	}

	w.Stop(context.Background())

	m := w.Metrics()
	if m.Completed+m.Failed != 9 {
		t.Fatalf("expected 9 total, got completed=%d failed=%d", m.Completed, m.Failed)
	}
	if m.Failed != 3 {
		t.Fatalf("expected 3 failed, got %d", m.Failed)
	}
	if m.AvgDuration <= 0 {
		t.Fatal("expected positive avg duration")
	}
}

func TestEventCallbacks(t *testing.T) {
	w := New(func(ctx context.Context, n int) (int, error) {
		return n, nil
	}, Options{Concurrency: 1})

	var events []string
	var mu sync.Mutex

	w.OnWorkerStart(func() {
		mu.Lock()
		events = append(events, "worker:start")
		mu.Unlock()
	})
	w.OnWorkerStop(func() {
		mu.Lock()
		events = append(events, "worker:stop")
		mu.Unlock()
	})
	w.OnTaskStart(func(input int) {
		mu.Lock()
		events = append(events, "task:start")
		mu.Unlock()
	})
	w.OnTaskComplete(func(input int, result int, duration time.Duration) {
		mu.Lock()
		events = append(events, "task:complete")
		mu.Unlock()
	})

	w.Start()
	rc := w.Submit(1)
	<-rc
	w.Stop(context.Background())

	// Allow events to propagate.
	time.Sleep(10 * time.Millisecond)

	mu.Lock()
	defer mu.Unlock()

	has := func(name string) bool {
		for _, e := range events {
			if e == name {
				return true
			}
		}
		return false
	}

	if !has("worker:start") {
		t.Fatal("missing worker:start event")
	}
	if !has("task:start") {
		t.Fatal("missing task:start event")
	}
	if !has("task:complete") {
		t.Fatal("missing task:complete event")
	}
	if !has("worker:stop") {
		t.Fatal("missing worker:stop event")
	}
}

func TestTaskErrorEvent(t *testing.T) {
	w := New(func(ctx context.Context, n int) (int, error) {
		return 0, errors.New("boom")
	}, Options{Concurrency: 1})

	var errorCount int64
	w.OnTaskError(func(input int, err error) {
		atomic.AddInt64(&errorCount, 1)
	})

	w.Start()
	rc := w.Submit(1)
	<-rc
	w.Stop(context.Background())

	time.Sleep(10 * time.Millisecond)

	if atomic.LoadInt64(&errorCount) == 0 {
		t.Fatal("expected task error event")
	}
}

func TestSubmitBeforeStart(t *testing.T) {
	w := New(func(ctx context.Context, n int) (int, error) {
		return n * 10, nil
	}, Options{Concurrency: 1})

	// Submit before starting.
	rc := w.Submit(3)

	w.Start()
	r := <-rc

	w.Stop(context.Background())

	if !r.IsOk {
		t.Fatalf("expected success, got error: %v", r.Err)
	}
	if r.Value != 30 {
		t.Fatalf("expected 30, got %d", r.Value)
	}
}

func TestStatusTransitions(t *testing.T) {
	w := New(func(ctx context.Context, n int) (int, error) {
		return n, nil
	}, Options{Concurrency: 1})

	if w.Status() != Idle {
		t.Fatalf("expected Idle, got %d", w.Status())
	}

	w.Start()
	if w.Status() != Running {
		t.Fatalf("expected Running, got %d", w.Status())
	}

	w.Stop(context.Background())
	if w.Status() != Stopped {
		t.Fatalf("expected Stopped, got %d", w.Status())
	}
}

func TestSubmitAfterStop(t *testing.T) {
	w := New(func(ctx context.Context, n int) (int, error) {
		return n, nil
	}, Options{Concurrency: 1})

	w.Start()
	w.Stop(context.Background())

	rc := w.Submit(1)
	r := <-rc

	if r.IsOk {
		t.Fatal("expected error from submit after stop")
	}
}

func TestUnsubscribeEvent(t *testing.T) {
	w := New(func(ctx context.Context, n int) (int, error) {
		return n, nil
	}, Options{Concurrency: 1})

	var count int64
	unsub := w.OnTaskComplete(func(input int, result int, duration time.Duration) {
		atomic.AddInt64(&count, 1)
	})

	w.Start()
	<-w.Submit(1)
	time.Sleep(5 * time.Millisecond)

	unsub()

	<-w.Submit(2)
	time.Sleep(5 * time.Millisecond)

	w.Stop(context.Background())

	if atomic.LoadInt64(&count) != 1 {
		t.Fatalf("expected exactly 1 event before unsub, got %d", atomic.LoadInt64(&count))
	}
}

func TestConcurrentSubmit(t *testing.T) {
	w := New(func(ctx context.Context, n int) (int, error) {
		return n, nil
	}, Options{Concurrency: 4})

	w.Start()

	var wg sync.WaitGroup
	var results sync.Map
	for i := 0; i < 100; i++ {
		wg.Add(1)
		go func(n int) {
			defer wg.Done()
			rc := w.Submit(n)
			r := <-rc
			if r.IsOk {
				results.Store(n, r.Value)
			}
		}(i)
	}
	wg.Wait()
	w.Stop(context.Background())

	count := 0
	results.Range(func(_, _ any) bool {
		count++
		return true
	})
	if count != 100 {
		t.Fatalf("expected 100 results, got %d", count)
	}
}
