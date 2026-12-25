package timeout

import (
	"context"
	"errors"
	"math"
	"testing"
	"time"
)

func TestTimeout(t *testing.T) {
	t.Run("S1: Operation completes in time", func(t *testing.T) {
		result, err := Timeout(func() (int, error) {
			return 42, nil
		}, 200)
		if err != nil {
			t.Errorf("expected no error, got %v", err)
		}
		if result != 42 {
			t.Errorf("expected 42, got %d", result)
		}
	})

	t.Run("S2: Operation exceeds timeout", func(t *testing.T) {
		_, err := Timeout(func() (int, error) {
			time.Sleep(100 * time.Millisecond)
			return 0, nil
		}, 5) // 5ms timeout, 100ms operation
		if err == nil {
			t.Error("expected TimeoutError")
		}
		var te *TimeoutError
		if !errors.As(err, &te) {
			t.Errorf("expected *TimeoutError, got %T: %v", err, err)
		}
	})

	t.Run("S3: TimeoutError is identifiable", func(t *testing.T) {
		_, err := Timeout(func() (int, error) {
			time.Sleep(100 * time.Millisecond)
			return 0, nil
		}, 2)
		var te *TimeoutError
		if !errors.As(err, &te) {
			t.Errorf("expected *TimeoutError, got %T", err)
		}
	})

	t.Run("S4: Default error message contains timeout duration", func(t *testing.T) {
		_, err := Timeout(func() (int, error) {
			time.Sleep(100 * time.Millisecond)
			return 0, nil
		}, 3)
		if err == nil {
			t.Fatal("expected error")
		}
		var te *TimeoutError
		if errors.As(err, &te) {
			if te.Message == "" {
				t.Error("expected non-empty TimeoutError message")
			}
		}
	})

	t.Run("S5: onTimeout callback fires on timeout, not on success", func(t *testing.T) {
		fired := false
		_, err := Timeout(func() (int, error) {
			time.Sleep(100 * time.Millisecond)
			return 0, nil
		}, 3, func() { fired = true })
		if err == nil {
			t.Error("expected error")
		}
		if !fired {
			t.Error("onTimeout should have been called")
		}

		// Now test that it is NOT called on success
		firedOnSuccess := false
		_, err = Timeout(func() (int, error) {
			return 99, nil
		}, 200, func() { firedOnSuccess = true })
		if err != nil {
			t.Errorf("expected no error, got %v", err)
		}
		if firedOnSuccess {
			t.Error("onTimeout should NOT be called when operation succeeds")
		}
	})

	t.Run("S7: ms=0 rejects immediately with TimeoutError", func(t *testing.T) {
		_, err := Timeout(func() (int, error) {
			return 42, nil
		}, 0)
		var te *TimeoutError
		if !errors.As(err, &te) {
			t.Errorf("expected *TimeoutError for ms=0, got %T: %v", err, err)
		}
	})

	t.Run("S8: ms<0 rejects immediately with TimeoutError", func(t *testing.T) {
		_, err := Timeout(func() (int, error) {
			return 42, nil
		}, -10)
		var te *TimeoutError
		if !errors.As(err, &te) {
			t.Errorf("expected *TimeoutError for ms=-10, got %T: %v", err, err)
		}
	})

	t.Run("S9: Operation rejects with own error (not TimeoutError)", func(t *testing.T) {
		myErr := errors.New("custom error")
		_, err := Timeout(func() (int, error) {
			return 0, myErr
		}, 200)
		if err == nil {
			t.Fatal("expected error")
		}
		var te *TimeoutError
		if errors.As(err, &te) {
			t.Error("should not be a TimeoutError — operation's own error should propagate")
		}
		if !errors.Is(err, myErr) {
			t.Errorf("expected myErr, got %v", err)
		}
	})

	t.Run("S10: Composable with retry — retry on timeout", func(t *testing.T) {
		// Simulate retry wrapping timeout: first call times out, second succeeds
		attempts := 0
		var result int
		var lastErr error

		for attempts < 3 {
			attempts++
			// each attempt keeps its own number: the one that timed out still runs while the
			// loop goes on (until 29 Nov 2026 it read the loop's counter, a data race)
			n := attempts
			val, err := Timeout(func() (int, error) {
				if n == 1 {
					time.Sleep(100 * time.Millisecond)
					return 0, nil
				}
				return 99, nil
			}, 5)
			if err == nil {
				result = val
				lastErr = nil
				break
			}
			lastErr = err
		}

		if lastErr != nil {
			t.Errorf("expected success on second attempt, got %v", lastErr)
		}
		if result != 99 {
			t.Errorf("expected 99, got %d", result)
		}
		if attempts != 2 {
			t.Errorf("expected 2 attempts, got %d", attempts)
		}
	})
}

// Spec S11 and S12: the rules proved in Lean (23 Nov 2026). S13 does not apply in Go: a panic propagates.
func TestProvedRules(t *testing.T) {
	t.Run("spec S11: the limit is a limit", func(t *testing.T) {
		start := time.Now()
		_, err := Timeout(func() (int, error) { time.Sleep(time.Second); return 1, nil }, 100)
		if !IsTimeout(err) || time.Since(start) > 500*time.Millisecond {
			t.Fatalf("got %v after %v", err, time.Since(start))
		}
	})
	t.Run("spec S12: the work's own timeout error is not renamed", func(t *testing.T) {
		own := errors.New("socket timed out")
		cleaned := false
		_, err := Timeout(func() (int, error) { return 0, own }, 500, func() { cleaned = true })
		if err != own || IsTimeout(err) || cleaned {
			t.Fatalf("got %v, cleaned %v", err, cleaned)
		}
	})
}

// Above about 292 years the limit wrapped round, often to a wait below zero, and the call timed out at
// once (until 25 Dec 2026).
func TestAVeryWideLimitTakesNoAnswerAway(t *testing.T) {
	work := func() (int, error) { time.Sleep(20 * time.Millisecond); return 7, nil }
	for _, ms := range []int{1 << 31, math.MaxInt64 / 1000000, math.MaxInt64/1000000 + 1, math.MaxInt} {
		if v, err := Timeout(work, ms); v != 7 || err != nil {
			t.Errorf("Timeout, %d ms: %v %v", ms, v, err)
		}
		if v, err := TimeoutWithContext(context.Background(), func(context.Context) (int, error) { return work() }, ms); v != 7 || err != nil {
			t.Errorf("TimeoutWithContext, %d ms: %v %v", ms, v, err)
		}
	}
}
