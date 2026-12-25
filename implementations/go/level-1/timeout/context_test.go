package timeout

import (
	"context"
	"errors"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

// TimeoutWithContext had no test until 29 Nov 2026.
func TestTimeoutWithContext(t *testing.T) {
	t.Run("in time, the operation's own answer", func(t *testing.T) {
		v, err := TimeoutWithContext(context.Background(), func(context.Context) (int, error) { return 7, nil }, 100)
		if v != 7 || err != nil {
			t.Fatalf("%v %v", v, err)
		}
	})
	t.Run("too slow, a timeout, and the operation's context is done", func(t *testing.T) {
		seen := make(chan error, 1)
		called := false
		_, err := TimeoutWithContext(context.Background(), func(ctx context.Context) (int, error) {
			<-ctx.Done()
			seen <- ctx.Err()
			return 0, ctx.Err()
		}, 20, func() { called = true })
		if !IsTimeout(err) || !called {
			t.Fatalf("err %v, onTimeout %v", err, called)
		}
		if e := <-seen; !errors.Is(e, context.DeadlineExceeded) {
			t.Fatalf("the operation saw %v", e)
		}
	})
	t.Run("cancelled by the caller, the cancellation, not a timeout", func(t *testing.T) {
		parent, cancel := context.WithCancel(context.Background())
		go func() { time.Sleep(10 * time.Millisecond); cancel() }()
		called := false
		_, err := TimeoutWithContext(parent, func(ctx context.Context) (int, error) {
			<-ctx.Done()
			return 0, ctx.Err()
		}, 1000, func() { called = true })
		if IsTimeout(err) || called || !errors.Is(err, context.Canceled) {
			t.Fatalf("err %v, onTimeout %v", err, called)
		}
	})
}

// The limit passes and the operation, which watches its context, ends at once with the context's
// error, while the caller's goroutine has not come to its wait yet. Until 25 Dec 2026 the caller then
// got "context deadline exceeded" in place of TimeoutError. Many calls are made at once, so that some
// callers are kept from their wait for longer than the limit; right code passes whatever the machine does.
func TestTheLimitComesFirstOnAMachineThatStalls(t *testing.T) {
	const calls = 60000
	var wrong atomic.Int32
	var all sync.WaitGroup
	for range calls {
		all.Add(1)
		go func() {
			defer all.Done()
			_, err := TimeoutWithContext(context.Background(), func(ctx context.Context) (int, error) {
				<-ctx.Done()
				return 0, ctx.Err()
			}, 1)
			if !IsTimeout(err) {
				wrong.Add(1)
			}
		}()
	}
	all.Wait()
	if n := wrong.Load(); n > 0 {
		t.Fatalf("%d of %d calls gave the context's error in place of TimeoutError", n, calls)
	}
}

// S15: an operation that ends in time finds its context alive to the end.
func TestAnOperationThatEndsInTimeIsNotTold(t *testing.T) {
	var at error = errors.New("not run")
	v, err := TimeoutWithContext(context.Background(), func(ctx context.Context) (int, error) {
		time.Sleep(5 * time.Millisecond)
		at = ctx.Err()
		return 7, nil
	}, 5000)
	if v != 7 || err != nil || at != nil {
		t.Fatal(v, err, at)
	}
}

// S16: a limit inside a limit: the operation is told by the outer one.
func TestALimitInsideALimitIsPassedOn(t *testing.T) {
	told := make(chan error, 1)
	_, err := TimeoutWithContext(context.Background(), func(ctx context.Context) (int, error) {
		return TimeoutWithContext(ctx, func(ctx context.Context) (int, error) {
			<-ctx.Done()
			told <- ctx.Err()
			return 0, ctx.Err()
		}, 60000)
	}, 20)
	if !IsTimeout(err) {
		t.Fatal(err)
	}
	select {
	case <-told:
	case <-time.After(5 * time.Second):
		t.Fatal("the inner operation was not told")
	}
}
