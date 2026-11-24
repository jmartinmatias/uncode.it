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

// Rules proved in Lean (pool section of proofs/lean/Uncode/Level2.lean), about a model.
// These tests hold this code to them.
func TestProvedRules(t *testing.T) {
	newPool := func(size, timeoutMs int) (*Pool[*int], *int) {
		made := 0
		return NewPool(func() *int { made++; v := made; return &v }, size, timeoutMs), &made
	}

	t.Run("never more resources than the size, however many ask at once", func(t *testing.T) {
		p, made := newPool(2, 40)
		var granted, timedOut int32
		var wg sync.WaitGroup
		for i := 0; i < 6; i++ {
			wg.Add(1)
			go func() {
				defer wg.Done()
				if _, err := p.Acquire(); err == nil {
					atomic.AddInt32(&granted, 1)
				} else if errors.Is(err, ErrAcquireTimeout) {
					atomic.AddInt32(&timedOut, 1)
				}
			}()
		}
		wg.Wait()
		if *made != 2 || granted != 2 || timedOut != 4 {
			t.Errorf("made=%d granted=%d timedOut=%d", *made, granted, timedOut)
		}
	})

	t.Run("an idle resource is reused; a full pool waits and is served by the next release", func(t *testing.T) {
		p, made := newPool(1, 1000)
		a, _ := p.Acquire()
		served := make(chan *int, 1)
		go func() { r, _ := p.Acquire(); served <- r }()
		select {
		case <-served:
			t.Fatal("served while the pool was full")
		case <-time.After(20 * time.Millisecond):
		}
		p.Release(a)
		if r := <-served; r != a || *made != 1 {
			t.Errorf("got another resource, or one was made: made=%d", *made)
		}
	})

	t.Run("giving back twice, or giving back a stranger, cannot grow the pool or share a resource", func(t *testing.T) {
		// Until 24 Nov 2026: Release(a) twice put a in the pool twice. Two holders then got
		// the same resource and b was lost.
		p, _ := newPool(2, 30)
		a, _ := p.Acquire()
		b, _ := p.Acquire()
		p.Release(a)
		p.Release(a)
		stranger := 99
		p.Release(&stranger)
		if p.Size() != 1 {
			t.Fatalf("pool holds %d idle resources, want 1", p.Size())
		}
		x, _ := p.Acquire()
		if x != a {
			t.Error("did not get a back")
		}
		if _, err := p.Acquire(); !errors.Is(err, ErrAcquireTimeout) {
			t.Error("a third resource appeared")
		}
		p.Release(b)
		p.Release(x)
		if p.Size() != 2 {
			t.Errorf("after giving both back the pool holds %d", p.Size())
		}
	})

	t.Run("a release when nothing is out changes nothing", func(t *testing.T) {
		p, _ := newPool(1, 10)
		stranger := 7
		p.Release(&stranger)
		if p.Size() != 1 {
			t.Errorf("size %d", p.Size())
		}
	})

	t.Run("resources of a kind that cannot be compared are still limited by count", func(t *testing.T) {
		p := NewPool(func() []int { return []int{1} }, 1, 10)
		r, _ := p.Acquire()
		p.Release(r)
		p.Release(r)
		if p.Size() != 1 {
			t.Errorf("size %d", p.Size())
		}
	})
}
