package retry

import (
	"errors"
	"math"
	"testing"
	"time"
)

func TestDelayNeverWrapsRound(t *testing.T) {
	const longest = time.Duration(math.MaxInt64/time.Millisecond) * time.Millisecond
	for _, backoff := range []string{BackoffFixed, BackoffLinear, BackoffExponential} {
		for _, base := range []int{1, 1000, math.MaxInt64 / 1000, math.MaxInt64} {
			last := time.Duration(0)
			for attempt := 1; attempt <= 200; attempt++ {
				d := delay(base, attempt, backoff)
				if d < last || d <= 0 || d > longest {
					t.Fatalf("%s, base %d, attempt %d: %v after %v", backoff, base, attempt, d, last)
				}
				last = d
			}
		}
	}
	if d := delay(100, 3, BackoffExponential); d != 400*time.Millisecond {
		t.Fatalf("got %v, want 400ms", d)
	}
	if d := delay(100, 3, BackoffLinear); d != 300*time.Millisecond {
		t.Fatalf("got %v, want 300ms", d)
	}
}

// SPEC: "A negative delay means no delay."
func TestNegativeDelayDoesNotWait(t *testing.T) {
	start := time.Now()
	_, err := Retry(func() (int, error) { return 0, errors.New("boom") }, Options{MaxAttempts: 3, DelayMs: -5})
	if err == nil {
		t.Fatal("it fails")
	}
	if took := time.Since(start); took > 500*time.Millisecond {
		t.Fatalf("waited %v", took)
	}
}
