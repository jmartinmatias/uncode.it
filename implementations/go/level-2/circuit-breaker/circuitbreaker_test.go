package circuitbreaker

import (
	"errors"
	"testing"
	"time"
)

var errFail = errors.New("fail")

func alwaysFail(_ any) (any, error)    { return nil, errFail }
func alwaysSucceed(v any) (any, error) { return v, nil }

func TestCircuitBreaker(t *testing.T) {
	t.Run("S1: success in closed state", func(t *testing.T) {
		cb := New(alwaysSucceed, Options{})
		r, err := cb.Call(5)
		if err != nil || r != 5 {
			t.Errorf("expected (5, nil), got (%v, %v)", r, err)
		}
		if cb.State() != Closed {
			t.Errorf("expected Closed, got %v", cb.State())
		}
	})

	t.Run("S2: failures below threshold keep circuit closed", func(t *testing.T) {
		cb := New(alwaysFail, Options{FailureThreshold: 3})
		cb.Call(nil)
		cb.Call(nil)
		if cb.State() != Closed {
			t.Errorf("expected Closed after 2 failures (threshold=3), got %v", cb.State())
		}
	})

	t.Run("S3: threshold reached → open", func(t *testing.T) {
		cb := New(alwaysFail, Options{FailureThreshold: 3})
		cb.Call(nil)
		cb.Call(nil)
		cb.Call(nil)
		if cb.State() != Open {
			t.Errorf("expected Open after 3 failures, got %v", cb.State())
		}
	})

	t.Run("S4: open state — calls fail immediately without invoking fn", func(t *testing.T) {
		called := false
		fn := func(_ any) (any, error) { called = true; return nil, errFail }
		cb := New(fn, Options{FailureThreshold: 1})
		cb.Call(nil) // opens circuit
		called = false
		_, err := cb.Call(nil)
		if !errors.Is(err, ErrOpenCircuit) {
			t.Errorf("expected ErrOpenCircuit, got %v", err)
		}
		if called {
			t.Error("fn should not be called when circuit is open")
		}
	})

	t.Run("S5: open → half-open after timeout", func(t *testing.T) {
		cb := New(alwaysFail, Options{FailureThreshold: 1, TimeoutMs: 50})
		cb.Call(nil) // open
		if cb.State() != Open {
			t.Fatalf("expected Open, got %v", cb.State())
		}
		time.Sleep(80 * time.Millisecond)
		if cb.State() != HalfOpen {
			t.Errorf("expected HalfOpen after timeout, got %v", cb.State())
		}
	})

	t.Run("S6: half-open success → closed", func(t *testing.T) {
		attempt := 0
		fn := func(v any) (any, error) {
			attempt++
			if attempt <= 1 {
				return nil, errFail
			}
			return v, nil
		}
		cb := New(fn, Options{FailureThreshold: 1, TimeoutMs: 50})
		cb.Call(nil) // open
		time.Sleep(80 * time.Millisecond)
		r, err := cb.Call(42)
		if err != nil || r != 42 {
			t.Errorf("expected (42, nil), got (%v, %v)", r, err)
		}
		if cb.State() != Closed {
			t.Errorf("expected Closed after half-open success, got %v", cb.State())
		}
	})

	t.Run("S7: half-open failure → open again", func(t *testing.T) {
		cb := New(alwaysFail, Options{FailureThreshold: 1, TimeoutMs: 50})
		cb.Call(nil) // open
		time.Sleep(80 * time.Millisecond)
		cb.Call(nil) // half-open, fails → open
		if cb.State() != Open {
			t.Errorf("expected Open after half-open failure, got %v", cb.State())
		}
	})

	t.Run("S8: success resets failure counter", func(t *testing.T) {
		attempt := 0
		fn := func(v any) (any, error) {
			attempt++
			if attempt%3 == 0 {
				return nil, errFail
			}
			return v, nil
		}
		cb := New(fn, Options{FailureThreshold: 2})
		// calls 1,2 succeed → counter reset
		// call 3 fails → counter=1
		// calls 4,5 succeed → counter reset, stays closed
		for i := 0; i < 5; i++ {
			cb.Call(nil)
		}
		if cb.State() != Closed {
			t.Errorf("expected Closed, got %v", cb.State())
		}
	})

	t.Run("S9: manual reset", func(t *testing.T) {
		cb := New(alwaysFail, Options{FailureThreshold: 1})
		cb.Call(nil)
		if cb.State() != Open {
			t.Fatalf("expected Open, got %v", cb.State())
		}
		cb.Reset()
		if cb.State() != Closed {
			t.Errorf("expected Closed after Reset(), got %v", cb.State())
		}
	})

	t.Run("S10: onStateChange callback", func(t *testing.T) {
		var changes []string
		cb := New(alwaysFail, Options{
			FailureThreshold: 1,
			OnStateChange: func(from, to State) {
				stateStr := func(s State) string {
					switch s {
					case Closed:
						return "closed"
					case Open:
						return "open"
					case HalfOpen:
						return "half-open"
					}
					return "unknown"
				}
				changes = append(changes, stateStr(from)+"→"+stateStr(to))
			},
		})
		cb.Call(nil)
		if len(changes) != 1 || changes[0] != "closed→open" {
			t.Errorf("expected [closed→open], got %v", changes)
		}
	})

	t.Run("S11: multiple successes needed in half-open (successThreshold=2)", func(t *testing.T) {
		attempt := 0
		fn := func(v any) (any, error) {
			attempt++
			if attempt <= 1 {
				return nil, errFail
			}
			return v, nil
		}
		cb := New(fn, Options{FailureThreshold: 1, SuccessThreshold: 2, TimeoutMs: 50})
		cb.Call(nil) // open
		time.Sleep(80 * time.Millisecond)

		// First success in HalfOpen — still HalfOpen
		cb.Call(1)
		if cb.State() != HalfOpen {
			t.Errorf("expected HalfOpen after 1 success (threshold=2), got %v", cb.State())
		}
		// Second success → Closed
		cb.Call(1)
		if cb.State() != Closed {
			t.Errorf("expected Closed after 2 successes, got %v", cb.State())
		}
	})

	t.Run("Closed-state success resets failure counter", func(t *testing.T) {
		failOnce := true
		fn := func(v any) (any, error) {
			if failOnce {
				failOnce = false
				return nil, errFail
			}
			return v, nil
		}
		cb := New(fn, Options{FailureThreshold: 2})
		cb.Call(nil) // fail 1
		cb.Call(nil) // success — resets counter
		cb.Call(nil) // success
		if cb.State() != Closed {
			t.Errorf("expected Closed, got %v", cb.State())
		}
	})
}
