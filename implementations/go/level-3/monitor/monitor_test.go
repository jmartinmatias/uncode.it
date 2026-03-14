package monitor

import (
	"errors"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

func TestPollingCollectsReadings(t *testing.T) {
	var counter int64
	probe := func() (int64, error) {
		return atomic.AddInt64(&counter, 1), nil
	}

	m := New(probe, Options[int64]{
		Interval:   10 * time.Millisecond,
		WindowSize: 50,
	})

	m.Start()
	time.Sleep(80 * time.Millisecond)
	m.Stop()

	h := m.History(0)
	if len(h) < 3 {
		t.Fatalf("expected at least 3 readings, got %d", len(h))
	}
	// Values should be sequential.
	for i := 1; i < len(h); i++ {
		if h[i].Value <= h[i-1].Value {
			t.Fatalf("readings not monotonically increasing at index %d: %d <= %d", i, h[i].Value, h[i-1].Value)
		}
	}
}

func TestThresholdAlertAndRecovery(t *testing.T) {
	values := []int{50, 95, 95, 40}
	idx := 0
	var mu sync.Mutex

	probe := func() (int, error) {
		mu.Lock()
		defer mu.Unlock()
		v := values[idx]
		if idx < len(values)-1 {
			idx++
		}
		return v, nil
	}

	m := New(probe, Options[int]{
		Interval:   10 * time.Millisecond,
		WindowSize: 20,
		Thresholds: []ThresholdConfig[int]{
			{Name: "high_cpu", Check: func(v int) bool { return v > 90 }, Severity: Critical},
		},
	})

	var alerts []ThresholdConfig[int]
	var recoveries []ThresholdConfig[int]
	var alertMu sync.Mutex

	m.OnAlert(func(threshold ThresholdConfig[int], value int) {
		alertMu.Lock()
		defer alertMu.Unlock()
		alerts = append(alerts, threshold)
	})
	m.OnRecovery(func(threshold ThresholdConfig[int], value int) {
		alertMu.Lock()
		defer alertMu.Unlock()
		recoveries = append(recoveries, threshold)
	})

	m.Start()
	time.Sleep(80 * time.Millisecond)
	m.Stop()

	alertMu.Lock()
	defer alertMu.Unlock()

	if len(alerts) == 0 {
		t.Fatal("expected at least one alert")
	}
	if alerts[0].Name != "high_cpu" {
		t.Fatalf("expected threshold name 'high_cpu', got %q", alerts[0].Name)
	}
	if len(recoveries) == 0 {
		t.Fatal("expected at least one recovery event")
	}
}

func TestStatusReflectsWorstBreach(t *testing.T) {
	probe := func() (int, error) { return 95, nil }

	m := New(probe, Options[int]{
		Interval: 10 * time.Millisecond,
		Thresholds: []ThresholdConfig[int]{
			{Name: "warn_level", Check: func(v int) bool { return v > 80 }, Severity: Warn},
			{Name: "crit_level", Check: func(v int) bool { return v > 90 }, Severity: Critical},
		},
	})

	if m.Status() != Healthy {
		t.Fatal("expected Healthy before start")
	}

	m.Start()
	time.Sleep(30 * time.Millisecond)
	m.Stop()

	if m.Status() != CriticalStatus {
		t.Fatalf("expected CriticalStatus, got %d", m.Status())
	}
}

func TestDegradedStatus(t *testing.T) {
	probe := func() (int, error) { return 85, nil }

	m := New(probe, Options[int]{
		Interval: 10 * time.Millisecond,
		Thresholds: []ThresholdConfig[int]{
			{Name: "warn_level", Check: func(v int) bool { return v > 80 }, Severity: Warn},
			{Name: "crit_level", Check: func(v int) bool { return v > 90 }, Severity: Critical},
		},
	})

	m.Start()
	time.Sleep(30 * time.Millisecond)
	m.Stop()

	if m.Status() != Degraded {
		t.Fatalf("expected Degraded, got %d", m.Status())
	}
}

func TestCooldownSuppressesDuplicateAlerts(t *testing.T) {
	probe := func() (int, error) { return 95, nil }

	m := New(probe, Options[int]{
		Interval: 10 * time.Millisecond,
		Cooldown: 200 * time.Millisecond,
		Thresholds: []ThresholdConfig[int]{
			{Name: "high", Check: func(v int) bool { return v > 90 }, Severity: Warn},
		},
	})

	var alertCount int64
	m.OnAlert(func(threshold ThresholdConfig[int], value int) {
		atomic.AddInt64(&alertCount, 1)
	})

	m.Start()
	time.Sleep(80 * time.Millisecond)
	m.Stop()

	count := atomic.LoadInt64(&alertCount)
	// With 200ms cooldown and ~80ms of polling at 10ms intervals, we should get
	// exactly 1 alert (the first breach).
	if count != 1 {
		t.Fatalf("expected 1 alert (cooldown should suppress duplicates), got %d", count)
	}
}

func TestSlidingWindowHistory(t *testing.T) {
	var counter int64
	probe := func() (int64, error) {
		return atomic.AddInt64(&counter, 1), nil
	}

	m := New(probe, Options[int64]{
		Interval:   5 * time.Millisecond,
		WindowSize: 5,
	})

	m.Start()
	time.Sleep(80 * time.Millisecond)
	m.Stop()

	h := m.History(0)
	if len(h) > 5 {
		t.Fatalf("history should be limited to window size 5, got %d", len(h))
	}
	if len(h) < 5 {
		t.Fatalf("expected 5 readings in window, got %d", len(h))
	}
}

func TestHistoryReturnsLastN(t *testing.T) {
	var counter int64
	probe := func() (int64, error) {
		return atomic.AddInt64(&counter, 1), nil
	}

	m := New(probe, Options[int64]{
		Interval:   5 * time.Millisecond,
		WindowSize: 50,
	})

	m.Start()
	time.Sleep(60 * time.Millisecond)
	m.Stop()

	h3 := m.History(3)
	if len(h3) != 3 {
		t.Fatalf("expected 3 readings, got %d", len(h3))
	}
	all := m.History(0)
	// The 3 returned should be the last 3 of all.
	for i := 0; i < 3; i++ {
		if h3[i].Value != all[len(all)-3+i].Value {
			t.Fatalf("History(3) element %d mismatch", i)
		}
	}
}

func TestProbeErrorEmitsErrorEvent(t *testing.T) {
	probe := func() (int, error) {
		return 0, errors.New("probe failed")
	}

	m := New(probe, Options[int]{
		Interval: 10 * time.Millisecond,
	})

	var errCount int64
	m.OnError(func(err error) {
		atomic.AddInt64(&errCount, 1)
	})

	m.Start()
	time.Sleep(30 * time.Millisecond)
	m.Stop()

	if atomic.LoadInt64(&errCount) == 0 {
		t.Fatal("expected error events")
	}
	if m.Status() != CriticalStatus {
		t.Fatal("expected CriticalStatus on probe error")
	}
}

func TestManualCheck(t *testing.T) {
	probe := func() (int, error) { return 42, nil }

	m := New(probe, Options[int]{
		Interval: time.Hour, // won't tick automatically
	})

	r := m.Check()
	if r.Value != 42 {
		t.Fatalf("expected 42, got %v", r.Value)
	}
	if r.Err != nil {
		t.Fatalf("unexpected error: %v", r.Err)
	}

	h := m.History(0)
	if len(h) != 1 {
		t.Fatalf("expected 1 reading in history, got %d", len(h))
	}
}

func TestStartStopIdempotent(t *testing.T) {
	probe := func() (int, error) { return 1, nil }
	m := New(probe, Options[int]{Interval: 10 * time.Millisecond})

	// Double start should not panic.
	m.Start()
	m.Start()
	time.Sleep(20 * time.Millisecond)
	m.Stop()
	// Double stop should not panic.
	m.Stop()
}

func TestReadingEventEmitted(t *testing.T) {
	probe := func() (int, error) { return 7, nil }
	m := New(probe, Options[int]{Interval: 10 * time.Millisecond})

	var readingCount int64
	m.OnReading(func(value int) {
		if value != 7 {
			return
		}
		atomic.AddInt64(&readingCount, 1)
	})

	m.Start()
	time.Sleep(30 * time.Millisecond)
	m.Stop()

	if atomic.LoadInt64(&readingCount) == 0 {
		t.Fatal("expected reading events")
	}
}

func TestUnsubscribe(t *testing.T) {
	probe := func() (int, error) { return 1, nil }
	m := New(probe, Options[int]{Interval: 10 * time.Millisecond})

	var count int64
	unsub := m.OnReading(func(value int) {
		atomic.AddInt64(&count, 1)
	})

	m.Start()
	time.Sleep(25 * time.Millisecond)
	unsub()
	countAtUnsub := atomic.LoadInt64(&count)
	time.Sleep(25 * time.Millisecond)
	m.Stop()

	countAfter := atomic.LoadInt64(&count)
	// After unsubscribe, count should not have changed (or very minimally due to race).
	if countAfter > countAtUnsub+1 {
		t.Fatalf("expected no new events after unsubscribe, before=%d after=%d", countAtUnsub, countAfter)
	}
}

func TestConcurrentSafety(t *testing.T) {
	probe := func() (int, error) { return 1, nil }
	m := New(probe, Options[int]{
		Interval: 5 * time.Millisecond,
		Thresholds: []ThresholdConfig[int]{
			{Name: "always", Check: func(v int) bool { return true }, Severity: Info},
		},
	})

	m.Start()

	var wg sync.WaitGroup
	for i := 0; i < 10; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for j := 0; j < 10; j++ {
				m.Status()
				m.History(3)
				m.Check()
			}
		}()
	}
	wg.Wait()
	m.Stop()
}
