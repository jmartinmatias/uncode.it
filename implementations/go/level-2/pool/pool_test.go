package pool

import (
	"errors"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

func TestPool(t *testing.T) {
	t.Run("S1: acquire returns a resource", func(t *testing.T) {
		p := NewPool(func() int { return 1 }, 3)
		r, err := p.Acquire()
		if err != nil || r != 1 {
			t.Errorf("expected (1, nil), got (%v, %v)", r, err)
		}
	})

	t.Run("S2: Size decrements on acquire", func(t *testing.T) {
		p := NewPool(func() string { return "conn" }, 3)
		if p.Size() != 3 {
			t.Errorf("expected size=3, got %d", p.Size())
		}
		p.Acquire()
		if p.Size() != 2 {
			t.Errorf("expected size=2 after acquire, got %d", p.Size())
		}
	})

	t.Run("S3: release restores resource to pool", func(t *testing.T) {
		p := NewPool(func() int { return 0 }, 1)
		r, _ := p.Acquire()
		if p.Size() != 0 {
			t.Errorf("expected size=0 after acquiring sole resource, got %d", p.Size())
		}
		p.Release(r)
		if p.Size() != 1 {
			t.Errorf("expected size=1 after release, got %d", p.Size())
		}
	})

	t.Run("S4: timeout on exhausted pool", func(t *testing.T) {
		p := NewPool(func() int { return 0 }, 1, 50)
		r, _ := p.Acquire() // take the only resource
		_ = r

		_, err := p.Acquire()
		if !errors.Is(err, ErrAcquireTimeout) {
			t.Errorf("expected ErrAcquireTimeout, got %v", err)
		}
	})

	t.Run("S5: concurrent acquire/release is race-free", func(t *testing.T) {
		p := NewPool(func() int { return 1 }, 3)
		var wg sync.WaitGroup
		var errCount atomic.Int64

		for i := 0; i < 30; i++ {
			wg.Add(1)
			go func() {
				defer wg.Done()
				r, err := p.Acquire()
				if err != nil {
					errCount.Add(1)
					return
				}
				time.Sleep(time.Millisecond)
				p.Release(r)
			}()
		}
		wg.Wait()
		if errCount.Load() != 0 {
			t.Errorf("unexpected errors during concurrent access: %d", errCount.Load())
		}
		if p.Size() != 3 {
			t.Errorf("expected all 3 resources back in pool, got %d", p.Size())
		}
	})

	t.Run("S6: capacity is fixed regardless of acquire/release", func(t *testing.T) {
		p := NewPool(func() string { return "x" }, 5)
		if p.Capacity() != 5 {
			t.Errorf("expected capacity=5, got %d", p.Capacity())
		}
		p.Acquire()
		if p.Capacity() != 5 {
			t.Errorf("capacity should not change after acquire, got %d", p.Capacity())
		}
	})

	t.Run("S7: acquire after release reuses the resource", func(t *testing.T) {
		counter := 0
		p := NewPool(func() int { counter++; return counter }, 1)
		r1, _ := p.Acquire()
		p.Release(r1)
		r2, _ := p.Acquire()
		if r2 != r1 {
			t.Errorf("expected the same resource to be reused: got %d (was %d)", r2, r1)
		}
		if counter != 1 {
			t.Errorf("create should have been called once, was called %d times", counter)
		}
	})

	t.Run("S8a: Release on full pool does not block or panic", func(t *testing.T) {
		p := NewPool(func() int { return 1 }, 2)
		// Pool is already full (2/2). Extra release should be silently dropped.
		done := make(chan struct{})
		go func() {
			p.Release(99) // would block forever without the guard
			close(done)
		}()
		select {
		case <-done:
		case <-time.After(200 * time.Millisecond):
			t.Error("Release blocked on full pool — overfill guard missing")
		}
		if p.Size() != 2 {
			t.Errorf("expected size=2 (capped), got %d", p.Size())
		}
	})

	t.Run("S8: pool without timeout blocks and returns when released", func(t *testing.T) {
		p := NewPool(func() int { return 42 }, 1)
		r, _ := p.Acquire()

		done := make(chan int, 1)
		go func() {
			got, _ := p.Acquire()
			done <- got
		}()

		time.Sleep(20 * time.Millisecond)
		p.Release(r)

		select {
		case got := <-done:
			if got != 42 {
				t.Errorf("expected 42, got %d", got)
			}
		case <-time.After(200 * time.Millisecond):
			t.Error("goroutine did not unblock after release")
		}
	})
}
