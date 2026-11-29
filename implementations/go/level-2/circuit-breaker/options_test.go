package circuitbreaker

import (
	"errors"
	"testing"
	"time"
)

// NewWithOptions and its options had no test until 29 Nov 2026.
func TestNewWithOptions(t *testing.T) {
	var changes []string
	failing := true
	cb := NewWithOptions(func(any) (any, error) {
		if failing {
			return nil, errors.New("down")
		}
		return "up", nil
	}, WithFailureThreshold(2), WithSuccessThreshold(2), WithTimeout(50*time.Millisecond),
		WithOnStateChange(func(from, to State) { changes = append(changes, from.String()+">"+to.String()) }))
	at := time.Unix(0, 0)
	cb.now = func() time.Time { return at }
	cb.Call(nil)
	if cb.State() != Closed {
		t.Fatal("opened after one failure; the threshold is 2")
	}
	cb.Call(nil)
	if cb.State() != Open {
		t.Fatal("not open after two failures")
	}
	if _, err := cb.Call(nil); !errors.Is(err, ErrOpenCircuit) {
		t.Fatalf("open, before the timeout: %v", err)
	}
	at = at.Add(60 * time.Millisecond)
	failing = false
	cb.Call(nil)
	if cb.State() != HalfOpen {
		t.Fatalf("one success in half-open closes nothing when two are needed: %v", cb.State())
	}
	cb.Call(nil)
	if cb.State() != Closed {
		t.Fatalf("two successes: %v", cb.State())
	}
	if len(changes) != 3 {
		t.Fatalf("state changes %v", changes)
	}
}
