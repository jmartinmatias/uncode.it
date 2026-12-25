// Package throttle limits execution frequency, guaranteeing fn runs at most
// once per interval no matter how often called.
package throttle

import (
	"math"
	"sync"
	"time"
)

// Options configures throttle behavior.
type Options struct {
	Leading  *bool // default true; set to false to skip the leading edge
	Trailing bool  // default false; set to true to fire at end of interval
}

// Throttled is a throttled function handle with Cancel support.
//
// Rules proved in Lean (throttle section of proofs/lean/Uncode/Level1.lean): two firings are
// never closer than the interval, in any mode; it never fires more often than it was called;
// the trailing firing starts the next interval; Cancel drops the waiting call and does not
// reopen the gate. With Leading and Trailing both off nothing ever fires.
//
// The fn callback is always invoked outside the internal mutex to prevent
// deadlocks if fn calls back into the Throttled instance.
type Throttled struct {
	fn       func(args ...any)
	interval time.Duration
	leading  bool
	trailing bool

	mu         sync.Mutex
	opened     bool // an interval has been opened at least once
	running    bool // the function has not come back yet: its interval has no end so far
	windowEnd  time.Time
	timer      *time.Timer
	gen        uint64 // every new timer and Cancel makes older timers stale
	lastArgs   []any
	hasPending bool
}

// Throttle creates a throttled version of fn that fires at most once per intervalMs.
// Default: leading=true, trailing=false. An interval below zero counts as 0.
func Throttle(fn func(args ...any), intervalMs int, opts ...Options) *Throttled {
	if intervalMs < 0 {
		intervalMs = 0
	}
	t := &Throttled{
		fn:       fn,
		interval: millis(intervalMs),
		leading:  true,
	}
	if len(opts) > 0 {
		if opts[0].Leading != nil {
			t.leading = *opts[0].Leading
		}
		t.trailing = opts[0].Trailing
	}
	return t
}

// Call attempts to invoke fn, subject to throttle rules.
// The arguments are copied now, so changing the caller's slice later changes nothing.
func (t *Throttled) Call(args ...any) {
	cp := copyArgs(args)
	var late []any
	fireLate, fireNow := false, false

	t.mu.Lock()
	now := time.Now()
	switch {
	case t.running || t.opened && now.Before(t.windowEnd):
		t.wait(cp, t.windowEnd.Sub(now))
	case t.hasPending:
		// The interval is over but its timer has not run yet: the waiting call goes first,
		// and this one waits in the interval that firing opens.
		late, fireLate = t.takeWaiting(now)
		t.wait(cp, t.interval)
	default:
		t.open(now)
		if t.leading {
			t.running = t.interval > 0
			fireNow = true
		} else {
			t.wait(cp, t.interval)
		}
	}
	t.mu.Unlock()

	if fireLate {
		t.run(late)
	}
	if fireNow {
		t.run(cp)
	}
}

// wait keeps this call for the end of the interval. The caller holds the lock.
func (t *Throttled) wait(args []any, remaining time.Duration) {
	if !t.trailing {
		return
	}
	t.lastArgs = args
	t.hasPending = true
	t.arm(remaining)
}

// arm starts the timer of the waiting call, unless one is running. While the function runs there is
// nothing to wait for yet: run starts it. The caller holds the lock.
func (t *Throttled) arm(remaining time.Duration) {
	if t.timer == nil && !t.running {
		gen := t.gen
		t.timer = time.AfterFunc(remaining, func() { t.expire(gen) })
	}
}

// open opens an interval at now. The caller holds the lock.
func (t *Throttled) open(now time.Time) {
	t.opened = true
	t.windowEnd = now.Add(t.interval)
}

// run calls the function, then counts the interval from the moment it came back, as Python does
// (24 Nov 2026 there, 25 Dec 2026 here). Deciding to fire and running are not the same instant:
// seen from inside the function, two firings could be a hair closer than the interval (29.998 ms
// on 30, measured on GitHub), and a function slower than the interval ran twice at once. The next
// one cannot start sooner than one interval after this one ended. An interval of 0 holds nothing
// back, not even a call that the function makes.
func (t *Throttled) run(args []any) {
	defer func() {
		t.mu.Lock()
		defer t.mu.Unlock()
		t.running = false
		t.open(time.Now())
		if t.hasPending {
			t.arm(t.interval)
		}
	}()
	t.fn(args...)
}

// takeWaiting hands back the waiting call and opens the next interval for it.
// The caller holds the lock.
func (t *Throttled) takeWaiting(now time.Time) (args []any, ok bool) {
	t.stop()
	args, ok = t.lastArgs, t.hasPending
	t.lastArgs, t.hasPending = nil, false
	if ok {
		t.open(now)
		t.running = t.interval > 0
	}
	return args, ok
}

// stop stops the timer and makes it stale. The caller holds the lock.
func (t *Throttled) stop() {
	t.gen++
	if t.timer != nil {
		t.timer.Stop()
		t.timer = nil
	}
}

// expire is called when the trailing timer runs out.
func (t *Throttled) expire(gen uint64) {
	t.mu.Lock()
	if gen != t.gen {
		t.mu.Unlock()
		return
	}
	now := time.Now()
	if t.hasPending && now.Before(t.windowEnd) {
		// A timer that ran a little early: wait out the rest.
		t.timer = nil
		t.arm(t.windowEnd.Sub(now))
		t.mu.Unlock()
		return
	}
	args, ok := t.takeWaiting(now)
	t.mu.Unlock()
	if ok {
		t.run(args)
	}
}

// Cancel drops the waiting trailing call. The interval itself keeps running.
func (t *Throttled) Cancel() {
	t.mu.Lock()
	defer t.mu.Unlock()
	t.stop()
	t.lastArgs, t.hasPending = nil, false
}

func copyArgs(args []any) []any {
	cp := make([]any, len(args))
	copy(cp, args)
	return cp
}

// millis turns ms into a duration. Above about 292 years the multiplication wraps round to a
// negative one, and every call fired. Such a wait is as long as a duration can be.
func millis(ms int) time.Duration {
	if int64(ms) > int64(math.MaxInt64/time.Millisecond) {
		return time.Duration(math.MaxInt64)
	}
	return time.Duration(ms) * time.Millisecond
}
