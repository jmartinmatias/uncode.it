package throttle

import (
	"sync"
	"testing"
	"time"
)

func boolPtr(b bool) *bool { return &b }

// lockedInts keeps the first argument of each firing; a trailing firing runs on the timer's
// goroutine, so it is read only through the lock (until 29 Nov 2026 S4 and S10 shared a plain
// slice with that goroutine, which the race detector reports).
type lockedInts struct {
	mu sync.Mutex
	xs []int
}

func (l *lockedInts) fn(args ...any) { l.mu.Lock(); l.xs = append(l.xs, args[0].(int)); l.mu.Unlock() }
func (l *lockedInts) get() []int {
	l.mu.Lock()
	defer l.mu.Unlock()
	return append([]int(nil), l.xs...)
}

func TestThrottle(t *testing.T) {
	t.Run("S1: first call fires immediately", func(t *testing.T) {
		var result int
		fn := Throttle(func(args ...any) { result = args[0].(int) }, 100)
		fn.Call(42)
		if result != 42 {
			t.Errorf("got %d, want 42", result)
		}
	})

	t.Run("S2: second call within interval is ignored", func(t *testing.T) {
		count := 0
		fn := Throttle(func(args ...any) { count++ }, 100)
		fn.Call()
		fn.Call()
		fn.Call()
		if count != 1 {
			t.Errorf("count = %d, want 1", count)
		}
	})

	t.Run("S3: call after interval fires", func(t *testing.T) {
		count := 0
		fn := Throttle(func(args ...any) { count++ }, 30)
		fn.Call()
		time.Sleep(50 * time.Millisecond)
		fn.Call()
		if count != 2 {
			t.Errorf("count = %d, want 2", count)
		}
	})

	t.Run("S4: trailing mode — fires at end with last args", func(t *testing.T) {
		rec := &lockedInts{}
		fn := Throttle(rec.fn, 30, Options{Trailing: true})
		fn.Call(1)
		fn.Call(2)
		fn.Call(3)
		time.Sleep(60 * time.Millisecond)
		calls := rec.get()
		if len(calls) < 2 {
			t.Errorf("calls = %v, want at least [1, 3]", calls)
		} else {
			if calls[0] != 1 {
				t.Errorf("first call = %d, want 1", calls[0])
			}
			if calls[len(calls)-1] != 3 {
				t.Errorf("last call = %d, want 3", calls[len(calls)-1])
			}
		}
	})

	t.Run("S5: cancel prevents trailing execution", func(t *testing.T) {
		count := 0
		fn := Throttle(func(args ...any) { count++ }, 50, Options{Trailing: true})
		fn.Call()
		fn.Call()
		fn.Cancel()
		time.Sleep(80 * time.Millisecond)
		if count != 1 {
			t.Errorf("count = %d, want 1", count)
		}
	})

	t.Run("S6: rapid calls over multiple intervals", func(t *testing.T) {
		count := 0
		fn := Throttle(func(args ...any) { count++ }, 30)
		fn.Call()
		time.Sleep(50 * time.Millisecond)
		fn.Call()
		time.Sleep(50 * time.Millisecond)
		fn.Call()
		if count != 3 {
			t.Errorf("count = %d, want 3", count)
		}
	})

	t.Run("S7: arguments from the call are passed", func(t *testing.T) {
		var args []any
		fn := Throttle(func(a ...any) { args = a }, 100)
		fn.Call(1, "hello")
		if len(args) != 2 || args[0] != 1 || args[1] != "hello" {
			t.Errorf("args = %v, want [1 hello]", args)
		}
	})

	t.Run("S8: separate instances don't interfere", func(t *testing.T) {
		a, b := 0, 0
		fn1 := Throttle(func(args ...any) { a++ }, 100)
		fn2 := Throttle(func(args ...any) { b++ }, 100)
		fn1.Call()
		fn1.Call()
		fn2.Call()
		if a != 1 {
			t.Errorf("a = %d, want 1", a)
		}
		if b != 1 {
			t.Errorf("b = %d, want 1", b)
		}
	})

	t.Run("S9: zero interval — every call fires", func(t *testing.T) {
		count := 0
		fn := Throttle(func(args ...any) { count++ }, 0)
		fn.Call()
		fn.Call()
		fn.Call()
		if count != 3 {
			t.Errorf("count = %d, want 3", count)
		}
	})

	t.Run("S10: leading false, trailing true — skips first, fires last", func(t *testing.T) {
		rec := &lockedInts{}
		fn := Throttle(
			rec.fn,
			30,
			Options{Leading: boolPtr(false), Trailing: true},
		)
		fn.Call(1)
		fn.Call(2)
		fn.Call(3)
		// Should not have fired yet
		if calls := rec.get(); len(calls) != 0 {
			t.Errorf("calls = %v, want [] before delay", calls)
		}
		time.Sleep(60 * time.Millisecond)
		if calls := rec.get(); len(calls) != 1 || calls[0] != 3 {
			t.Errorf("calls = %v, want [3]", calls)
		}
	})
}

// Rules proved in Lean (throttle section of proofs/lean/Uncode/Level1.lean).
func TestProvedRules(t *testing.T) {
	collect := func() (func(args ...any), func() []int) {
		var mu sync.Mutex
		var got []int
		return func(args ...any) { mu.Lock(); got = append(got, args[0].(int)); mu.Unlock() },
			func() []int { mu.Lock(); defer mu.Unlock(); return append([]int(nil), got...) }
	}
	same := func(a, b []int) bool {
		if len(a) != len(b) {
			return false
		}
		for i := range a {
			if a[i] != b[i] {
				return false
			}
		}
		return true
	}

	t.Run("spec S11: two firings are never closer than the interval, in any mode", func(t *testing.T) {
		for _, opts := range []Options{{}, {Trailing: true}, {Leading: boolPtr(false), Trailing: true}} {
			var mu sync.Mutex
			var stamps []time.Time
			th := Throttle(func(args ...any) { mu.Lock(); stamps = append(stamps, time.Now()); mu.Unlock() }, 30, opts)
			for i := 0; i < 40; i++ {
				th.Call()
				if i%7 == 0 {
					th.Cancel()
				}
				time.Sleep(4 * time.Millisecond)
			}
			time.Sleep(50 * time.Millisecond)
			mu.Lock()
			if len(stamps) < 2 {
				t.Errorf("%+v: fired %d times", opts, len(stamps))
			}
			for i := 1; i < len(stamps); i++ {
				if gap := stamps[i].Sub(stamps[i-1]); gap < 30*time.Millisecond {
					t.Errorf("%+v: firings %v apart", opts, gap)
				}
			}
			mu.Unlock()
		}
	})

	t.Run("spec S11: the interval is counted from the moment the function came back", func(t *testing.T) {
		// Counted from the decision to fire, two firings seen from inside the function could be a
		// hair closer than the interval (BUGS.md, rows 148 and 702). A run that took as long as the
		// interval, on a busy machine, says nothing: the next may start while it still runs.
		for _, opts := range []Options{{}, {Trailing: true}, {Leading: boolPtr(false), Trailing: true}} {
			var mu sync.Mutex
			var began, ended []time.Time
			th := Throttle(func(args ...any) {
				start := time.Now()
				time.Sleep(20 * time.Millisecond)
				mu.Lock()
				began, ended = append(began, start), append(ended, time.Now())
				mu.Unlock()
			}, 60, opts)
			var wg sync.WaitGroup
			for i := 0; i < 90; i++ {
				wg.Add(1)
				go func() { defer wg.Done(); th.Call() }()
				time.Sleep(4 * time.Millisecond)
			}
			wg.Wait()
			time.Sleep(150 * time.Millisecond)
			mu.Lock()
			if len(began) < 3 {
				t.Errorf("%+v: fired %d times", opts, len(began))
			}
			for i := 1; i < len(began); i++ {
				if ended[i-1].Sub(began[i-1]) >= 50*time.Millisecond {
					continue
				}
				if gap := began[i].Sub(ended[i-1]); gap < 60*time.Millisecond {
					t.Errorf("%+v: fired %v after the last one came back", opts, gap)
				}
			}
			mu.Unlock()
		}
	})

	t.Run("spec S12: the trailing firing starts the next interval", func(t *testing.T) {
		fn, got := collect()
		th := Throttle(fn, 40, Options{Trailing: true})
		th.Call(1)
		th.Call(2)
		time.Sleep(55 * time.Millisecond)
		th.Call(3)
		if !same(got(), []int{1, 2}) {
			t.Fatalf("got %v, want [1 2]", got())
		}
		time.Sleep(70 * time.Millisecond)
		if !same(got(), []int{1, 2, 3}) {
			t.Errorf("got %v, want [1 2 3]", got())
		}
	})

	t.Run("spec S13: it never fires more often than it was called", func(t *testing.T) {
		fn, got := collect()
		th := Throttle(fn, 5, Options{Trailing: true})
		for i := 0; i < 20; i++ {
			th.Call(i)
			if i%4 == 0 {
				time.Sleep(7 * time.Millisecond)
			}
		}
		time.Sleep(30 * time.Millisecond)
		if n := len(got()); n == 0 || n > 20 {
			t.Errorf("fired %d times for 20 calls", n)
		}
	})

	t.Run("spec S14: an interval below zero counts as 0", func(t *testing.T) {
		fn, got := collect()
		th := Throttle(fn, -50)
		th.Call(1)
		th.Call(2)
		if !same(got(), []int{1, 2}) {
			t.Errorf("got %v, want [1 2]", got())
		}
	})

	t.Run("spec S17: cancel does not reopen the gate", func(t *testing.T) {
		fn, got := collect()
		th := Throttle(fn, 50)
		th.Call(1)
		th.Cancel()
		th.Call(2)
		if !same(got(), []int{1}) {
			t.Errorf("got %v, want [1]", got())
		}
	})

	t.Run("spec S18: a cancelled timer that already started to fire does nothing", func(t *testing.T) {
		fn, got := collect()
		th := Throttle(fn, 40, Options{Trailing: true})
		th.Call(1)
		th.Call(2)
		th.mu.Lock()
		stale := th.gen
		th.mu.Unlock()
		th.Cancel()
		th.Call(3)
		th.expire(stale)
		if !same(got(), []int{1}) {
			t.Fatalf("got %v, want [1]", got())
		}
		time.Sleep(70 * time.Millisecond)
		if !same(got(), []int{1, 3}) {
			t.Errorf("got %v, want [1 3]", got())
		}
	})

	t.Run("spec S19: the function may call back in", func(t *testing.T) {
		var th *Throttled
		fn, got := collect()
		th = Throttle(func(args ...any) {
			fn(args...)
			th.Cancel()
			th.Call(args[0].(int) + 1)
		}, 30, Options{Trailing: true})
		done := make(chan struct{})
		go func() { th.Call(1); close(done) }()
		select {
		case <-done:
		case <-time.After(time.Second):
			t.Fatal("hung")
		}
		time.Sleep(50 * time.Millisecond)
		th.Cancel()
		if g := got(); len(g) < 2 || g[0] != 1 || g[1] != 2 {
			t.Errorf("got %v, want it to start [1 2]", g)
		}
	})

	t.Run("spec S20: the arguments are the ones at the time of the call", func(t *testing.T) {
		fn, got := collect()
		th := Throttle(fn, 20, Options{Trailing: true})
		th.Call(0)
		xs := []any{1}
		th.Call(xs...)
		xs[0] = 2
		time.Sleep(50 * time.Millisecond)
		if !same(got(), []int{0, 1}) {
			t.Errorf("got %v, want [0 1]", got())
		}
	})
}

// Found 25 Dec 2026 by scripts/throttle_diff.py. "The next run cannot start sooner than one interval
// after the last one ended" (SPEC.md). A function slower than the interval ran twice at once: the
// interval was over before the function came back.
func TestNoRunStartsWhileTheLastOneStillRuns(t *testing.T) {
	type span struct {
		x          int
		start, end time.Time
	}
	for _, trailing := range []bool{false, true} {
		var mu sync.Mutex
		var runs []span
		got := func() []span { mu.Lock(); defer mu.Unlock(); return append([]span(nil), runs...) }
		began, mayEnd, ended := make(chan struct{}), make(chan struct{}), make(chan struct{})
		th := Throttle(func(args ...any) {
			r := span{x: args[0].(int), start: time.Now()}
			if r.x == 1 {
				close(began)
				<-mayEnd
			}
			r.end = time.Now()
			mu.Lock()
			runs = append(runs, r)
			mu.Unlock()
		}, 10, Options{Trailing: trailing})
		go func() { th.Call(1); close(ended) }()
		<-began
		time.Sleep(40 * time.Millisecond) // longer than the interval, and call 1 still runs
		th.Call(2)
		time.Sleep(40 * time.Millisecond)
		if g := got(); len(g) != 0 {
			t.Fatalf("trailing %v: %d runs ended while the first still ran", trailing, len(g))
		}
		close(mayEnd)
		<-ended
		want := 1
		if trailing {
			want = 2
		}
		for i := 0; i < 200 && len(got()) < want; i++ {
			time.Sleep(5 * time.Millisecond)
		}
		time.Sleep(30 * time.Millisecond)
		g := got()
		if len(g) != want {
			t.Fatalf("trailing %v: %d runs, want %d", trailing, len(g), want)
		}
		if trailing && (g[1].x != 2 || g[1].start.Sub(g[0].end) < 10*time.Millisecond) {
			t.Errorf("run %d began %v after the first ended", g[1].x, g[1].start.Sub(g[0].end))
		}
	}
}
