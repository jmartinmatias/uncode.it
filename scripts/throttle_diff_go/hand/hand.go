// Package hand stands in for Go's time package in the throttle, on a clock that the driver of
// scripts/throttle_diff.py moves, as scripts/diff_clock.py does in Python. It has only what the
// throttle uses. The goroutine that moves the clock runs the timers, one at a time, in the order they
// are due; timers due at one instant run in the order they were set.
package hand

import (
	"slices"
	"time"
)

type (
	Duration = time.Duration
	Time     = time.Time
)

const Millisecond = time.Millisecond

// Timer is what AfterFunc gives back.
type Timer struct {
	due      Duration
	f        func()
	throttle bool // set by the throttle, not by the driver
}

var (
	now    Duration
	timers []*Timer
	ran    int // timers, since Reset
	// Most is how many timers of the throttle may be to come at once, and Spare counts those over it.
	Most, Spare int
	// Late is how far the clock that Now reads has run on while no timer ran.
	Late func() Duration
)

// Reset forgets every timer and sets the clock to 0.
func Reset() {
	now, timers, ran, Most, Spare, Late = 0, nil, 0, 1, 0, func() Duration { return 0 }
}

// Since is the time since Reset, as the timers count it.
func Since() Duration { return now }

func Now() Time { return time.Unix(0, 0).Add(now + Late()) }

func AfterFunc(d Duration, f func()) *Timer {
	t := &Timer{now + max(d, 0), f, true}
	timers = append(timers, t)
	if ToCome() > Most {
		Spare++
	}
	return t
}

// Event sets a timer of the driver, which plays an event of a case at `at`.
func Event(at Duration, f func()) { timers = append(timers, &Timer{at, f, false}) }

// ToCome is how many timers of the throttle are not due yet.
func ToCome() (n int) {
	for _, t := range timers {
		if t.throttle && t.due > now {
			n++
		}
	}
	return n
}

// Stop comes too late for a timer that is due: it has started, and its function still runs.
func (t *Timer) Stop() bool {
	i := slices.Index(timers, t)
	if i < 0 || t.due <= now {
		return false
	}
	timers = slices.Delete(timers, i, i+1)
	return true
}

// RunTo moves the clock to `end` and runs every timer due by then.
func RunTo(end Duration) {
	for {
		first := -1
		for i, t := range timers {
			if t.due <= end && (first < 0 || t.due < timers[first].due) {
				first = i
			}
		}
		if first < 0 {
			now = max(now, end)
			return
		}
		if ran++; ran > 1000 {
			panic("timers without end")
		}
		t := timers[first]
		timers = slices.Delete(timers, first, first+1)
		now = max(now, t.due)
		t.f()
	}
}
