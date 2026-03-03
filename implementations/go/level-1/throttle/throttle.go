package throttle

import (
	"sync"
	"time"
)

// Options configures throttle behavior.
type Options struct {
	Leading  *bool // default true
	Trailing bool  // default false
}

// Throttled is a throttled function handle.
type Throttled struct {
	fn       func(args ...any)
	interval time.Duration
	lastRun  time.Time
	mu       sync.Mutex
	leading  bool
	trailing bool
	timer    *time.Timer
	lastArgs []any
	hasPending bool
}

// Throttle creates a throttled version of fn that fires at most once per intervalMs.
// Default: leading=true, trailing=false.
func Throttle(fn func(args ...any), intervalMs int, opts ...Options) *Throttled {
	leading := true
	trailing := false
	if len(opts) > 0 {
		if opts[0].Leading != nil {
			leading = *opts[0].Leading
		}
		trailing = opts[0].Trailing
	}
	return &Throttled{
		fn:       fn,
		interval: time.Duration(intervalMs) * time.Millisecond,
		leading:  leading,
		trailing: trailing,
	}
}

// Call attempts to invoke fn, subject to throttle rules.
func (t *Throttled) Call(args ...any) {
	t.mu.Lock()
	defer t.mu.Unlock()

	now := time.Now()
	elapsed := now.Sub(t.lastRun)
	intervalExpired := t.interval == 0 || elapsed >= t.interval

	if intervalExpired && t.leading {
		// Fire immediately on leading edge
		t.lastRun = now
		t.hasPending = false
		if t.timer != nil {
			t.timer.Stop()
			t.timer = nil
		}
		t.fn(args...)
		return
	}

	// Within interval — record as pending for trailing if enabled
	if t.trailing {
		t.lastArgs = args
		t.hasPending = true
		if t.timer == nil {
			remaining := t.interval - elapsed
			if remaining <= 0 {
				remaining = t.interval
			}
			t.timer = time.AfterFunc(remaining, func() {
				t.mu.Lock()
				defer t.mu.Unlock()
				if t.hasPending {
					t.lastRun = time.Now()
					t.hasPending = false
					t.timer = nil
					t.fn(t.lastArgs...)
				}
			})
		}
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
