package throttle

import (
	"testing"
	"time"
)

func boolPtr(b bool) *bool { return &b }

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
		var calls []int
		fn := Throttle(func(args ...any) { calls = append(calls, args[0].(int)) }, 30, Options{Trailing: true})
		fn.Call(1)
		fn.Call(2)
		fn.Call(3)
		time.Sleep(60 * time.Millisecond)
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
		var calls []int
		fn := Throttle(
			func(args ...any) { calls = append(calls, args[0].(int)) },
			30,
			Options{Leading: boolPtr(false), Trailing: true},
		)
		fn.Call(1)
		fn.Call(2)
		fn.Call(3)
		// Should not have fired yet
		if len(calls) != 0 {
			t.Errorf("calls = %v, want [] before delay", calls)
		}
		time.Sleep(60 * time.Millisecond)
		if len(calls) != 1 || calls[0] != 3 {
			t.Errorf("calls = %v, want [3]", calls)
		}
	})
}
