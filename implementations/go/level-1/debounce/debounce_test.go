package debounce

import (
	"sync"
	"testing"
	"time"
)

// recorder keeps every firing's arguments; the function runs on the timer's goroutine, so the
// tests read what it saw only through the lock. Until 29 Nov 2026 these tests shared plain
// variables with the timer goroutine, which the race detector reports.
type recorder struct {
	mu    sync.Mutex
	calls [][]any
}

func (r *recorder) fn(args ...any) {
	r.mu.Lock()
	defer r.mu.Unlock()
	r.calls = append(r.calls, args)
}

func (r *recorder) all() [][]any {
	r.mu.Lock()
	defer r.mu.Unlock()
	return append([][]any(nil), r.calls...)
}

func (r *recorder) count() int { return len(r.all()) }

// firsts gives the first argument of each firing.
func (r *recorder) firsts() []int {
	var out []int
	for _, c := range r.all() {
		out = append(out, c[0].(int))
	}
	return out
}

// last gives the first argument of the last firing, or 0.
func (r *recorder) last() int {
	f := r.firsts()
	if len(f) == 0 {
		return 0
	}
	return f[len(f)-1]
}

func TestDebounce(t *testing.T) {
	t.Run("S1: single call fires after delay", func(t *testing.T) {
		r := &recorder{}
		fn := Debounce(r.fn, 20)
		fn.Call(42)
		time.Sleep(40 * time.Millisecond)
		if r.last() != 42 {
			t.Errorf("got %d, want 42", r.last())
		}
	})

	t.Run("S2: rapid calls — only last fires", func(t *testing.T) {
		r := &recorder{}
		fn := Debounce(r.fn, 30)
		fn.Call(1)
		fn.Call(2)
		fn.Call(3)
		time.Sleep(60 * time.Millisecond)
		if calls := r.firsts(); len(calls) != 1 || calls[0] != 3 {
			t.Errorf("calls = %v, want [3]", calls)
		}
	})

	t.Run("S3: timer resets on each call", func(t *testing.T) {
		r := &recorder{}
		fn := Debounce(r.fn, 30)
		fn.Call(1)
		time.Sleep(15 * time.Millisecond)
		fn.Call(2)
		time.Sleep(15 * time.Millisecond)
		fn.Call(3)
		time.Sleep(60 * time.Millisecond)
		if r.last() != 3 {
			t.Errorf("got %d, want 3", r.last())
		}
	})

	t.Run("S4: cancel prevents execution", func(t *testing.T) {
		r := &recorder{}
		fn := Debounce(r.fn, 30)
		fn.Call()
		fn.Cancel()
		time.Sleep(60 * time.Millisecond)
		if r.count() != 0 {
			t.Error("fn should not have been called after cancel")
		}
	})

	t.Run("S5: flush executes immediately", func(t *testing.T) {
		r := &recorder{}
		fn := Debounce(r.fn, 100)
		fn.Call(42)
		fn.Flush()
		if r.last() != 42 {
			t.Errorf("got %d, want 42", r.last())
		}
	})

	t.Run("S6: flush with nothing pending is no-op", func(t *testing.T) {
		r := &recorder{}
		fn := Debounce(r.fn, 30)
		fn.Flush()
		if r.count() != 0 {
			t.Errorf("count = %d, want 0", r.count())
		}
	})

	t.Run("S8: no execution before delay", func(t *testing.T) {
		r := &recorder{}
		fn := Debounce(r.fn, 50)
		fn.Call()
		time.Sleep(20 * time.Millisecond)
		if r.count() != 0 {
			t.Error("should not have fired before delay")
		}
		// Wait for it to complete
		time.Sleep(50 * time.Millisecond)
	})

	t.Run("S9: separate instances don't interfere", func(t *testing.T) {
		a, b := &recorder{}, &recorder{}
		fn1 := Debounce(a.fn, 20)
		fn2 := Debounce(b.fn, 200)
		fn1.Call()
		time.Sleep(40 * time.Millisecond)
		if a.count() != 1 {
			t.Errorf("a = %d, want 1", a.count())
		}
		if b.count() != 0 {
			t.Errorf("b = %d, want 0 (fn2 not triggered)", b.count())
		}
		fn2.Cancel()
	})

	t.Run("S10: arguments from last call are used", func(t *testing.T) {
		r := &recorder{}
		fn := Debounce(r.fn, 20)
		fn.Call(1, "a")
		fn.Call(2, "b")
		time.Sleep(50 * time.Millisecond)
		all := r.all()
		if len(all) != 1 || len(all[0]) != 2 || all[0][0] != 2 || all[0][1] != "b" {
			t.Errorf("args = %v, want [[2 b]]", all)
		}
	})
}

func TestDebounceLeading(t *testing.T) {
	t.Run("S7: leading mode fires first call immediately", func(t *testing.T) {
		r := &recorder{}
		fn := Debounce(r.fn, 30, Options{Leading: true})
		fn.Call(1)
		// Should fire immediately
		if calls := r.firsts(); len(calls) != 1 || calls[0] != 1 {
			t.Errorf("after Call(1), calls = %v, want [1]", calls)
		}
		fn.Call(2)
		fn.Call(3)
		time.Sleep(60 * time.Millisecond)
		// After quiet period, should fire with last args (trailing)
		if calls := r.firsts(); len(calls) < 2 {
			t.Errorf("after quiet period, calls = %v, want [1, 3]", calls)
		} else if calls[len(calls)-1] != 3 {
			t.Errorf("last call = %v, want 3; calls=%v", calls[len(calls)-1], calls)
		}
	})
}

// Rules proved in Lean (debounce section of proofs/lean/Uncode/Level1.lean).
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

	t.Run("spec S7: leading, the first call fires at once and the last when the burst ends", func(t *testing.T) {
		fn, got := collect()
		d := Debounce(fn, 30, Options{Leading: true})
		d.Call(1)
		d.Call(2)
		d.Call(3)
		if !same(got(), []int{1}) {
			t.Fatalf("at once: %v, want [1]", got())
		}
		time.Sleep(70 * time.Millisecond)
		if !same(got(), []int{1, 3}) {
			t.Errorf("got %v, want [1 3]", got())
		}
	})

	t.Run("spec S11: leading, a single call fires once", func(t *testing.T) {
		fn, got := collect()
		d := Debounce(fn, 20, Options{Leading: true})
		d.Call(1)
		time.Sleep(50 * time.Millisecond)
		if !same(got(), []int{1}) {
			t.Errorf("got %v, want [1]", got())
		}
	})

	t.Run("spec S12: flush fires the waiting call once", func(t *testing.T) {
		fn, got := collect()
		d := Debounce(fn, 20)
		d.Call(1)
		d.Call(2)
		d.Flush()
		d.Flush()
		time.Sleep(50 * time.Millisecond)
		if !same(got(), []int{2}) {
			t.Errorf("got %v, want [2]", got())
		}
	})

	t.Run("spec S13: leading, flush ends the burst, so the next call fires at once", func(t *testing.T) {
		fn, got := collect()
		d := Debounce(fn, 40, Options{Leading: true})
		d.Call(1)
		d.Flush()
		d.Call(2)
		if !same(got(), []int{1, 2}) {
			t.Errorf("got %v, want [1 2]", got())
		}
		d.Cancel()
	})

	t.Run("spec S14: it never fires more often than it was called", func(t *testing.T) {
		fn, got := collect()
		d := Debounce(fn, 5, Options{Leading: true})
		called := 0
		for i := 0; i < 20; i++ {
			d.Call(i)
			called++
			if i%3 == 0 {
				d.Flush()
			}
			if i%5 == 0 {
				d.Cancel()
			}
			if i%4 == 0 {
				time.Sleep(8 * time.Millisecond)
			}
		}
		time.Sleep(30 * time.Millisecond)
		if n := len(got()); n == 0 || n > called {
			t.Errorf("fired %d times for %d calls", n, called)
		}
	})

	t.Run("spec S15: a timer that was replaced cannot fire the newer call early", func(t *testing.T) {
		fn, got := collect()
		d := Debounce(fn, 60)
		d.Call(1)
		d.mu.Lock()
		stale := d.gen
		d.mu.Unlock()
		d.Call(2)
		d.expire(stale) // the old timer had already started to fire when the new call arrived
		if len(got()) != 0 {
			t.Fatalf("fired early: %v", got())
		}
		time.Sleep(100 * time.Millisecond)
		if !same(got(), []int{2}) {
			t.Errorf("got %v, want [2]", got())
		}
	})

	t.Run("spec S16: a delay below zero counts as 0", func(t *testing.T) {
		fn, got := collect()
		Debounce(fn, -50).Call(1)
		time.Sleep(30 * time.Millisecond)
		if !same(got(), []int{1}) {
			t.Errorf("got %v, want [1]", got())
		}
	})

	t.Run("spec S18: the function may cancel, flush or call from inside itself", func(t *testing.T) {
		var d *Debounced
		fn, got := collect()
		d = Debounce(func(args ...any) {
			fn(args...)
			d.Cancel()
			d.Flush()
			if args[0].(int) < 2 {
				d.Call(args[0].(int) + 1)
			}
		}, 10, Options{Leading: true})
		done := make(chan struct{})
		go func() { d.Call(1); close(done) }()
		select {
		case <-done:
		case <-time.After(time.Second):
			t.Fatal("hung")
		}
		time.Sleep(40 * time.Millisecond)
		if !same(got(), []int{1, 2}) {
			t.Errorf("got %v, want [1 2]", got())
		}
	})

	t.Run("spec S20: the arguments are the ones at the time of the call", func(t *testing.T) {
		fn, got := collect()
		d := Debounce(fn, 10)
		xs := []any{1}
		d.Call(xs...)
		xs[0] = 2
		time.Sleep(40 * time.Millisecond)
		if !same(got(), []int{1}) {
			t.Errorf("got %v, want [1]", got())
		}
	})
}
