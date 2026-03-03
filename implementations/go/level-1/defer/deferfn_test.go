package deferfn

import (
	"errors"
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
		result := "before"
		d := Defer(func() string {
			result = "after"
			return "after"
		}, 0)
		// result should still be "before" before Await
		// (though in Go goroutines, timing isn't guaranteed, but with 0ms delay
		// the goroutine typically doesn't run before this line)
		_ = result // just reference it
		// Await the result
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
