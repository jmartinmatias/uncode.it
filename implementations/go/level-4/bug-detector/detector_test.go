package bugdetector

import (
	"context"
	"fmt"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

func TestBugDetectorBasicProbe(t *testing.T) {
	var probeCount int64
	probe := func(ctx context.Context) ProbeResult {
		atomic.AddInt64(&probeCount, 1)
		return ProbeResult{Value: "ok", Timestamp: time.Now()}
	}

	rules := []DetectionRule{
		{
			Name:     "always-ok",
			Check:    func(r ProbeResult) bool { return false },
			Severity: SeverityInfo,
		},
	}

	var mu sync.Mutex
	var alerts []Alert
	alertFn := func(a Alert) {
		mu.Lock()
		alerts = append(alerts, a)
		mu.Unlock()
	}

	bd := New("test-target", probe, rules, alertFn, WithInterval(10*time.Millisecond))
	bd.Start()
	time.Sleep(50 * time.Millisecond)
	bd.Stop()

	if atomic.LoadInt64(&probeCount) == 0 {
		t.Error("expected at least one probe")
	}
	if bd.State() != StateHealthy {
		t.Errorf("expected healthy, got %s", bd.State())
	}
	mu.Lock()
	alertCount := len(alerts)
	mu.Unlock()
	if alertCount > 0 {
		t.Errorf("expected no alerts, got %d", alertCount)
	}
}

func TestBugDetectorAnomalyDetection(t *testing.T) {
	probe := func(ctx context.Context) ProbeResult {
		return ProbeResult{Value: 100, Timestamp: time.Now()}
	}

	rules := []DetectionRule{
		{
			Name: "high-value",
			Check: func(r ProbeResult) bool {
				v, ok := r.Value.(int)
				return ok && v > 50
			},
			Severity: SeverityWarn,
		},
	}

	var mu sync.Mutex
	var alerts []Alert
	alertFn := func(a Alert) {
		mu.Lock()
		alerts = append(alerts, a)
		mu.Unlock()
	}

	bd := New("test", probe, rules, alertFn,
		WithInterval(10*time.Millisecond),
		WithCooldown(0),
	)

	result := bd.Check(context.Background())
	if result.Value != 100 {
		t.Errorf("expected value 100, got %v", result.Value)
	}

	mu.Lock()
	gotAlerts := len(alerts)
	mu.Unlock()
	if gotAlerts != 1 {
		t.Errorf("expected 1 alert, got %d", gotAlerts)
	}
}

func TestBugDetectorConsecutiveRule(t *testing.T) {
	var count int64
	probe := func(ctx context.Context) ProbeResult {
		c := atomic.AddInt64(&count, 1)
		return ProbeResult{Value: c, Timestamp: time.Now()}
	}

	rules := []DetectionRule{
		{
			Name: "consecutive-fail",
			Check: func(r ProbeResult) bool {
				return true // always anomalous
			},
			Severity:    SeverityWarn,
			Consecutive: 3,
		},
	}

	var mu sync.Mutex
	var alerts []Alert
	alertFn := func(a Alert) {
		mu.Lock()
		alerts = append(alerts, a)
		mu.Unlock()
	}

	bd := New("test", probe, rules, alertFn,
		WithInterval(time.Second),
		WithCooldown(0),
	)

	ctx := context.Background()
	// First two probes should not trigger.
	bd.Check(ctx)
	bd.Check(ctx)
	mu.Lock()
	if len(alerts) != 0 {
		t.Errorf("expected 0 alerts after 2 probes, got %d", len(alerts))
	}
	mu.Unlock()

	// Third should trigger.
	bd.Check(ctx)
	mu.Lock()
	if len(alerts) != 1 {
		t.Errorf("expected 1 alert after 3 probes, got %d", len(alerts))
	}
	mu.Unlock()
}

func TestBugDetectorWindowRule(t *testing.T) {
	var count int64
	probe := func(ctx context.Context) ProbeResult {
		c := atomic.AddInt64(&count, 1)
		return ProbeResult{Value: c, Timestamp: time.Now()}
	}

	rules := []DetectionRule{
		{
			Name: "window-fail",
			Check: func(r ProbeResult) bool {
				v := r.Value.(int64)
				return v%2 == 1 // odd values are anomalous
			},
			Severity: SeverityWarn,
			Window:   &WindowConfig{Size: 5, Threshold: 3},
		},
	}

	var mu sync.Mutex
	var alerts []Alert
	alertFn := func(a Alert) {
		mu.Lock()
		alerts = append(alerts, a)
		mu.Unlock()
	}

	bd := New("test", probe, rules, alertFn,
		WithInterval(time.Second),
		WithCooldown(0),
	)

	ctx := context.Background()
	// Probe values: 1(bad), 2(ok), 3(bad), 4(ok), 5(bad) -> 3/5 bad
	for i := 0; i < 5; i++ {
		bd.Check(ctx)
	}

	mu.Lock()
	// Should have triggered on probe 5 when 3/5 threshold met.
	if len(alerts) == 0 {
		t.Error("expected at least 1 alert for window rule")
	}
	mu.Unlock()
}

func TestBugDetectorStateTransitions(t *testing.T) {
	var returnErr bool
	var mu2 sync.Mutex
	probe := func(ctx context.Context) ProbeResult {
		mu2.Lock()
		e := returnErr
		mu2.Unlock()
		if e {
			return ProbeResult{Value: nil, Err: fmt.Errorf("probe failed"), Timestamp: time.Now()}
		}
		return ProbeResult{Value: "ok", Timestamp: time.Now()}
	}

	rules := []DetectionRule{
		{
			Name: "error-check",
			Check: func(r ProbeResult) bool {
				return r.Err != nil
			},
			Severity: SeverityCritical,
		},
	}

	var stateChanges [][2]HealthState
	var mu sync.Mutex

	bd := New("test", probe, rules, func(a Alert) {},
		WithInterval(time.Second),
		WithCooldown(0),
		WithOnStateChange(func(from, to HealthState) {
			mu.Lock()
			stateChanges = append(stateChanges, [2]HealthState{from, to})
			mu.Unlock()
		}),
	)

	ctx := context.Background()

	// Healthy probe.
	bd.Check(ctx)
	if bd.State() != StateHealthy {
		t.Errorf("expected healthy, got %s", bd.State())
	}

	// Error probe -> critical.
	mu2.Lock()
	returnErr = true
	mu2.Unlock()
	bd.Check(ctx)
	if bd.State() != StateCritical {
		t.Errorf("expected critical, got %s", bd.State())
	}

	// Recovery.
	mu2.Lock()
	returnErr = false
	mu2.Unlock()
	// (6 Dec 2026: healthy after three clean readings in a row, the default, where this test took one)
	bd.Check(ctx)
	bd.Check(ctx)
	if bd.State() != StateCritical {
		t.Errorf("expected critical after two clean readings, got %s", bd.State())
	}
	bd.Check(ctx)
	if bd.State() != StateHealthy {
		t.Errorf("expected healthy after recovery, got %s", bd.State())
	}

	mu.Lock()
	if len(stateChanges) < 2 {
		t.Errorf("expected at least 2 state changes, got %d", len(stateChanges))
	}
	mu.Unlock()
}

func TestBugDetectorCircuitBreaker(t *testing.T) {
	probe := func(ctx context.Context) ProbeResult {
		return ProbeResult{Err: fmt.Errorf("always fails"), Timestamp: time.Now()}
	}

	bd := New("test", probe, nil, func(a Alert) {},
		WithInterval(10*time.Millisecond),
		WithCircuitBreaker(3, 100),
		WithCooldown(0),
	)

	ctx := context.Background()
	for i := 0; i < 5; i++ {
		bd.Check(ctx)
	}

	if bd.State() != StateDead {
		t.Errorf("expected dead after circuit breaker, got %s", bd.State())
	}
}

func TestBugDetectorHistory(t *testing.T) {
	probe := func(ctx context.Context) ProbeResult {
		return ProbeResult{Value: "data", Timestamp: time.Now()}
	}

	bd := New("test", probe, nil, func(a Alert) {},
		WithMaxHistory(5),
	)

	ctx := context.Background()
	for i := 0; i < 10; i++ {
		bd.Check(ctx)
	}

	h := bd.History(0)
	if len(h) != 5 {
		t.Errorf("expected 5 history entries, got %d", len(h))
	}

	h2 := bd.History(3)
	if len(h2) != 3 {
		t.Errorf("expected 3 history entries, got %d", len(h2))
	}
}

func TestBugDetectorAddRemoveRule(t *testing.T) {
	probe := func(ctx context.Context) ProbeResult {
		return ProbeResult{Value: 100, Timestamp: time.Now()}
	}

	var mu sync.Mutex
	var alerts []Alert
	alertFn := func(a Alert) {
		mu.Lock()
		alerts = append(alerts, a)
		mu.Unlock()
	}

	bd := New("test", probe, nil, alertFn,
		WithCooldown(0),
	)

	ctx := context.Background()
	bd.Check(ctx)
	mu.Lock()
	if len(alerts) != 0 {
		t.Errorf("expected no alerts, got %d", len(alerts))
	}
	mu.Unlock()

	// Add a rule.
	bd.AddRule(DetectionRule{
		Name:     "high-value",
		Check:    func(r ProbeResult) bool { return true },
		Severity: SeverityWarn,
	})
	bd.Check(ctx)
	mu.Lock()
	if len(alerts) != 1 {
		t.Errorf("expected 1 alert, got %d", len(alerts))
	}
	mu.Unlock()

	// Remove the rule.
	bd.RemoveRule("high-value")
	bd.Check(ctx)
	mu.Lock()
	if len(alerts) != 1 {
		t.Errorf("expected still 1 alert, got %d", len(alerts))
	}
	mu.Unlock()
}

func TestBugDetectorEvents(t *testing.T) {
	probe := func(ctx context.Context) ProbeResult {
		return ProbeResult{Value: "ok", Timestamp: time.Now()}
	}

	rules := []DetectionRule{
		{
			Name:     "always-bad",
			Check:    func(r ProbeResult) bool { return true },
			Severity: SeverityWarn,
		},
	}

	var probeEvents int64
	var alertEvents int64

	bd := New("test", probe, rules, func(a Alert) {},
		WithCooldown(0),
	)

	bd.On("probe", func(_ any) { atomic.AddInt64(&probeEvents, 1) })
	bd.On("alert", func(_ any) { atomic.AddInt64(&alertEvents, 1) })

	bd.Check(context.Background())

	if atomic.LoadInt64(&probeEvents) != 1 {
		t.Errorf("expected 1 probe event, got %d", probeEvents)
	}
	if atomic.LoadInt64(&alertEvents) != 1 {
		t.Errorf("expected 1 alert event, got %d", alertEvents)
	}
}

func TestBugDetectorRecovery(t *testing.T) {
	failing := true
	var mu2 sync.Mutex
	probe := func(ctx context.Context) ProbeResult {
		mu2.Lock()
		f := failing
		mu2.Unlock()
		if f {
			return ProbeResult{Value: "bad", Timestamp: time.Now()}
		}
		return ProbeResult{Value: "ok", Timestamp: time.Now()}
	}

	rules := []DetectionRule{
		{
			Name: "bad-check",
			Check: func(r ProbeResult) bool {
				return r.Value == "bad"
			},
			Severity: SeverityWarn,
		},
	}

	var recoveries int64
	bd := New("test", probe, rules, func(a Alert) {},
		WithCooldown(0),
		WithOnRecovery(func(a Alert) {
			atomic.AddInt64(&recoveries, 1)
		}),
	)

	ctx := context.Background()
	bd.Check(ctx) // fails

	mu2.Lock()
	failing = false
	mu2.Unlock()
	bd.Check(ctx) // recovers

	if atomic.LoadInt64(&recoveries) != 1 {
		t.Errorf("expected 1 recovery, got %d", recoveries)
	}
}

// ─── Found while writing the bug detector's rules (29 Nov 2026) ───

type fake struct {
	t   time.Time
	cur string
	n   int
}

func (f *fake) probe(ctx context.Context) ProbeResult {
	f.n++
	if f.cur == "e" {
		return ProbeResult{Err: fmt.Errorf("down")}
	}
	return ProbeResult{Value: f.cur}
}

func TestDeadWaitsForTheReset(t *testing.T) {
	f := &fake{t: time.UnixMilli(0)}
	d := New("x", f.probe, nil, nil, WithCircuitBreaker(2, 100), WithClock(func() time.Time { return f.t }))
	f.cur = "e"
	d.Check(context.Background())
	d.Check(context.Background())
	if d.State() != StateDead {
		t.Fatalf("state %s", d.State())
	}
	probes := f.n
	f.t, f.cur = time.UnixMilli(50), "ok"
	d.Check(context.Background())
	if f.n != probes || d.State() != StateDead {
		t.Fatalf("probed before the reset: %d probes, state %s", f.n-probes, d.State())
	}
	f.t = time.UnixMilli(101)
	d.Check(context.Background())
	if d.State() != StateHealthy {
		t.Fatalf("state %s after the reset", d.State())
	}
}

func TestAPanickingRuleDoesNotTakeTheDetectorDown(t *testing.T) {
	f := &fake{cur: "ok"}
	rules := []DetectionRule{{Name: "bad", Severity: SeverityWarn, Check: func(ProbeResult) bool { panic("boom") }}}
	d := New("x", f.probe, rules, nil)
	defer func() {
		if r := recover(); r != nil {
			t.Fatalf("the check's panic came out: %v", r)
		}
	}()
	d.Check(context.Background())
	if d.State() != StateHealthy {
		t.Fatalf("state %s", d.State())
	}
}

func TestARecoveredRuleKeepsItsCooldown(t *testing.T) {
	f := &fake{t: time.UnixMilli(0)}
	n := 0
	rules := []DetectionRule{{Name: "r", Severity: SeverityWarn, Check: func(p ProbeResult) bool { return p.Value == "bad" }}}
	d := New("x", f.probe, rules, func(Alert) { n++ }, WithCooldown(100*time.Millisecond), WithClock(func() time.Time { return f.t }))
	for i, v := range []string{"bad", "ok", "bad"} {
		f.t, f.cur = time.UnixMilli(int64(i)), v
		d.Check(context.Background())
	}
	if n != 1 {
		t.Fatalf("%d alerts inside the cooldown", n)
	}
}

// 6 Dec 2026: the default was 1 in Go and Python, and TypeScript's 3 had been brought down to 1;
// the spec says "for N consecutive readings".
func TestThreeCleanReadingsBringTheHealthBackByDefault(t *testing.T) {
	f := &fake{}
	rules := []DetectionRule{{Name: "r", Severity: SeverityCritical, Check: func(p ProbeResult) bool { return p.Value == "bad" }}}
	d := New("x", f.probe, rules, nil, WithCooldown(0))
	got := []string{}
	for _, v := range []string{"bad", "ok", "ok", "bad", "ok", "ok", "ok", "ok"} {
		f.cur = v
		d.Check(context.Background())
		got = append(got, string(d.State()))
	}
	want := "critical,critical,critical,critical,critical,critical,healthy,healthy"
	if strings.Join(got, ",") != want {
		t.Fatalf("states %v", got)
	}
	one := New("x", f.probe, rules, nil, WithRecoveryReadings(1))
	for _, v := range []string{"bad", "ok"} {
		f.cur = v
		one.Check(context.Background())
	}
	if one.State() != StateHealthy {
		t.Fatalf("with one clean reading asked for: %s", one.State())
	}
}

// 6 Dec 2026: a rule whose check panicked counted as "no anomaly": an active rule recovered and the
// health improved because the check itself had broken, and nothing was said.
func TestACheckThatStartsPanickingLeavesItsRuleAsItWas(t *testing.T) {
	f := &fake{}
	rules := []DetectionRule{
		{Name: "hot", Severity: SeverityCritical, Check: func(p ProbeResult) bool {
			if p.Value == "broken" {
				panic("cannot read the value")
			}
			return p.Value == "bad"
		}},
		{Name: "other", Severity: SeverityInfo, Check: func(p ProbeResult) bool { return p.Value == "broken" }},
	}
	var seen, alerts []string
	d := New("x", f.probe, rules, func(a Alert) { alerts = append(alerts, a.Rule) }, WithCooldown(0), WithRecoveryReadings(2))
	d.On("recovery", func(v any) { seen = append(seen, "recovery "+v.(Alert).Rule) })
	d.On("error", func(any) { seen = append(seen, "error") })
	step := func(v string, wantState HealthState, wantSeen, wantAlerts string) {
		t.Helper()
		f.cur = v
		d.Check(context.Background())
		if d.State() != wantState || strings.Join(seen, ",") != wantSeen || strings.Join(alerts, ",") != wantAlerts {
			t.Fatalf("after %q: state %s, seen %v, alerts %v", v, d.State(), seen, alerts)
		}
	}
	step("bad", StateCritical, "", "hot")
	// the error is told; "hot" neither recovers nor alerts again; the rule after it is still checked
	step("broken", StateCritical, "error", "hot,other")
	step("ok", StateCritical, "error,recovery hot,recovery other", "hot,other")
	// not known to be clean: it neither counts towards the recovery nor undoes it
	step("broken", StateCritical, "error,recovery hot,recovery other,error", "hot,other,other")
	step("ok", StateHealthy, "error,recovery hot,recovery other,error,recovery other", "hot,other,other")
	step("broken", StateHealthy, "error,recovery hot,recovery other,error,recovery other,error", "hot,other,other,other")
}
