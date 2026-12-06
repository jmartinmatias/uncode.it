package monitor

import (
	"errors"
	"strings"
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

// Found while writing the monitor's rules (29 Nov 2026, BUGS rows 227-235).
func TestFixed29Nov2026(t *testing.T) {
	hi := ThresholdConfig[int]{Name: "hi", Check: func(x int) bool { return x > 5 }, Severity: Critical}
	lo := ThresholdConfig[int]{Name: "lo", Check: func(x int) bool { return x < 3 }, Severity: Warn}
	t.Run("one alert per breach, and none within the cooldown after a flap", func(t *testing.T) {
		v := 9
		clock := time.Unix(0, 0)
		m := New(func() (int, error) { return v, nil }, Options[int]{Thresholds: []ThresholdConfig[int]{hi}, Cooldown: time.Hour, Now: func() time.Time { return clock }})
		alerts := 0
		m.OnAlert(func(ThresholdConfig[int], int) { alerts++ })
		m.Check()
		clock = clock.Add(time.Minute)
		m.Check() // still breached: no new alert
		v = 1
		m.Check()
		v = 9
		clock = clock.Add(time.Minute)
		m.Check() // breached again within the hour: held back
		if alerts != 1 {
			t.Errorf("expected 1 alert, got %d", alerts)
		}
		clock = clock.Add(2 * time.Hour)
		v = 1
		m.Check()
		v = 9
		m.Check()
		if alerts != 2 {
			t.Errorf("expected a second alert after the cooldown, got %d", alerts)
		}
	})
	t.Run("events come in threshold order", func(t *testing.T) {
		v := 9
		m := New(func() (int, error) { return v, nil }, Options[int]{Thresholds: []ThresholdConfig[int]{hi, lo}})
		var order []string
		m.OnAlert(func(c ThresholdConfig[int], _ int) { order = append(order, "alert "+c.Name) })
		m.OnRecovery(func(c ThresholdConfig[int], _ int) { order = append(order, "recovery "+c.Name) })
		m.Check()
		v = 1
		m.Check()
		if strings.Join(order, ",") != "alert hi,recovery hi,alert lo" {
			t.Errorf("got %v", order)
		}
	})
	t.Run("a failed probe sends no reading event and a panic is a failure", func(t *testing.T) {
		m := New(func() (int, error) { panic("probe") }, Options[int]{})
		readings, errs := 0, 0
		m.OnReading(func(int) { readings++ })
		m.OnError(func(error) { errs++ })
		r := m.Check()
		if !errors.Is(r.Err, ErrPanicked) || readings != 0 || errs != 1 || m.Status() != CriticalStatus {
			t.Errorf("got err %v, %d readings, %d errors, status %v", r.Err, readings, errs, m.Status())
		}
	})
	t.Run("a check that panics is not breached", func(t *testing.T) {
		bad := ThresholdConfig[int]{Name: "bad", Check: func(int) bool { panic("check") }, Severity: Critical}
		m := New(func() (int, error) { return 1, nil }, Options[int]{Thresholds: []ThresholdConfig[int]{bad}})
		m.Check()
		if m.Status() != Healthy {
			t.Errorf("expected healthy, got %v", m.Status())
		}
	})
}

// 6 Dec 2026: a check that panicked counted as not breached, so a breached threshold sent a
// recovery and the status went back to healthy because the check itself had broken.
func TestACheckThatStartsPanickingWhileBreachedLeavesTheThresholdAsItWas(t *testing.T) {
	v := 95
	high := ThresholdConfig[int]{Name: "high", Severity: Critical, Check: func(x int) bool {
		if x < 0 {
			panic("not a reading")
		}
		return x > 90
	}}
	low := ThresholdConfig[int]{Name: "low", Severity: Warn, Check: func(x int) bool { return x < 0 }}
	m := New(func() (int, error) { return v, nil }, Options[int]{Thresholds: []ThresholdConfig[int]{high, low}})
	var seen []string
	m.OnAlert(func(c ThresholdConfig[int], _ int) { seen = append(seen, "alert "+c.Name) })
	m.OnRecovery(func(c ThresholdConfig[int], _ int) { seen = append(seen, "recovery "+c.Name) })
	m.OnError(func(error) { seen = append(seen, "error") })
	m.Check()
	if strings.Join(seen, ",") != "alert high" || m.Status() != CriticalStatus {
		t.Fatalf("first reading: %v, status %v", seen, m.Status())
	}
	v = -1
	m.Check()
	// the error is told, "high" neither recovers nor alerts again, and the next threshold still runs
	if strings.Join(seen, ",") != "alert high,error,alert low" || m.Status() != CriticalStatus {
		t.Fatalf("while the check panics: %v, status %v", seen, m.Status())
	}
	v = 50
	m.Check()
	if strings.Join(seen[3:], ",") != "recovery high,recovery low" || m.Status() != Healthy {
		t.Fatalf("after: %v, status %v", seen, m.Status())
	}
}
