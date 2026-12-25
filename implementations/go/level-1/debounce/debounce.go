// Package debounce delays execution until input settles. If called again
// before the delay expires, the timer resets. Only the last call fires.
package debounce

import (
	"math"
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
// Rules proved in Lean (debounce section of proofs/lean/Uncode/Level1.lean): a burst fires
// once, with the last call's arguments, after the quiet period; it never fires more often
// than it was called; Cancel fires nothing; Flush fires the waiting call once. With Leading,
// the first call of a burst fires at once and the last later call fires when the burst ends.
//
// The fn callback is always invoked outside the internal mutex to prevent
// deadlocks if fn calls back into the Debounced instance.
type Debounced struct {
	fn      func(args ...any)
	delay   time.Duration
	leading bool

	mu      sync.Mutex
	timer   *time.Timer
	gen     uint64 // every new timer, Cancel and Flush makes older timers stale
	waiting bool   // a burst is going on
	pending bool
	args    []any
}

// Debounce creates a debounced version of fn with the given delay in milliseconds.
// Default is trailing mode (fires after quiet period). A delay below zero counts as 0.
func Debounce(fn func(args ...any), delayMs int, opts ...Options) *Debounced {
	if delayMs < 0 {
		delayMs = 0
	}
	d := &Debounced{
		fn:    fn,
		delay: millis(delayMs),
	}
	if len(opts) > 0 {
		d.leading = opts[0].Leading
	}
	return d
}

// Call schedules fn to run after the debounce delay.
// If called again before the delay expires, the timer resets.
// The arguments are copied now, so changing the caller's slice later changes nothing.
func (d *Debounced) Call(args ...any) {
	callArgs := copyArgs(args)
	d.mu.Lock()
	fireNow := d.leading && !d.waiting
	d.waiting = true
	d.pending = !fireNow
	if fireNow {
		d.args = nil
	} else {
		d.args = callArgs
	}
	d.arm()
	d.mu.Unlock()
	if fireNow {
		d.fn(callArgs...)
	}
}

// arm stops the running timer and starts a new one. The caller holds the lock.
func (d *Debounced) arm() {
	d.stop()
	gen := d.gen
	d.timer = time.AfterFunc(d.delay, func() { d.expire(gen) })
}

// stop stops the timer and makes it stale: a timer that had already started to fire
// must not fire a newer call early. The caller holds the lock.
func (d *Debounced) stop() {
	d.gen++
	if d.timer != nil {
		d.timer.Stop()
		d.timer = nil
	}
}

// endBurst stops the timer, forgets the burst and hands back the waiting call, if any.
// The caller holds the lock.
func (d *Debounced) endBurst() (args []any, ok bool) {
	d.stop()
	args, ok = d.args, d.pending
	d.args, d.pending, d.waiting = nil, false, false
	return args, ok
}

// expire is called when a timer runs out.
func (d *Debounced) expire(gen uint64) {
	d.mu.Lock()
	if gen != d.gen {
		d.mu.Unlock()
		return
	}
	args, ok := d.endBurst()
	d.mu.Unlock()
	if ok {
		d.fn(args...)
	}
}

// Cancel cancels any pending (not yet fired) debounced execution.
func (d *Debounced) Cancel() {
	d.mu.Lock()
	d.endBurst()
	d.mu.Unlock()
}

// Flush immediately executes fn if there is a pending call, then cancels the timer.
func (d *Debounced) Flush() {
	d.mu.Lock()
	args, ok := d.endBurst()
	d.mu.Unlock()
	if ok {
		d.fn(args...)
	}
}

func copyArgs(args []any) []any {
	cp := make([]any, len(args))
	copy(cp, args)
	return cp
}

// millis turns ms into a duration. Above about 292 years the multiplication wraps round to a
// negative one, and the call fired at once. Such a wait is as long as a duration can be.
func millis(ms int) time.Duration {
	if int64(ms) > int64(math.MaxInt64/time.Millisecond) {
		return time.Duration(math.MaxInt64)
	}
	return time.Duration(ms) * time.Millisecond
}
