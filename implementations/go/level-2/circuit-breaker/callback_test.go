package circuitbreaker

import (
	"errors"
	"testing"
	"time"
)

// A callback that panics changes neither the breaker nor the answer of the call.
func TestCallbackThatPanics(t *testing.T) {
	at := time.Unix(0, 0)
	up := false
	cb := New(func(any) (any, error) {
		if !up {
			return nil, errors.New("down")
		}
		return "up", nil
	}, Options{FailureThreshold: 2, SuccessThreshold: 2, TimeoutMs: 1000,
		OnStateChange: func(from, to State) { panic("listener") }})
	cb.now = func() time.Time { return at }
	call := func() (answer string) {
		defer func() {
			if p := recover(); p != nil {
				answer = "a panic came out"
			}
		}()
		v, err := cb.Call(nil)
		if err != nil {
			return err.Error()
		}
		return v.(string)
	}
	for i := 0; i < 2; i++ {
		if got := call(); got != "down" {
			t.Fatalf("failing call %d: got %q", i+1, got)
		}
	}
	if cb.State() != Open {
		t.Fatalf("state %v, want open", cb.State())
	}
	up = true
	at = at.Add(2 * time.Second)
	for i := 0; i < 2; i++ {
		if got := call(); got != "up" {
			t.Fatalf("trial %d: got %q, want up", i+1, got)
		}
	}
	if cb.State() != Closed {
		t.Fatalf("state %v, want closed", cb.State())
	}
}
