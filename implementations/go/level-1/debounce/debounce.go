package debounce

import (
	"sync"
	"time"
)

// Options configures debounce behavior.
type Options struct {
	Leading bool // fire on the leading edge (first call), then wait
}

// Debounced is a debounced function handle.
//
// The fn callback is always invoked outside the internal mutex to prevent
// deadlocks if fn itself calls back into the Debounced instance.
//
// The function signature uses func(...any) rather than generics because Go does
// not support generic methods on generic types with variadic type parameters.
// For type-safe usage, wrap the debounced call in a typed closure.
type Debounced struct {
	fn      func(args ...any)
	delay   time.Duration
	timer   *time.Timer
	mu      sync.Mutex
	pending bool
	args    []any
	leading bool
	fired   bool // whether leading edge already fired
}

// Debounce creates a debounced version of fn with the given delay in milliseconds.
func Debounce(fn func(args ...any), delayMs int, opts ...Options) *Debounced {
	leading := false
	if len(opts) > 0 {
		leading = opts[0].Leading
	}
	return &Debounced{
		fn:      fn,
		delay:   time.Duration(delayMs) * time.Millisecond,
		leading: leading,
	}
}

// Call schedules fn to run after the debounce delay.
// If called again before the delay expires, the timer resets.
func (d *Debounced) Call(args ...any) {
	d.mu.Lock()

	d.args = args

	if d.leading && !d.fired {
		// Leading edge: fire immediately on first call
		d.fired = true
		fn := d.fn
		callArgs := make([]any, len(args))
		copy(callArgs, args)
		// Start a cooldown timer; subsequent calls are blocked
		d.timer = time.AfterFunc(d.delay, func() {
			d.mu.Lock()
			var toCall func(args ...any)
			var trailingArgs []any
			if d.pending {
				toCall = d.fn
				trailingArgs = make([]any, len(d.args))
				copy(trailingArgs, d.args)
				d.pending = false
			}
			d.fired = false
			d.mu.Unlock()
			if toCall != nil {
				toCall(trailingArgs...)
			}
		})
		d.mu.Unlock()
		// Call fn outside the lock to avoid deadlock
		fn(callArgs...)
		return
	}

	d.pending = true
	if d.timer != nil {
		d.timer.Stop()
	}
	d.timer = time.AfterFunc(d.delay, func() {
		d.mu.Lock()
		var toCall func(args ...any)
		var callArgs []any
		if d.pending {
			toCall = d.fn
			callArgs = make([]any, len(d.args))
			copy(callArgs, d.args)
			d.pending = false
		}
		d.fired = false
		d.mu.Unlock()
		if toCall != nil {
			toCall(callArgs...)
		}
	})
	d.mu.Unlock()
}

// Cancel cancels any pending (not yet fired) debounced execution.
func (d *Debounced) Cancel() {
	d.mu.Lock()
	defer d.mu.Unlock()
	if d.timer != nil {
		d.timer.Stop()
		d.timer = nil
	}
	d.pending = false
	d.fired = false
}

// Flush immediately executes fn if there is a pending call, then cancels the timer.
// The fn is called outside the mutex to avoid deadlocks.
func (d *Debounced) Flush() {
	d.mu.Lock()
	var toCall func(args ...any)
	var callArgs []any
	if d.pending {
		if d.timer != nil {
			d.timer.Stop()
			d.timer = nil
		}
		toCall = d.fn
		callArgs = make([]any, len(d.args))
		copy(callArgs, d.args)
		d.pending = false
	}
	d.mu.Unlock()
	if toCall != nil {
		toCall(callArgs...)
	}
}
