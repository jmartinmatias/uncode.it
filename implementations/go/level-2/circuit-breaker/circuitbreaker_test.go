package circuitbreaker

import (
	"errors"
	"runtime"
	"sync"
	"sync/atomic"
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

// Rules proved in Lean (breaker section of proofs/lean/Uncode/Level2.lean), about a model.
// These tests hold this code to them.
func TestProvedRules(t *testing.T) {
	clock := func(cb *CircuitBreaker) *time.Time {
		now := time.Unix(1000, 0)
		cb.now = func() time.Time { return now }
		return &now
	}

	t.Run("enough failures in a row open it, fewer do not, whenever they happen", func(t *testing.T) {
		for _, limit := range []int{1, 2, 5} {
			cb := New(alwaysFail, Options{FailureThreshold: limit})
			now := clock(cb)
			for i := 0; i < limit-1; i++ {
				*now = now.Add(time.Hour)
				cb.Call(1)
			}
			if cb.State() != Closed {
				t.Fatalf("limit %d: %v after %d failures", limit, cb.State(), limit-1)
			}
			cb.Call(1)
			if cb.State() != Open {
				t.Fatalf("limit %d: %v after %d failures", limit, cb.State(), limit)
			}
		}
	})

	t.Run("a success wipes the count", func(t *testing.T) {
		fail := true
		cb := New(func(any) (any, error) {
			if fail {
				return nil, errFail
			}
			return 1, nil
		}, Options{FailureThreshold: 2})
		cb.Call(1)
		fail = false
		cb.Call(1)
		fail = true
		cb.Call(1)
		if cb.State() != Closed {
			t.Errorf("got %v", cb.State())
		}
	})

	t.Run("an open breaker refuses without calling; after the wait a failed trial reopens it", func(t *testing.T) {
		calls := 0
		cb := New(func(any) (any, error) { calls++; return nil, errFail }, Options{FailureThreshold: 1, TimeoutMs: 100})
		now := clock(cb)
		cb.Call(1)
		*now = now.Add(99 * time.Millisecond)
		if _, err := cb.Call(1); !errors.Is(err, ErrOpenCircuit) || calls != 1 {
			t.Fatalf("err=%v calls=%d", err, calls)
		}
		*now = now.Add(1 * time.Millisecond)
		cb.Call(1)
		if calls != 2 || cb.State() != Open {
			t.Fatalf("after the trial: calls=%d state=%v", calls, cb.State())
		}
		*now = now.Add(99 * time.Millisecond)
		if _, err := cb.Call(1); !errors.Is(err, ErrOpenCircuit) || calls != 2 {
			t.Errorf("the wait did not start again: err=%v calls=%d", err, calls)
		}
	})

	t.Run("enough good trials close it; too few leave it half-open", func(t *testing.T) {
		fail := true
		cb := New(func(any) (any, error) {
			if fail {
				return nil, errFail
			}
			return 1, nil
		}, Options{FailureThreshold: 1, SuccessThreshold: 3, TimeoutMs: 100})
		now := clock(cb)
		cb.Call(1)
		*now = now.Add(time.Second)
		fail = false
		cb.Call(1)
		cb.Call(1)
		if cb.State() != HalfOpen {
			t.Fatalf("after two good trials: %v", cb.State())
		}
		cb.Call(1)
		if cb.State() != Closed {
			t.Errorf("after three good trials: %v", cb.State())
		}
	})

	t.Run("reset wipes the count also when the breaker is closed", func(t *testing.T) {
		// Until 24 Nov 2026: fail, fail, Reset, fail opened a breaker whose limit was three.
		cb := New(alwaysFail, Options{FailureThreshold: 3})
		cb.Call(1)
		cb.Call(1)
		cb.Reset()
		cb.Call(1)
		if cb.State() != Closed {
			t.Errorf("got %v", cb.State())
		}
	})

	t.Run("outside the model: in half-open only one trial runs at a time", func(t *testing.T) {
		var inFlight, most, ran int32
		release := make(chan struct{})
		cb := New(func(any) (any, error) {
			n := atomic.AddInt32(&inFlight, 1)
			for {
				m := atomic.LoadInt32(&most)
				if n <= m || atomic.CompareAndSwapInt32(&most, m, n) {
					break
				}
			}
			atomic.AddInt32(&ran, 1)
			<-release
			atomic.AddInt32(&inFlight, -1)
			return 1, nil
		}, Options{FailureThreshold: 1, TimeoutMs: 10})
		now := clock(cb)
		cb.mu.Lock()
		cb.transitionTo(Open)
		cb.lastFail = *now
		cb.mu.Unlock()
		*now = now.Add(time.Second)
		var wg sync.WaitGroup
		var refused int32
		for i := 0; i < 3; i++ {
			wg.Add(1)
			go func() {
				defer wg.Done()
				if _, err := cb.Call(1); errors.Is(err, ErrOpenCircuit) {
					atomic.AddInt32(&refused, 1)
				}
			}()
		}
		for atomic.LoadInt32(&refused) < 2 {
			time.Sleep(time.Millisecond)
		}
		close(release)
		wg.Wait()
		if most != 1 || ran != 1 || refused != 2 || cb.State() != Closed {
			t.Errorf("most=%d ran=%d refused=%d state=%v", most, ran, refused, cb.State())
		}
	})

	t.Run("outside the model: a trial that ends its goroutine counts as a failure and does not block later trials", func(t *testing.T) {
		leaving := true
		cb := New(func(any) (any, error) {
			if leaving {
				runtime.Goexit()
			}
			return 1, nil
		}, Options{FailureThreshold: 5, TimeoutMs: 10})
		now := clock(cb)
		cb.mu.Lock()
		cb.transitionTo(Open)
		cb.lastFail = *now
		cb.mu.Unlock()
		*now = now.Add(time.Second)
		over := make(chan struct{})
		go func() {
			defer close(over)
			cb.Call(1)
		}()
		<-over
		if cb.State() != Open {
			t.Fatalf("after a trial that left: %v", cb.State())
		}
		*now = now.Add(time.Second)
		leaving = false
		if v, err := cb.Call(1); err != nil || v != 1 || cb.State() != Closed {
			t.Errorf("v=%v err=%v state=%v", v, err, cb.State())
		}
	})

	t.Run("outside the model: a panicking trial counts as a failure and does not block later trials", func(t *testing.T) {
		panicking := true
		cb := New(func(any) (any, error) {
			if panicking {
				panic("boom")
			}
			return 1, nil
		}, Options{FailureThreshold: 5, TimeoutMs: 10})
		now := clock(cb)
		cb.mu.Lock()
		cb.transitionTo(Open)
		cb.lastFail = *now
		cb.mu.Unlock()
		*now = now.Add(time.Second)
		func() {
			defer func() { recover() }()
			cb.Call(1)
		}()
		if cb.State() != Open {
			t.Fatalf("after a panicking trial: %v", cb.State())
		}
		*now = now.Add(time.Second)
		panicking = false
		if v, err := cb.Call(1); err != nil || v != 1 || cb.State() != Closed {
			t.Errorf("v=%v err=%v state=%v", v, err, cb.State())
		}
	})
}
