package timeout

import (
	"context"
	"errors"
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
