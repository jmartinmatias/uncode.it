package emitter

import (
	"sync/atomic"
	"testing"
)

func TestEmitter(t *testing.T) {
	t.Run("S1: on + emit delivers data", func(t *testing.T) {
		e := NewEmitter()
		var v any
		e.On("click", func(data any) { v = data })
		e.Emit("click", 42)
		if v != 42 {
			t.Errorf("expected 42, got %v", v)
		}
	})

	t.Run("S2: multiple handlers all receive data", func(t *testing.T) {
		e := NewEmitter()
		var a, b []any
		e.On("x", func(data any) { a = append(a, data) })
		e.On("x", func(data any) { b = append(b, data) })
		e.Emit("x", 1)
		if len(a) != 1 || a[0] != 1 {
			t.Errorf("a: expected [1], got %v", a)
		}
		if len(b) != 1 || b[0] != 1 {
			t.Errorf("b: expected [1], got %v", b)
		}
	})

	t.Run("S3: unsubscribe stops delivery", func(t *testing.T) {
		e := NewEmitter()
		var count int
		unsub := e.On("x", func(_ any) { count++ })
		e.Emit("x", nil)
		unsub()
		e.Emit("x", nil)
		if count != 1 {
			t.Errorf("expected count=1, got %d", count)
		}
	})

	t.Run("S4: once fires exactly once", func(t *testing.T) {
		e := NewEmitter()
		var count int
		e.Once("x", func(_ any) { count++ })
		e.Emit("x", nil)
		e.Emit("x", nil)
		if count != 1 {
			t.Errorf("expected count=1, got %d", count)
		}
	})

	t.Run("S5: Off with function removes handler", func(t *testing.T) {
		e := NewEmitter()
		var count int
		fn := HandlerFunc(func(_ any) { count++ })
		e.On("x", fn)
		e.Off("x", fn)
		e.Emit("x", nil)
		if count != 0 {
			t.Errorf("expected count=0, got %d", count)
		}
	})

	t.Run("S6: Off without handler removes all", func(t *testing.T) {
		e := NewEmitter()
		var count int
		e.On("x", func(_ any) { count++ })
		e.On("x", func(_ any) { count++ })
		e.Off("x")
		e.Emit("x", nil)
		if count != 0 {
			t.Errorf("expected count=0, got %d", count)
		}
	})

	t.Run("S7: emit with no handlers does not panic", func(t *testing.T) {
		defer func() {
			if r := recover(); r != nil {
				t.Errorf("unexpected panic: %v", r)
			}
		}()
		e := NewEmitter()
		e.Emit("nonexistent", 42)
	})

	t.Run("S8: handler panic does not stop other handlers", func(t *testing.T) {
		e := NewEmitter()
		var ran bool
		e.On("x", func(_ any) { panic("boom") })
		e.On("x", func(_ any) { ran = true })
		e.Emit("x", nil)
		if !ran {
			t.Error("second handler should still run after first panics")
		}
	})

	t.Run("S9: wildcard handler receives all events", func(t *testing.T) {
		e := NewEmitter()
		var log []string
		e.On("*", func(data any) {
			pair := data.([]any)
			log = append(log, pair[0].(string))
		})
		e.Emit("a", 1)
		e.Emit("b", 2)
		if len(log) != 2 || log[0] != "a" || log[1] != "b" {
			t.Errorf("expected [a b], got %v", log)
		}
	})

	t.Run("S10: registration order preserved", func(t *testing.T) {
		e := NewEmitter()
		var order []int
		e.On("x", func(_ any) { order = append(order, 1) })
		e.On("x", func(_ any) { order = append(order, 2) })
		e.Emit("x", nil)
		if len(order) != 2 || order[0] != 1 || order[1] != 2 {
			t.Errorf("expected [1 2], got %v", order)
		}
	})

	t.Run("S11: Listeners returns handler snapshot", func(t *testing.T) {
		e := NewEmitter()
		e.On("x", func(_ any) {})
		ls := e.Listeners("x")
		if len(ls) != 1 {
			t.Errorf("expected 1 listener, got %d", len(ls))
		}
	})

	t.Run("S12: Clear removes all handlers", func(t *testing.T) {
		e := NewEmitter()
		e.On("x", func(_ any) {})
		e.On("y", func(_ any) {})
		e.Clear()
		if len(e.Listeners("x")) != 0 || len(e.Listeners("y")) != 0 {
			t.Error("expected no listeners after Clear")
		}
	})

	t.Run("Concurrent emit is safe", func(t *testing.T) {
		e := NewEmitter()
		var count atomic.Int64
		e.On("x", func(_ any) { count.Add(1) })
		done := make(chan struct{})
		for i := 0; i < 50; i++ {
			go func() {
				e.Emit("x", nil)
				done <- struct{}{}
			}()
		}
		for i := 0; i < 50; i++ {
			<-done
		}
		if count.Load() != 50 {
			t.Errorf("expected 50 calls, got %d", count.Load())
		}
	})
}
