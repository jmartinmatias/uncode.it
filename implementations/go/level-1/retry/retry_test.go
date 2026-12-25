package retry

import (
	"context"
	"errors"
	"testing"
	"time"
)

func TestRetry(t *testing.T) {
	t.Run("S1: Succeeds first try", func(t *testing.T) {
		attempts := 0
		result, err := Retry(func() (int, error) {
			attempts++
			return 42, nil
		})
		if err != nil {
			t.Errorf("expected no error, got %v", err)
		}
		if result != 42 {
			t.Errorf("expected 42, got %d", result)
		}
		if attempts != 1 {
			t.Errorf("expected 1 attempt, got %d", attempts)
		}
	})

	t.Run("S2: Fails then succeeds", func(t *testing.T) {
		attempts := 0
		result, err := Retry(func() (string, error) {
			attempts++
			if attempts < 3 {
				return "", errors.New("not yet")
			}
			return "success", nil
		}, Options{MaxAttempts: 5, DelayMs: 0})
		if err != nil {
			t.Errorf("expected no error, got %v", err)
		}
		if result != "success" {
			t.Errorf("expected success, got %s", result)
		}
		if attempts != 3 {
			t.Errorf("expected 3 attempts, got %d", attempts)
		}
	})

	t.Run("S3: All attempts fail — returns last error", func(t *testing.T) {
		lastErr := errors.New("final failure")
		attempts := 0
		_, err := Retry(func() (int, error) {
			attempts++
			return 0, lastErr
		}, Options{MaxAttempts: 3, DelayMs: 0})
		if err == nil {
			t.Error("expected error, got nil")
		}
		if attempts != 3 {
			t.Errorf("expected 3 attempts, got %d", attempts)
		}
	})

	t.Run("S6: Fixed backoff", func(t *testing.T) {
		attempts := 0
		delays := []time.Duration{}
		var lastTime time.Time

		_, err := Retry(func() (int, error) {
			now := time.Now()
			if attempts > 0 {
				delays = append(delays, now.Sub(lastTime))
			}
			lastTime = now
			attempts++
			return 0, errors.New("always fail")
		}, Options{
			MaxAttempts: 3,
			DelayMs:     10,
			Backoff:     "fixed",
		})
		if err == nil {
			t.Error("expected error")
		}
		// Should have 2 delays (between attempts 1→2 and 2→3)
		if len(delays) != 2 {
			t.Fatalf("expected 2 delays, got %d", len(delays))
		}
		// Each delay should be ~10ms
		for i, d := range delays {
			if d < 5*time.Millisecond || d > 100*time.Millisecond {
				t.Errorf("delay[%d] = %v, expected ~10ms", i, d)
			}
		}
	})

	t.Run("S5: Linear backoff", func(t *testing.T) {
		attempts := 0
		delays := []time.Duration{}
		var lastTime time.Time

		_, err := Retry(func() (int, error) {
			now := time.Now()
			if attempts > 0 {
				delays = append(delays, now.Sub(lastTime))
			}
			lastTime = now
			attempts++
			return 0, errors.New("always fail")
		}, Options{
			MaxAttempts: 3,
			DelayMs:     5,
			Backoff:     "linear",
		})
		if err == nil {
			t.Error("expected error")
		}
		// delay[0] = 5ms (attempt 1 * 5ms), delay[1] = 10ms (attempt 2 * 5ms)
		if len(delays) != 2 {
			t.Fatalf("expected 2 delays, got %d", len(delays))
		}
		if delays[1] < delays[0] {
			t.Errorf("linear backoff: delay[1]=%v should be >= delay[0]=%v", delays[1], delays[0])
		}
	})

	t.Run("S7: shouldRetry stops early", func(t *testing.T) {
		attempts := 0
		sentinelMsg := "code 404"
		_, err := Retry(func() (int, error) {
			attempts++
			return 0, errors.New(sentinelMsg)
		}, Options{
			MaxAttempts: 5,
			DelayMs:     0,
			ShouldRetry: func(err error, _ int) bool {
				return err.Error() != sentinelMsg
			},
		})
		if err == nil {
			t.Error("expected error")
		}
		if attempts != 1 {
			t.Errorf("expected 1 attempt (no retry), got %d", attempts)
		}
	})

	t.Run("S8: onRetry called with correct args", func(t *testing.T) {
		var retryArgs []struct {
			err     error
			attempt int
		}
		retryErr := errors.New("fail")
		attempts := 0
		_, _ = Retry(func() (int, error) {
			attempts++
			if attempts < 3 {
				return 0, retryErr
			}
			return 99, nil
		}, Options{
			MaxAttempts: 5,
			DelayMs:     0,
			OnRetry: func(err error, attempt int) {
				retryArgs = append(retryArgs, struct {
					err     error
					attempt int
				}{err, attempt})
			},
		})
		// Should have been called twice (after attempt 1 and 2)
		if len(retryArgs) != 2 {
			t.Fatalf("expected 2 onRetry calls, got %d", len(retryArgs))
		}
		if retryArgs[0].attempt != 1 {
			t.Errorf("first onRetry attempt should be 1, got %d", retryArgs[0].attempt)
		}
		if retryArgs[1].attempt != 2 {
			t.Errorf("second onRetry attempt should be 2, got %d", retryArgs[1].attempt)
		}
	})

	t.Run("S9: Default options work", func(t *testing.T) {
		// With no options, should retry 3 times
		attempts := 0
		_, err := Retry(func() (int, error) {
			attempts++
			return 0, errors.New("always fail")
		}, Options{DelayMs: 0}) // override delay to keep test fast
		if err == nil {
			t.Error("expected error")
		}
		if attempts != 3 {
			t.Errorf("expected 3 attempts (default MaxAttempts), got %d", attempts)
		}
	})

	t.Run("S10: maxAttempts=1 means no retries", func(t *testing.T) {
		attempts := 0
		_, err := Retry(func() (int, error) {
			attempts++
			return 0, errors.New("fail")
		}, Options{MaxAttempts: 1, DelayMs: 0})
		if err == nil {
			t.Error("expected error")
		}
		if attempts != 1 {
			t.Errorf("expected exactly 1 attempt, got %d", attempts)
		}
	})

	t.Run("S11: Operation returns value", func(t *testing.T) {
		result, err := Retry(func() (map[string]any, error) {
			return map[string]any{"status": "ok", "code": 200}, nil
		})
		if err != nil {
			t.Errorf("expected no error, got %v", err)
		}
		if result["status"] != "ok" {
			t.Errorf("expected status=ok, got %v", result["status"])
		}
	})
}

// Spec S4 (corrected), S13, S14, S16 and the default delay: the rules proved in Lean (23 Nov 2026).
func TestProvedRules(t *testing.T) {
	t.Run("spec S4: exponential waits are 40, 80, 160 and none after the last", func(t *testing.T) {
		var at []time.Time
		_, _ = Retry(func() (int, error) { at = append(at, time.Now()); return 0, errors.New("x") },
			Options{MaxAttempts: 4, DelayMs: 40})
		ended := time.Now()
		if len(at) != 4 {
			t.Fatalf("attempts %d", len(at))
		}
		for i, want := range []int{40, 80, 160} {
			got := int(at[i+1].Sub(at[i]) / time.Millisecond)
			if got < want-5 || got >= want+35 {
				t.Errorf("wait %d: got %d ms, want about %d", i+1, got, want)
			}
		}
		if ended.Sub(at[3]) > 30*time.Millisecond {
			t.Errorf("waited %v after the last attempt", ended.Sub(at[3]))
		}
	})
	t.Run("spec S13: at least one attempt (0 and below mean the default 3 in Go)", func(t *testing.T) {
		for _, max := range []int{0, -3} {
			calls := 0
			v, err := Retry(func() (string, error) { calls++; return "ran", nil }, Options{MaxAttempts: max})
			if v != "ran" || err != nil || calls != 1 {
				t.Errorf("max %d: %v %v %d", max, v, err, calls)
			}
		}
	})
	t.Run("spec S14: 4 attempts mean 3 OnRetry calls, numbered 1 to 3", func(t *testing.T) {
		calls := 0
		var seen []int
		_, _ = Retry(func() (int, error) { calls++; return 0, errors.New("x") },
			Options{MaxAttempts: 4, OnRetry: func(_ error, n int) { seen = append(seen, n) }})
		if calls != 4 || len(seen) != 3 || seen[0] != 1 || seen[2] != 3 {
			t.Errorf("calls %d seen %v", calls, seen)
		}
	})
	t.Run("spec S16: a negative delay never hides the error", func(t *testing.T) {
		boom := errors.New("boom")
		calls := 0
		_, err := Retry(func() (int, error) { calls++; return 0, boom }, Options{MaxAttempts: 2, DelayMs: -5, Backoff: BackoffFixed})
		if calls != 2 || !errors.Is(err, boom) {
			t.Errorf("calls %d err %v", calls, err)
		}
	})
	t.Run("no options at all: the default base delay is 1000 ms", func(t *testing.T) {
		start := time.Now()
		calls := 0
		_, _ = Retry(func() (int, error) {
			calls++
			if calls == 2 {
				return 1, nil
			}
			return 0, errors.New("x")
		})
		if waited := time.Since(start); calls != 2 || waited < 900*time.Millisecond || waited > 1500*time.Millisecond {
			t.Errorf("calls %d, waited %v", calls, waited)
		}
	})
	// Fault found on 25 Dec 2026 by scripts/retry_diff.py: a negative delay counted as the default, 1000 ms.
	t.Run("a negative delay means no delay", func(t *testing.T) {
		boom := errors.New("boom")
		start := time.Now()
		o := Options{MaxAttempts: 2, DelayMs: -5}
		_, err := Retry(func() (int, error) { return 0, boom }, o)
		_, errCtx := RetryWithContext(context.Background(), func(context.Context) (int, error) { return 0, boom }, o)
		if waited := time.Since(start); waited > 500*time.Millisecond || !errors.Is(err, boom) || !errors.Is(errCtx, boom) {
			t.Errorf("waited %v, errors %v and %v", waited, err, errCtx)
		}
	})
}
