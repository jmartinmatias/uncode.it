package debounce

import (
	"testing"
	"time"
)

func TestDebounce(t *testing.T) {
	t.Run("S1: single call fires after delay", func(t *testing.T) {
		var result int
		fn := Debounce(func(args ...any) { result = args[0].(int) }, 20)
		fn.Call(42)
		time.Sleep(40 * time.Millisecond)
		if result != 42 {
			t.Errorf("got %d, want 42", result)
		}
	})

	t.Run("S2: rapid calls — only last fires", func(t *testing.T) {
		var calls []int
		fn := Debounce(func(args ...any) { calls = append(calls, args[0].(int)) }, 30)
		fn.Call(1)
		fn.Call(2)
		fn.Call(3)
		time.Sleep(60 * time.Millisecond)
		if len(calls) != 1 || calls[0] != 3 {
			t.Errorf("calls = %v, want [3]", calls)
		}
	})

	t.Run("S3: timer resets on each call", func(t *testing.T) {
		var result int
		fn := Debounce(func(args ...any) { result = args[0].(int) }, 30)
		fn.Call(1)
		time.Sleep(15 * time.Millisecond)
		fn.Call(2)
		time.Sleep(15 * time.Millisecond)
		fn.Call(3)
		time.Sleep(60 * time.Millisecond)
		if result != 3 {
			t.Errorf("got %d, want 3", result)
		}
	})

	t.Run("S4: cancel prevents execution", func(t *testing.T) {
		called := false
		fn := Debounce(func(args ...any) { called = true }, 30)
		fn.Call()
		fn.Cancel()
		time.Sleep(60 * time.Millisecond)
		if called {
			t.Error("fn should not have been called after cancel")
		}
	})

	t.Run("S5: flush executes immediately", func(t *testing.T) {
		var result int
		fn := Debounce(func(args ...any) { result = args[0].(int) }, 100)
		fn.Call(42)
		fn.Flush()
		if result != 42 {
			t.Errorf("got %d, want 42", result)
		}
	})

	t.Run("S6: flush with nothing pending is no-op", func(t *testing.T) {
		count := 0
		fn := Debounce(func(args ...any) { count++ }, 30)
		fn.Flush()
		if count != 0 {
			t.Errorf("count = %d, want 0", count)
		}
	})

	t.Run("S8: no execution before delay", func(t *testing.T) {
		called := false
		fn := Debounce(func(args ...any) { called = true }, 50)
		fn.Call()
		time.Sleep(20 * time.Millisecond)
		if called {
			t.Error("should not have fired before delay")
		}
		// Wait for it to complete
		time.Sleep(50 * time.Millisecond)
	})

	t.Run("S9: separate instances don't interfere", func(t *testing.T) {
		a, b := 0, 0
		fn1 := Debounce(func(args ...any) { a++ }, 20)
		fn2 := Debounce(func(args ...any) { b++ }, 200)
		fn1.Call()
		time.Sleep(40 * time.Millisecond)
		if a != 1 {
			t.Errorf("a = %d, want 1", a)
		}
		if b != 0 {
			t.Errorf("b = %d, want 0 (fn2 not triggered)", b)
		}
		fn2.Cancel()
	})

	t.Run("S10: arguments from last call are used", func(t *testing.T) {
		var args []any
		fn := Debounce(func(a ...any) { args = a }, 20)
		fn.Call(1, "a")
		fn.Call(2, "b")
		time.Sleep(50 * time.Millisecond)
		if len(args) != 2 || args[0] != 2 || args[1] != "b" {
			t.Errorf("args = %v, want [2 b]", args)
		}
	})
}

func TestDebounceLeading(t *testing.T) {
	t.Run("S7: leading mode fires first call immediately", func(t *testing.T) {
		var calls []int
		fn := Debounce(func(args ...any) { calls = append(calls, args[0].(int)) }, 30, Options{Leading: true})
		fn.Call(1)
		// Should fire immediately
		if len(calls) != 1 || calls[0] != 1 {
			t.Errorf("after Call(1), calls = %v, want [1]", calls)
		}
		fn.Call(2)
		fn.Call(3)
		time.Sleep(60 * time.Millisecond)
		// After quiet period, should fire with last args (trailing)
		if len(calls) < 2 {
			t.Errorf("after quiet period, calls = %v, want [1, 3]", calls)
		} else if calls[len(calls)-1] != 3 {
			t.Errorf("last call = %v, want 3; calls=%v", calls[len(calls)-1], calls)
		}
	})
}
