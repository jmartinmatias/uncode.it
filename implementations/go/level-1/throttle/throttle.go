// Package throttle limits execution frequency, guaranteeing fn runs at most
// once per interval no matter how often called.
package throttle

import (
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
// The fn callback is always invoked outside the internal mutex to prevent
// deadlocks if fn calls back into the Throttled instance.
type Throttled struct {
	fn       func(args ...any)
	interval time.Duration
	leading  bool
	trailing bool

	mu         sync.Mutex
	lastRun    time.Time
	timer      *time.Timer
	lastArgs   []any
	hasPending bool
}

// Throttle creates a throttled version of fn that fires at most once per intervalMs.
// Default: leading=true, trailing=false.
func Throttle(fn func(args ...any), intervalMs int, opts ...Options) *Throttled {
	t := &Throttled{
		fn:       fn,
		interval: time.Duration(intervalMs) * time.Millisecond,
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
func (t *Throttled) Call(args ...any) {
	t.mu.Lock()

	now := time.Now()
	elapsed := now.Sub(t.lastRun)
	expired := t.interval == 0 || elapsed >= t.interval

	if expired && t.leading {
		t.lastRun = now
		t.hasPending = false
		if t.timer != nil {
			t.timer.Stop()
			t.timer = nil
		}
		fn := t.fn
		cp := copyArgs(args)
		t.mu.Unlock()
		fn(cp...)
		return
	}

	if t.trailing {
		t.lastArgs = args
		t.hasPending = true
		if t.timer == nil {
			remaining := t.interval - elapsed
			if remaining <= 0 {
				remaining = t.interval
			}
			t.timer = time.AfterFunc(remaining, t.trailingFire)
		}
	}
	t.mu.Unlock()
}

func (t *Throttled) trailingFire() {
	t.mu.Lock()
	var fn func(args ...any)
	var cp []any
	if t.hasPending {
		t.lastRun = time.Now()
		t.hasPending = false
		t.timer = nil
		fn = t.fn
		cp = copyArgs(t.lastArgs)
	}
	t.mu.Unlock()
	if fn != nil {
		fn(cp...)
	}
}

// Cancel cancels any pending trailing execution.
func (t *Throttled) Cancel() {
	t.mu.Lock()
	defer t.mu.Unlock()
	if t.timer != nil {
		t.timer.Stop()
		t.timer = nil
	}
	t.hasPending = false
}

func copyArgs(args []any) []any {
	cp := make([]any, len(args))
	copy(cp, args)
	return cp
}
