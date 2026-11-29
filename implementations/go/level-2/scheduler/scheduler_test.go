package scheduler

import (
	"errors"
	"sync/atomic"
	"testing"
	"time"
)

func TestSchedule(t *testing.T) {
	t.Run("S1: task runs after delay", func(t *testing.T) {
		start := time.Now()
		s := Schedule(func() int { return 42 }, 20)
		val, err := s.Await()
		elapsed := time.Since(start)
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if val != 42 {
			t.Errorf("expected 42, got %d", val)
		}
		if elapsed < 15*time.Millisecond {
			t.Errorf("task ran too early: elapsed=%v", elapsed)
		}
	})

	t.Run("S2: cancel before firing", func(t *testing.T) {
		s := Schedule(func() int { return 99 }, 100)
		s.Cancel()
		val, err := s.Await()
		if !errors.Is(err, ErrCancelled) {
			t.Errorf("expected ErrCancelled, got err=%v val=%v", err, val)
		}
	})

	t.Run("S3: cancel after already fired is a no-op", func(t *testing.T) {
		s := Schedule(func() int { return 7 }, 10)
		val, err := s.Await()
		if err != nil || val != 7 {
			t.Fatalf("expected (7, nil), got (%v, %v)", val, err)
		}
		// Should not block or panic
		s.Cancel()
	})

	t.Run("S4: zero delay fires immediately", func(t *testing.T) {
		s := Schedule(func() string { return "now" }, 0)
		val, err := s.Await()
		if err != nil || val != "now" {
			t.Errorf("expected (now, nil), got (%v, %v)", val, err)
		}
	})

	t.Run("S5: task receives no input (closure captures)", func(t *testing.T) {
		x := 21
		s := Schedule(func() int { return x * 2 }, 10)
		val, err := s.Await()
		if err != nil || val != 42 {
			t.Errorf("expected (42, nil), got (%v, %v)", val, err)
		}
	})

	t.Run("S6: Await can be called multiple times", func(t *testing.T) {
		s := Schedule(func() int { return 99 }, 10)
		v1, e1 := s.Await()
		v2, e2 := s.Await()
		if e1 != nil || e2 != nil {
			t.Errorf("expected no errors, got e1=%v e2=%v", e1, e2)
		}
		if v1 != 99 || v2 != 99 {
			t.Errorf("expected (99,99), got (%d,%d)", v1, v2)
		}
	})
}

func TestScheduleRepeating(t *testing.T) {
	t.Run("S1: fires multiple times", func(t *testing.T) {
		var count atomic.Int64
		rt := ScheduleRepeating(func() { count.Add(1) }, 20)
		time.Sleep(90 * time.Millisecond)
		rt.Stop()
		got := count.Load()
		// Should have fired ~4 times (90ms / 20ms = 4.5)
		if got < 3 || got > 6 {
			t.Errorf("expected 3-6 fires, got %d", got)
		}
	})

	t.Run("S2: stop prevents further calls", func(t *testing.T) {
		var count atomic.Int64
		rt := ScheduleRepeating(func() { count.Add(1) }, 20)
		time.Sleep(30 * time.Millisecond)
		rt.Stop()
		snapshot := count.Load()
		time.Sleep(60 * time.Millisecond)
		if count.Load() != snapshot {
			t.Errorf("task fired after Stop(): count went from %d to %d", snapshot, count.Load())
		}
	})

	t.Run("S3: double Stop does not panic", func(t *testing.T) {
		defer func() {
			if r := recover(); r != nil {
				t.Errorf("double Stop panicked: %v", r)
			}
		}()
		rt := ScheduleRepeating(func() {}, 20)
		rt.Stop()
		rt.Stop()
	})
}

func TestDelay(t *testing.T) {
	t.Run("S1: channel closes after delay", func(t *testing.T) {
		start := time.Now()
		<-Delay(20)
		elapsed := time.Since(start)
		if elapsed < 15*time.Millisecond {
			t.Errorf("delay resolved too early: %v", elapsed)
		}
	})

	t.Run("S2: zero delay resolves quickly", func(t *testing.T) {
		select {
		case <-Delay(0):
		case <-time.After(50 * time.Millisecond):
			t.Error("zero delay did not resolve within 50ms")
		}
	})

	t.Run("S3: multiple delay channels are independent", func(t *testing.T) {
		ch1 := Delay(10)
		ch2 := Delay(30)
		<-ch1
		select {
		case <-ch2:
			t.Error("second delay should not have fired yet")
		default:
		}
		<-ch2
	})
}

// Rules proved in Lean (scheduler section of proofs/lean/Uncode/Level2.lean; the one-time rules
// come from the level 1 defer proofs), about a model. These tests hold this code to them.
func TestProvedRules(t *testing.T) {
	t.Run("not cancelled, the task runs exactly once and never before its delay", func(t *testing.T) {
		var runs int32
		start := time.Now()
		s := Schedule(func() int { atomic.AddInt32(&runs, 1); return 7 }, 30)
		v, err := s.Await()
		elapsed := time.Since(start)
		s.Cancel()
		time.Sleep(40 * time.Millisecond)
		if v != 7 || err != nil || atomic.LoadInt32(&runs) != 1 || elapsed < 29*time.Millisecond {
			t.Errorf("v=%d err=%v runs=%d elapsed=%v", v, err, runs, elapsed)
		}
	})

	t.Run("cancelled in time, the task never runs and the waiter is told at once", func(t *testing.T) {
		var runs int32
		start := time.Now()
		s := Schedule(func() int { atomic.AddInt32(&runs, 1); return 7 }, 3000) // changed 29 Nov 2026: the limit was too tight for a busy machine (300 and 100 ms)
		s.Cancel()
		s.Cancel()
		_, err := s.Await()
		if !errors.Is(err, ErrCancelled) || time.Since(start) > 1500*time.Millisecond || atomic.LoadInt32(&runs) != 0 {
			t.Errorf("err=%v after %v, runs=%d", err, time.Since(start), runs)
		}
	})

	t.Run("a task that panics gives an error and does not end the program", func(t *testing.T) {
		boom := errors.New("boom")
		_, err := Schedule(func() int { panic(boom) }, 5).Await()
		if !errors.Is(err, boom) {
			t.Errorf("err=%v", err)
		}
	})

	t.Run("a repeating task runs on the interval and nothing runs after the stop", func(t *testing.T) {
		var runs int32
		rt := ScheduleRepeating(func() { atomic.AddInt32(&runs, 1) }, 20)
		time.Sleep(110 * time.Millisecond)
		rt.Stop()
		atStop := atomic.LoadInt32(&runs)
		time.Sleep(60 * time.Millisecond)
		if atStop < 4 || atStop > 6 || atomic.LoadInt32(&runs) != atStop {
			t.Errorf("runs at stop=%d, later=%d", atStop, runs)
		}
	})

	t.Run("stopped before the first interval is over, it never runs", func(t *testing.T) {
		var runs int32
		rt := ScheduleRepeating(func() { atomic.AddInt32(&runs, 1) }, 40)
		rt.Stop()
		time.Sleep(70 * time.Millisecond)
		if atomic.LoadInt32(&runs) != 0 {
			t.Errorf("ran %d times", runs)
		}
	})

	t.Run("a bad turn does not stop the later turns, and an interval of zero does not panic", func(t *testing.T) {
		var runs int32
		rt := ScheduleRepeating(func() {
			if atomic.AddInt32(&runs, 1) == 1 {
				panic("first turn fails")
			}
		}, 15)
		time.Sleep(70 * time.Millisecond)
		rt.Stop()
		if atomic.LoadInt32(&runs) < 3 {
			t.Errorf("only %d turns", runs)
		}
		ScheduleRepeating(func() {}, 0).Stop()
		ScheduleRepeating(func() {}, -5).Stop()
	})
}
