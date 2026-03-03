package tap

import (
	"errors"
	"testing"
)

func TestTap(t *testing.T) {
	t.Run("S1: returns original value", func(t *testing.T) {
		fn := Tap(func(x int) {})
		got := fn(42)
		if got != 42 {
			t.Errorf("got %d, want 42", got)
		}
	})

	t.Run("S2: fn return value ignored — original returned", func(t *testing.T) {
		// Tap takes func(T) (no return), so the side effect doesn't interfere.
		// Verify the value is unchanged.
		fn := Tap(func(x int) { _ = x * 100 })
		got := fn(42)
		if got != 42 {
			t.Errorf("got %d, want 42", got)
		}
	})

	t.Run("S3: side effect executes", func(t *testing.T) {
		var log []int
		fn := Tap(func(x int) { log = append(log, x) })
		fn(42)
		if len(log) != 1 || log[0] != 42 {
			t.Errorf("log = %v, want [42]", log)
		}
	})

	t.Run("S5: fn panics — tap panics", func(t *testing.T) {
		fn := Tap(func(x int) { panic("boom") })
		defer func() {
			if r := recover(); r == nil {
				t.Error("expected panic but did not panic")
			}
		}()
		fn(42)
	})

	t.Run("S6: called exactly once", func(t *testing.T) {
		count := 0
		fn := Tap(func(x int) { count++ })
		fn(42)
		if count != 1 {
			t.Errorf("count = %d, want 1", count)
		}
	})

	t.Run("S9: nil pointer passes through", func(t *testing.T) {
		fn := Tap(func(x *int) {})
		got := fn(nil)
		if got != nil {
			t.Errorf("got %v, want nil", got)
		}
	})

	t.Run("S10: chained taps", func(t *testing.T) {
		var a, b []int
		fn1 := Tap(func(x int) { a = append(a, x) })
		fn2 := Tap(func(x int) { b = append(b, x) })
		v := fn1(42)
		fn2(v)
		if len(a) != 1 || a[0] != 42 {
			t.Errorf("a = %v, want [42]", a)
		}
		if len(b) != 1 || b[0] != 42 {
			t.Errorf("b = %v, want [42]", b)
		}
	})
}

func TestTapAsync(t *testing.T) {
	t.Run("S8: async tap returns value and no error", func(t *testing.T) {
		var log []int
		fn := TapAsync(func(x int) error {
			log = append(log, x)
			return nil
		})
		val, err := fn(42)
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if val != 42 {
			t.Errorf("got %d, want 42", val)
		}
		if len(log) != 1 || log[0] != 42 {
			t.Errorf("log = %v, want [42]", log)
		}
	})

	t.Run("S8: async tap propagates error but still returns value", func(t *testing.T) {
		fn := TapAsync(func(x int) error {
			return errors.New("tap failed")
		})
		val, err := fn(42)
		if err == nil {
			t.Fatal("expected error, got nil")
		}
		if val != 42 {
			t.Errorf("got %d, want 42", val)
		}
	})
}

func TestTapWithObjects(t *testing.T) {
	t.Run("S7: works with objects (returns same reference)", func(t *testing.T) {
		type obj struct{ A int }
		o := &obj{A: 1}
		fn := Tap(func(x *obj) {})
		got := fn(o)
		if got != o {
			t.Error("expected same pointer")
		}
	})
}

func TestTapString(t *testing.T) {
	t.Run("string passthrough", func(t *testing.T) {
		var seen string
		fn := Tap(func(x string) { seen = x })
		got := fn("hello")
		if got != "hello" {
			t.Errorf("got %q, want hello", got)
		}
		if seen != "hello" {
			t.Errorf("seen = %q, want hello", seen)
		}
	})
}
