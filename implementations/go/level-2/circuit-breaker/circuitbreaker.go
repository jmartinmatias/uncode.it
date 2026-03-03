// Package circuitbreaker implements the Circuit Breaker fault-tolerance pattern.
//
// States:
//
//	Closed   — normal operation; failures increment a counter.
//	Open     — fast-fail; calls return ErrOpenCircuit without invoking fn.
//	HalfOpen — trial mode (entered after timeout); one call is let through.
//	           Success → Closed; Failure → Open (timeout reset).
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
// has not elapsed.
func (cb *CircuitBreaker) Call(input any) (any, error) {
	cb.mu.Lock()
	defer cb.mu.Unlock()

	switch cb.state {
	case Open:
		if time.Since(cb.lastFailTime) >= cb.timeout {
			cb.transitionTo(HalfOpen)
		} else {
			return nil, ErrOpenCircuit
		}
	}

	result, err := cb.fn(input)

	if err != nil {
		cb.recordFailure()
		return nil, err
	}
	cb.recordSuccess()
	return result, nil
}

func (cb *CircuitBreaker) recordFailure() {
	cb.successes = 0
	cb.failures++
	cb.lastFailTime = time.Now()
	if cb.state == HalfOpen || cb.failures >= cb.failureThreshold {
		cb.transitionTo(Open)
	}
}

func (cb *CircuitBreaker) recordSuccess() {
	cb.failures = 0
	if cb.state == HalfOpen {
		cb.successes++
		if cb.successes >= cb.successThreshold {
			cb.transitionTo(Closed)
		}
	}
}

func (cb *CircuitBreaker) transitionTo(next State) {
	if cb.state == next {
		return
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
		cb.onStateChange(prev, next)
	}
}

// State returns the current circuit state.
func (cb *CircuitBreaker) State() State {
	cb.mu.Lock()
	defer cb.mu.Unlock()

	// Lazy HalfOpen transition on State() query (mirrors behaviour of Call).
	if cb.state == Open && time.Since(cb.lastFailTime) >= cb.timeout {
		cb.transitionTo(HalfOpen)
	}
	return cb.state
}

// Reset manually returns the circuit to Closed, clearing all counters.
func (cb *CircuitBreaker) Reset() {
	cb.mu.Lock()
	defer cb.mu.Unlock()
	cb.transitionTo(Closed)
}
