// Added 29 Nov 2026 (Go mutation sweep, scripts/mutation_sweep_go.py): each test here fails under a
// one-token change to the code that the other tests let through.
package retry

import (
	"errors"
	"testing"
	"time"
)

func TestSweepZeroDelayMeansNoWait(t *testing.T) {
	start := time.Now()
	_, err := Retry(func() (int, error) { return 0, errors.New("no") }, Options{MaxAttempts: 2, DelayMs: 0})
	if err == nil {
		t.Fatal("it fails")
	}
	if d := time.Since(start); d > 500*time.Millisecond {
		t.Fatalf("DelayMs 0 waits nothing (the default for a negative value is 1000 ms), took %v", d)
	}
}
