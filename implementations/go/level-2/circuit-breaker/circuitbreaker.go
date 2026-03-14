// Package circuitbreaker implements the Circuit Breaker fault-tolerance pattern.
//
// States:
//
//	Closed   — normal operation; failures increment a counter.
//	Open     — fast-fail; calls return ErrOpenCircuit without invoking fn.
//	HalfOpen — trial mode (entered after timeout); one call is let through.
//	           Success → Closed; Failure → Open (timeout reset).
//
// The wrapped function fn is always called outside the mutex to prevent
// deadlocks if fn itself interacts with the CircuitBreaker or other shared
// locks. The OnStateChange callback is also invoked outside the mutex.
//
// Limitations:
//   - OnStateChange callbacks are delivered outside the lock and may observe
//     a state that has already changed again by the time they run.
//   - The wrapped fn is called with the mutex released; concurrent Call
//     invocations during HalfOpen may both execute fn.
package circuitbreaker

import (
	"errors"
	"sync"
	"time"
)

// State represents the circuit breaker state.
type State int

const (
	Closed   State = iota // requests pass through normally
	Open                  // requests fail immediately
	HalfOpen              // one test request allowed
)

// ErrOpenCircuit is returned when a call is rejected because the circuit is Open.
var ErrOpenCircuit = errors.New("circuit breaker is open")

// Options configures a CircuitBreaker.
type Options struct {
	// FailureThreshold is the number of consecutive failures that open the circuit.
	// Default: 5.
	FailureThreshold int
	// SuccessThreshold is the number of consecutive successes in HalfOpen needed
	// to close the circuit.  Default: 1.
	SuccessThreshold int
	// TimeoutMs is how long (in ms) to wait in Open before transitioning to
	// HalfOpen.  Default: 60 000 ms.
	TimeoutMs int
	// OnStateChange is an optional callback invoked when the state changes.
	// It is called outside the mutex; do not assume the state is still the
	// reported "to" value when the callback runs.
	OnStateChange func(from, to State)
}

func (o *Options) applyDefaults() {
	if o.FailureThreshold <= 0 {
		o.FailureThreshold = 5
	}
	if o.SuccessThreshold <= 0 {
		o.SuccessThreshold = 1
	}
	if o.TimeoutMs <= 0 {
		o.TimeoutMs = 60_000
	}
}

// CircuitBreaker wraps a function and applies the circuit-breaker pattern.
type CircuitBreaker struct {
	fn               func(any) (any, error)
	state            State
	failures         int
	successes        int
	failureThreshold int
	successThreshold int
	timeout          time.Duration
	lastFailTime     time.Time
	onStateChange    func(from, to State)
	mu               sync.Mutex
}

// New creates a CircuitBreaker wrapping fn with the given options.
func New(fn func(any) (any, error), opts Options) *CircuitBreaker {
	opts.applyDefaults()
	return &CircuitBreaker{
		fn:               fn,
		state:            Closed,
		failureThreshold: opts.FailureThreshold,
		successThreshold: opts.SuccessThreshold,
		timeout:          time.Duration(opts.TimeoutMs) * time.Millisecond,
		onStateChange:    opts.OnStateChange,
	}
}

// Call invokes the wrapped function if the circuit is not Open.
// Returns ErrOpenCircuit immediately when the circuit is Open and the timeout
// has not elapsed. The wrapped function is called outside the mutex to prevent
// deadlocks.
func (cb *CircuitBreaker) Call(input any) (any, error) {
	// Phase 1: check state and decide whether to call fn.
	cb.mu.Lock()
	var preCallTransitions []transition

	switch cb.state {
	case Open:
		if time.Since(cb.lastFailTime) >= cb.timeout {
			preCallTransitions = cb.transitionTo(HalfOpen)
		} else {
			cb.mu.Unlock()
			return nil, ErrOpenCircuit
		}
	}
	cb.mu.Unlock()

	// Fire any pre-call transitions outside the lock.
	fireCallbacks(cb.onStateChange, preCallTransitions)

	// Phase 2: call fn outside the lock.
	result, err := cb.fn(input)

	// Phase 3: record outcome under lock.
	cb.mu.Lock()
	var postCallTransitions []transition
	if err != nil {
		postCallTransitions = cb.recordFailure()
	} else {
		postCallTransitions = cb.recordSuccess()
	}
	cb.mu.Unlock()

	// Fire post-call transitions outside the lock.
	fireCallbacks(cb.onStateChange, postCallTransitions)

	if err != nil {
		return nil, err
	}
	return result, nil
}

// transition records a state change to be fired outside the lock.
type transition struct {
	from, to State
}

func (cb *CircuitBreaker) recordFailure() []transition {
	cb.successes = 0
	cb.failures++
	cb.lastFailTime = time.Now()
	if cb.state == HalfOpen || cb.failures >= cb.failureThreshold {
		return cb.transitionTo(Open)
	}
	return nil
}

func (cb *CircuitBreaker) recordSuccess() []transition {
	cb.failures = 0
	if cb.state == HalfOpen {
		cb.successes++
		if cb.successes >= cb.successThreshold {
			return cb.transitionTo(Closed)
		}
	}
	return nil
}

// transitionTo changes state and returns a transition record for the callback.
// Must be called with cb.mu held.
func (cb *CircuitBreaker) transitionTo(next State) []transition {
	if cb.state == next {
		return nil
	}
	prev := cb.state
	cb.state = next
	if cb.state == Closed {
		cb.failures = 0
		cb.successes = 0
	}
	if cb.state == HalfOpen {
		cb.successes = 0
	}
	if cb.onStateChange != nil {
		return []transition{{prev, next}}
	}
	return nil
}

// State returns the current circuit state.
func (cb *CircuitBreaker) State() State {
	cb.mu.Lock()
	ts := cb.lazyHalfOpen()
	s := cb.state
	cb.mu.Unlock()

	fireCallbacks(cb.onStateChange, ts)
	return s
}

func (cb *CircuitBreaker) lazyHalfOpen() []transition {
	if cb.state == Open && time.Since(cb.lastFailTime) >= cb.timeout {
		return cb.transitionTo(HalfOpen)
	}
	return nil
}

// Reset manually returns the circuit to Closed, clearing all counters.
func (cb *CircuitBreaker) Reset() {
	cb.mu.Lock()
	ts := cb.transitionTo(Closed)
	cb.mu.Unlock()

	fireCallbacks(cb.onStateChange, ts)
}

// fireCallbacks invokes the onStateChange callback for each recorded transition.
func fireCallbacks(fn func(from, to State), ts []transition) {
	if fn == nil {
		return
	}
	for _, t := range ts {
		fn(t.from, t.to)
	}
}
