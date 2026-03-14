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
//
// The fn callback is always invoked outside the internal mutex to prevent
// deadlocks if fn itself calls back into the Throttled instance.
//
// The function signature uses func(...any) rather than generics because Go does
// not support generic methods on generic types with variadic type parameters.
// For type-safe usage, wrap the throttled call in a typed closure.
type Throttled struct {
	fn         func(args ...any)
	interval   time.Duration
	lastRun    time.Time
	mu         sync.Mutex
	leading    bool
	trailing   bool
	timer      *time.Timer
	lastArgs   []any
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
// The fn is called outside the mutex to avoid deadlocks.
func (t *Throttled) Call(args ...any) {
	t.mu.Lock()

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
		fn := t.fn
		callArgs := make([]any, len(args))
		copy(callArgs, args)
		t.mu.Unlock()
		fn(callArgs...)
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
				var toCall func(args ...any)
				var callArgs []any
				if t.hasPending {
					t.lastRun = time.Now()
					t.hasPending = false
					t.timer = nil
					toCall = t.fn
					callArgs = make([]any, len(t.lastArgs))
					copy(callArgs, t.lastArgs)
				}
				t.mu.Unlock()
				if toCall != nil {
					toCall(callArgs...)
				}
			})
		}
	}
	t.mu.Unlock()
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
