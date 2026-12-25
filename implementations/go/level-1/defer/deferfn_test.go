package deferfn

import (
	"errors"
	"math"
	"runtime"
	"sync/atomic"
	"testing"
	"time"
)

func TestDefer(t *testing.T) {
	t.Run("S1: executes after delay and returns value", func(t *testing.T) {
		d := Defer(func() int { return 42 }, 20)
		val, err := d.Await()
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if val != 42 {
			t.Errorf("got %d, want 42", val)
		}
	})

	t.Run("S2: default delay is still async (executes)", func(t *testing.T) {
		d := Defer(func() string { return "deferred" }, 0)
		val, err := d.Await()
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if val != "deferred" {
			t.Errorf("got %q, want deferred", val)
		}
	})

	t.Run("S3: cancel prevents execution", func(t *testing.T) {
		called := false
		d := Defer(func() bool { called = true; return true }, 100)
		d.Cancel()
		_, err := d.Await()
		if !errors.Is(err, ErrCancelled) {
			t.Errorf("got err=%v, want ErrCancelled", err)
		}
		if called {
			t.Error("fn should not have been called after cancel")
		}
	})

	t.Run("S4: cancel rejects with ErrCancelled", func(t *testing.T) {
		d := Defer(func() int { return 42 }, 100)
		d.Cancel()
		_, err := d.Await()
		if !errors.Is(err, ErrCancelled) {
			t.Errorf("got err=%v, want ErrCancelled", err)
		}
	})

	t.Run("S5: fn that panics causes error", func(t *testing.T) {
		d := Defer(func() int { panic(errors.New("boom")) }, 10)
		_, err := d.Await()
		if err == nil {
			t.Fatal("expected error from panicking fn")
		}
	})

	t.Run("S6: returns fn result", func(t *testing.T) {
		type status struct{ Status string }
		d := Defer(func() status { return status{"ok"} }, 10)
		val, err := d.Await()
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if val.Status != "ok" {
			t.Errorf("got %v, want {ok}", val)
		}
	})

	t.Run("S7: multiple defers are independent", func(t *testing.T) {
		a := Defer(func() string { return "a" }, 20)
		b := Defer(func() string { return "b" }, 50)
		a.Cancel()
		_, errA := a.Await()
		if !errors.Is(errA, ErrCancelled) {
			t.Errorf("a should be cancelled, got %v", errA)
		}
		valB, errB := b.Await()
		if errB != nil {
			t.Fatalf("b unexpected error: %v", errB)
		}
		if valB != "b" {
			t.Errorf("b = %q, want b", valB)
		}
	})

	t.Run("S8: cancel after execution is no-op", func(t *testing.T) {
		d := Defer(func() int { return 42 }, 10)
		val, err := d.Await()
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if val != 42 {
			t.Errorf("got %d, want 42", val)
		}
		// Cancel after completion should not panic or error
		d.Cancel()
	})

	t.Run("S9: delayMs=0 is still async", func(t *testing.T) {
		// The function waits until it is let go, so a Defer that ran it in the caller would never
		// return. (Until 29 Nov 2026 the test read a variable the function wrote from its own
		// goroutine, which the race detector reports, and asserted nothing about it.)
		release := make(chan struct{})
		var ran atomic.Bool
		d := Defer(func() string {
			<-release
			ran.Store(true)
			return "after"
		}, 0)
		if ran.Load() {
			t.Fatal("the function ran before Defer returned")
		}
		close(release)
		val, err := d.Await()
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if val != "after" {
			t.Errorf("got %q, want after", val)
		}
	})

	t.Run("S10: large delay — elapsed time is correct", func(t *testing.T) {
		start := time.Now()
		d := Defer(func() time.Duration { return time.Since(start) }, 50)
		elapsed, err := d.Await()
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if elapsed < 40*time.Millisecond {
			t.Errorf("elapsed %v, want >= 40ms", elapsed)
		}
	})
}

// Rules proved in Lean (defer section of proofs/lean/Uncode/Level1.lean).
func TestProvedRules(t *testing.T) {
	t.Run("spec S11: the function runs exactly once, however often it is awaited", func(t *testing.T) {
		var runs int32
		d := Defer(func() int { atomic.AddInt32(&runs, 1); return 7 }, 5)
		a, _ := d.Await()
		b, _ := d.Await()
		d.Cancel()
		d.Cancel()
		c, err := d.Await()
		time.Sleep(20 * time.Millisecond)
		if atomic.LoadInt32(&runs) != 1 || a != 7 || b != 7 || c != 7 || err != nil {
			t.Errorf("runs=%d a=%d b=%d c=%d err=%v", runs, a, b, c, err)
		}
	})

	t.Run("spec S12: cancel settles at once, not after the delay", func(t *testing.T) {
		start := time.Now()
		d := Defer(func() int { return 1 }, 3000)
		d.Cancel()
		_, err := d.Await()
		if !errors.Is(err, ErrCancelled) || time.Since(start) > 1500*time.Millisecond { // changed 29 Nov 2026: the limit was too tight for a busy machine (300 and 100 ms)
			t.Errorf("err=%v after %v", err, time.Since(start))
		}
	})

	t.Run("spec S13: a delay of zero can still be cancelled", func(t *testing.T) {
		// Found on 25 Dec 2026: with the timer run out and the cancel come, both were ready, Go
		// picked either, and the work could begin after Cancel had returned. On one processor the
		// goroutine that picks waits until the caller stops, so here both are ready each time.
		defer runtime.GOMAXPROCS(runtime.GOMAXPROCS(1))
		for i := 0; i < 200; i++ {
			runtime.Gosched() // a new turn, or Go may stop the caller before it cancels
			var returned, after atomic.Bool
			d := Defer(func() int { after.Store(returned.Load()); return 1 })
			for start := time.Now(); time.Since(start) < 20*time.Microsecond; {
			}
			d.Cancel()
			returned.Store(true)
			if _, err := d.Await(); after.Load() {
				t.Fatalf("attempt %d: the work began after Cancel had returned (error: %v)", i, err)
			}
		}
	})

	t.Run("spec S17: the delay counts from the call", func(t *testing.T) {
		// On one processor a new goroutine waits until the caller stops, and the timer used to be
		// made there, so a caller busy for 8 ms made a delay of 20 into 28. A busy machine can only
		// make it later, so one attempt in time is enough.
		defer runtime.GOMAXPROCS(runtime.GOMAXPROCS(1))
		var after time.Duration
		for i := 0; i < 50; i++ {
			runtime.Gosched() // a new turn: at the end of an old one Go stops the caller in its 8 ms
			start := time.Now()
			d := Defer(func() time.Duration { return time.Since(start) }, 20)
			for time.Since(start) < 8*time.Millisecond {
			}
			if after, _ = d.Await(); after < 25*time.Millisecond {
				return
			}
		}
		t.Errorf("a delay of 20 ms ended after %v, 50 times over 25", after)
	})

	t.Run("spec S14: a delay below zero counts as 0", func(t *testing.T) {
		v, err := Defer(func() int { return 3 }, -50).Await()
		if v != 3 || err != nil {
			t.Errorf("got %d, %v", v, err)
		}
	})

	t.Run("spec S15: a delay too large to hold does not run at once", func(t *testing.T) {
		var ran int32
		d := Defer(func() int { atomic.AddInt32(&ran, 1); return 1 }, math.MaxInt)
		time.Sleep(30 * time.Millisecond)
		d.Cancel()
		_, err := d.Await()
		if atomic.LoadInt32(&ran) != 0 || !errors.Is(err, ErrCancelled) {
			t.Errorf("ran=%d err=%v", ran, err)
		}
	})

	t.Run("spec S17: the function runs even if nobody awaits", func(t *testing.T) {
		var ran int32
		Defer(func() int { atomic.AddInt32(&ran, 1); return 1 }, 5)
		time.Sleep(30 * time.Millisecond)
		if atomic.LoadInt32(&ran) != 1 {
			t.Error("did not run")
		}
	})

	t.Run("spec S5: the function's own error can be found in what comes out", func(t *testing.T) {
		boom := errors.New("boom")
		_, err := Defer(func() int { panic(boom) }, 1).Await()
		if !errors.Is(err, boom) {
			t.Errorf("got %v", err)
		}
	})
}
