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
