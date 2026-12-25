// Package circuitbreaker implements the Circuit Breaker fault-tolerance pattern.
//
// States:
//
//	Closed   -- normal operation; failures increment a counter.
//	Open     -- fast-fail; calls return ErrOpenCircuit without invoking fn.
//	HalfOpen -- trial mode (entered after timeout); limited calls are let through.
//	           Success streak >= successThreshold -> Closed.
//	           Any failure -> Open (timeout reset).
//
// The wrapped function fn is called outside the mutex to prevent deadlocks.
// The OnStateChange callback is also invoked outside the mutex; a panic in it is dropped.
package circuitbreaker

import (
	"errors"
	"fmt"
	"math"
	"sync"
	"time"
)

// State represents the circuit breaker state.
type State int

const (
	// Closed means requests pass through normally.
	Closed State = iota
	// Open means requests fail immediately with ErrOpenCircuit.
	Open
	// HalfOpen means a limited number of test requests are allowed.
	HalfOpen
)

// String returns the state name.
func (s State) String() string {
	switch s {
	case Closed:
		return "closed"
	case Open:
		return "open"
	case HalfOpen:
		return "half-open"
	default:
		return fmt.Sprintf("State(%d)", int(s))
	}
}

// ErrOpenCircuit is returned when a call is rejected because the circuit is open.
var ErrOpenCircuit = errors.New("circuit breaker is open")

// Option configures a CircuitBreaker.
type Option func(*CircuitBreaker)

// WithFailureThreshold sets the consecutive failure count that opens the circuit.
// Default: 5.
func WithFailureThreshold(n int) Option {
	return func(cb *CircuitBreaker) {
		if n > 0 {
			cb.failThresh = n
		}
	}
}

// WithSuccessThreshold sets the consecutive success count in HalfOpen needed to
// close the circuit. Default: 1.
func WithSuccessThreshold(n int) Option {
	return func(cb *CircuitBreaker) {
		if n > 0 {
			cb.succThresh = n
		}
	}
}

// WithTimeout sets how long to wait in Open before transitioning to HalfOpen.
// Default: 60 s.
func WithTimeout(d time.Duration) Option {
	return func(cb *CircuitBreaker) {
		if d > 0 {
			cb.timeout = d
		}
	}
}

// WithOnStateChange registers a callback invoked outside the lock on state changes.
func WithOnStateChange(fn func(from, to State)) Option {
	return func(cb *CircuitBreaker) { cb.onChange = fn }
}

// Options configures a CircuitBreaker (struct-based alternative to functional options).
type Options struct {
	FailureThreshold int
	SuccessThreshold int
	TimeoutMs        int
	OnStateChange    func(from, to State)
}

// CircuitBreaker wraps a function with the circuit-breaker pattern.
type CircuitBreaker struct {
	fn         func(any) (any, error)
	state      State
	failures   int
	successes  int
	failThresh int
	succThresh int
	timeout    time.Duration
	lastFail   time.Time
	onChange   func(from, to State)
	now        func() time.Time // injectable clock for testing
	mu         sync.Mutex
	// Every change of state starts a new epoch. A call that started in an older epoch has
	// nothing to say about the present one: its result is passed on but not counted.
	epoch uint64
	// In half-open, one trial at a time. Others are refused as if the breaker were open.
	trial bool
}

// New creates a CircuitBreaker wrapping fn with the given options.
func New(fn func(any) (any, error), opts Options) *CircuitBreaker {
	cb := &CircuitBreaker{
		fn:         fn,
		failThresh: 5,
		succThresh: 1,
		timeout:    60 * time.Second,
		now:        time.Now,
	}
	if opts.FailureThreshold > 0 {
		cb.failThresh = opts.FailureThreshold
	}
	if opts.SuccessThreshold > 0 {
		cb.succThresh = opts.SuccessThreshold
	}
	if opts.TimeoutMs > 0 {
		cb.timeout = millis(opts.TimeoutMs)
	}
	if opts.OnStateChange != nil {
		cb.onChange = opts.OnStateChange
	}
	return cb
}

// NewWithOptions creates a CircuitBreaker using functional options.
func NewWithOptions(fn func(any) (any, error), opts ...Option) *CircuitBreaker {
	cb := &CircuitBreaker{
		fn:         fn,
		failThresh: 5,
		succThresh: 1,
		timeout:    60 * time.Second,
		now:        time.Now,
	}
	for _, o := range opts {
		o(cb)
	}
	return cb
}

// transition records a state change to fire outside the lock.
type transition struct{ from, to State }

// Call invokes the wrapped function if the circuit allows it.
// Returns ErrOpenCircuit when the circuit is Open and the timeout has not elapsed.
func (cb *CircuitBreaker) Call(input any) (result any, err error) {
	cb.mu.Lock()
	var pre []transition
	if cb.state == Open {
		if cb.now().Sub(cb.lastFail) >= cb.timeout {
			pre = cb.transitionTo(HalfOpen)
		} else {
			cb.mu.Unlock()
			return nil, ErrOpenCircuit
		}
	}
	isTrial := cb.state == HalfOpen
	if isTrial {
		if cb.trial {
			cb.mu.Unlock()
			fireCBs(cb.onChange, pre)
			return nil, ErrOpenCircuit
		}
		cb.trial = true
	}
	started := cb.epoch
	cb.mu.Unlock()
	fireCBs(cb.onChange, pre)

	settle := func(failed bool) {
		cb.mu.Lock()
		var post []transition
		if started == cb.epoch {
			if isTrial {
				cb.trial = false
			}
			if failed {
				post = cb.recordFailure()
			} else {
				post = cb.recordSuccess()
			}
		}
		cb.mu.Unlock()
		fireCBs(cb.onChange, post)
	}
	// A panic in fn is a failure too, and so is runtime.Goexit, which ends the goroutine without
	// one. Without this such a trial would leave the breaker waiting for a trial that never ends.
	came := false
	defer func() {
		if came {
			return
		}
		p := recover()
		settle(true)
		if p != nil {
			panic(p)
		}
	}()
	result, err = cb.fn(input)
	came = true
	settle(err != nil)
	return result, err
}

func (cb *CircuitBreaker) recordFailure() []transition {
	cb.successes = 0
	cb.failures++
	cb.lastFail = cb.now()
	if cb.state == HalfOpen || cb.failures >= cb.failThresh {
		return cb.transitionTo(Open)
	}
	return nil
}

func (cb *CircuitBreaker) recordSuccess() []transition {
	cb.failures = 0
	if cb.state == HalfOpen {
		cb.successes++
		if cb.successes >= cb.succThresh {
			return cb.transitionTo(Closed)
		}
	}
	return nil
}

// transitionTo changes state and returns a transition record. Must hold cb.mu.
func (cb *CircuitBreaker) transitionTo(next State) []transition {
	if cb.state == next {
		return nil
	}
	prev := cb.state
	cb.state = next
	cb.epoch++
	cb.trial = false
	switch next {
	case Closed:
		cb.failures = 0
		cb.successes = 0
	case HalfOpen:
		cb.successes = 0
	}
	if cb.onChange != nil {
		return []transition{{prev, next}}
	}
	return nil
}

// State returns the current circuit state. If the circuit is Open and the
// timeout has elapsed, it transitions to HalfOpen before returning.
func (cb *CircuitBreaker) State() State {
	cb.mu.Lock()
	ts := cb.lazyHalfOpen()
	s := cb.state
	cb.mu.Unlock()
	fireCBs(cb.onChange, ts)
	return s
}

func (cb *CircuitBreaker) lazyHalfOpen() []transition {
	if cb.state == Open && cb.now().Sub(cb.lastFail) >= cb.timeout {
		return cb.transitionTo(HalfOpen)
	}
	return nil
}

// Reset manually returns the circuit to Closed, clearing all counters.
func (cb *CircuitBreaker) Reset() {
	cb.mu.Lock()
	ts := cb.transitionTo(Closed)
	// Also when it was closed already: until 24 Nov 2026 a reset of a closed breaker kept
	// the failures counted so far. Calls still in flight belong to before the reset.
	cb.failures = 0
	cb.successes = 0
	cb.epoch++
	cb.trial = false
	cb.mu.Unlock()
	fireCBs(cb.onChange, ts)
}

// fireCBs invokes the state-change callback for each recorded transition. One that panics
// changes nothing: neither the breaker nor the answer of the call. The panic is dropped. It used
// to go up through Call, and at the start of a trial it left the trial open for ever: the breaker
// then refused every call.
func fireCBs(fn func(from, to State), ts []transition) {
	if fn == nil {
		return
	}
	for _, t := range ts {
		func() {
			defer func() { _ = recover() }()
			fn(t.from, t.to)
		}()
	}
}

// millis turns ms into a duration. Above about 292 years the multiplication wraps round to a
// negative one, and the breaker never stayed open. Such a wait is as long as a duration can be.
func millis(ms int) time.Duration {
	if int64(ms) > int64(math.MaxInt64/time.Millisecond) {
		return time.Duration(math.MaxInt64)
	}
	return time.Duration(ms) * time.Millisecond
}
