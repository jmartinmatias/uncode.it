package retry

import (
	"context"
	"errors"
	"testing"
	"time"
)

// RetryWithContext had no test until 29 Nov 2026.
func TestRetryWithContext(t *testing.T) {
	t.Run("tries again until it works", func(t *testing.T) {
		n := 0
		v, err := RetryWithContext(context.Background(), func(context.Context) (int, error) {
			n++
			if n < 3 {
				return 0, errors.New("not yet")
			}
			return n, nil
		}, Options{MaxAttempts: 5})
		if v != 3 || err != nil {
			t.Fatalf("%v %v", v, err)
		}
	})
	t.Run("a cancelled context stops the waiting between tries", func(t *testing.T) {
		ctx, cancel := context.WithCancel(context.Background())
		n := 0
		start := time.Now()
		go func() { time.Sleep(20 * time.Millisecond); cancel() }()
		_, err := RetryWithContext(ctx, func(context.Context) (int, error) { n++; return 0, errors.New("no") }, Options{MaxAttempts: 5, DelayMs: 1000})
		if !errors.Is(err, context.Canceled) || n != 1 || time.Since(start) > 500*time.Millisecond {
			t.Fatalf("err %v, tries %d, after %v", err, n, time.Since(start))
		}
	})
	t.Run("a context done before the first try runs nothing", func(t *testing.T) {
		ctx, cancel := context.WithCancel(context.Background())
		cancel()
		n := 0
		_, err := RetryWithContext(ctx, func(context.Context) (int, error) { n++; return 1, nil })
		if !errors.Is(err, context.Canceled) || n != 0 {
			t.Fatalf("err %v, tries %d", err, n)
		}
	})
}
