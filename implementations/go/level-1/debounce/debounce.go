// Package debounce delays execution until input settles. If called again
// before the delay expires, the timer resets. Only the last call fires.
package debounce

import (
	"sync"
	"time"
)

// Options configures debounce behavior.
type Options struct {
	// Leading fires on the first call of each burst, then waits.
	Leading bool
}

// Debounced is a debounced function handle with Cancel and Flush support.
//
// The fn callback is always invoked outside the internal mutex to prevent
// deadlocks if fn calls back into the Debounced instance.
type Debounced struct {
	fn      func(args ...any)
	delay   time.Duration
	leading bool

	mu      sync.Mutex
	timer   *time.Timer
	pending bool
	fired   bool
	args    []any
}

// Debounce creates a debounced version of fn with the given delay in milliseconds.
// Default is trailing mode (fires after quiet period).
func Debounce(fn func(args ...any), delayMs int, opts ...Options) *Debounced {
	d := &Debounced{
		fn:    fn,
		delay: time.Duration(delayMs) * time.Millisecond,
	}
	if len(opts) > 0 {
		d.leading = opts[0].Leading
	}
	return d
}

// Call schedules fn to run after the debounce delay.
// If called again before the delay expires, the timer resets.
func (d *Debounced) Call(args ...any) {
	d.mu.Lock()
	d.args = args

	if d.leading && !d.fired {
		d.fired = true
		fn := d.fn
		callArgs := copyArgs(args)
		d.timer = time.AfterFunc(d.delay, d.trailingFire)
		d.mu.Unlock()
		fn(callArgs...)
		return
	}

	d.pending = true
	if d.timer != nil {
		d.timer.Stop()
	}
	d.timer = time.AfterFunc(d.delay, d.trailingFire)
	d.mu.Unlock()
}

// trailingFire is called when the timer expires.
func (d *Debounced) trailingFire() {
	d.mu.Lock()
	var fn func(args ...any)
	var callArgs []any
	if d.pending {
		fn = d.fn
		callArgs = copyArgs(d.args)
		d.pending = false
	}
	d.fired = false
	d.mu.Unlock()
	if fn != nil {
		fn(callArgs...)
	}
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
func (d *Debounced) Flush() {
	d.mu.Lock()
	var fn func(args ...any)
	var callArgs []any
	if d.pending {
		if d.timer != nil {
			d.timer.Stop()
			d.timer = nil
		}
		fn = d.fn
		callArgs = copyArgs(d.args)
		d.pending = false
	}
	d.mu.Unlock()
	if fn != nil {
		fn(callArgs...)
	}
}

func copyArgs(args []any) []any {
	cp := make([]any, len(args))
	copy(cp, args)
	return cp
}
