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
	defer d.mu.Unlock()

	d.args = args

	if d.leading && !d.fired {
		// Leading edge: fire immediately on first call
		d.fired = true
		d.fn(args...)
		// Start a cooldown timer; subsequent calls are blocked
		d.timer = time.AfterFunc(d.delay, func() {
			d.mu.Lock()
			defer d.mu.Unlock()
			if d.pending {
				d.fn(d.args...)
				d.pending = false
			}
			d.fired = false
		})
		return
	}

	d.pending = true
	if d.timer != nil {
		d.timer.Stop()
	}
	d.timer = time.AfterFunc(d.delay, func() {
		d.mu.Lock()
		defer d.mu.Unlock()
		if d.pending {
			d.fn(d.args...)
			d.pending = false
		}
		d.fired = false
	})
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
	defer d.mu.Unlock()
	if d.pending {
		if d.timer != nil {
			d.timer.Stop()
			d.timer = nil
		}
		d.fn(d.args...)
		d.pending = false
	}
}
