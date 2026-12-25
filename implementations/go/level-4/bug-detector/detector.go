// Package bugdetector provides anomaly detection with goroutine probes, a rules
// engine, and a health state machine. It observes a target at regular intervals,
// evaluates probe results against detection rules, and fires alerts when anomalies
// are detected. It composes L3 primitives: monitor (observation loop) and
// state-machine (health states).
//
// DEVIATION: The L3 monitor uses typed callbacks (OnAlert, OnRecovery) rather than
// channels. The bug detector uses Go-native channels for its event system alongside
// typed callback registration, which is more idiomatic for concurrent Go programs.
// The L3 monitor's threshold system maps directly to the detection rules engine.
package bugdetector

import (
	"context"
	"errors"
	"fmt"
	"math"
	"sync"
	"time"

	statemachine "github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine"
)

// HealthState describes the health of the monitored target.
type HealthState string

const (
	StateHealthy  HealthState = "healthy"
	StateDegraded HealthState = "degraded"
	StateCritical HealthState = "critical"
	StateDead     HealthState = "dead"
)

// HealthEvent drives state transitions.
type HealthEvent string

const (
	EventWarn     HealthEvent = "warn"
	EventCritical HealthEvent = "critical"
	EventRecover  HealthEvent = "recover"
	EventDie      HealthEvent = "die"
	EventRevive   HealthEvent = "revive"
)

// Severity classifies a detection rule's importance.
type Severity string

const (
	SeverityInfo     Severity = "info"
	SeverityWarn     Severity = "warn"
	SeverityCritical Severity = "critical"
)

// ProbeResult is the output of a single probe execution.
type ProbeResult struct {
	Value      any
	ResponseMs int64
	Err        error
	Timestamp  time.Time
	Metadata   map[string]any
}

// DetectionRule defines an anomaly detection condition.
type DetectionRule struct {
	Name        string
	Check       func(ProbeResult) bool // true = anomaly detected
	Severity    Severity
	Consecutive int // require N consecutive failures (default 1)
	Window      *WindowConfig
}

// WindowConfig configures window-based rule evaluation.
type WindowConfig struct {
	Size      int // window size
	Threshold int // number of failures required in window
}

// Alert describes a detected anomaly.
type Alert struct {
	Rule      string
	Severity  Severity
	Reading   ProbeResult
	History   []ProbeResult
	Timestamp time.Time
	Process   string
	State     HealthState
	Message   string
}

// Option configures a BugDetector.
type Option func(*BugDetector)

// WithInterval sets the probe interval.
func WithInterval(d time.Duration) Option {
	return func(b *BugDetector) { b.interval = d }
}

// WithCooldown sets the alert cooldown period.
func WithCooldown(d time.Duration) Option {
	return func(b *BugDetector) { b.cooldown = d }
}

// WithMaxHistory sets the maximum number of readings to keep.
func WithMaxHistory(n int) Option {
	return func(b *BugDetector) { b.maxHistory = n }
}

// WithCircuitBreaker sets the circuit breaker configuration.
func WithCircuitBreaker(threshold int, resetMs int) Option {
	return func(b *BugDetector) {
		b.cbThreshold = threshold
		b.cbResetMs = resetMs
	}
}

// WithOnStateChange sets the state change callback.
func WithOnStateChange(fn func(from, to HealthState)) Option {
	return func(b *BugDetector) { b.onStateChange = fn }
}

// WithClock sets the clock (added 29 Nov 2026): the cooldown and the circuit's reset are measured by it.
func WithClock(now func() time.Time) Option {
	return func(b *BugDetector) { b.now = now }
}

// WithRecoveryReadings sets how many clean readings in a row bring the health back to healthy
// (added 29 Nov 2026 with a default of 1; the default is 3 since 6 Dec 2026, in all three
// languages: the spec says "for N consecutive readings", and one clean reading after a breach is
// not yet a recovery).
func WithRecoveryReadings(n int) Option {
	return func(b *BugDetector) { b.recoveryReadings = n }
}

// ErrCircuitOpen is the error of a check made while the circuit is open and its reset has not passed:
// nothing was probed.
var ErrCircuitOpen = errors.New("circuit open")

// WithOnRecovery sets the recovery callback.
func WithOnRecovery(fn func(Alert)) Option {
	return func(b *BugDetector) { b.onRecovery = fn }
}

// BugDetector observes a target and detects anomalies.
type BugDetector struct {
	mu sync.RWMutex

	probeFn func(context.Context) ProbeResult
	alertFn func(Alert)
	rules   []DetectionRule
	target  string

	interval    time.Duration
	cooldown    time.Duration
	maxHistory  int
	cbThreshold int
	cbResetMs   int

	onStateChange func(from, to HealthState)
	onRecovery    func(Alert)

	// state
	history        []ProbeResult
	consecutiveMap map[string]int    // rule name -> consecutive anomaly count
	windowMap      map[string][]bool // rule name -> window of results
	lastAlertTime  map[string]time.Time
	active         map[string]bool // rules whose condition is met
	cbFailures     int             // consecutive probe failures for circuit breaker
	cbOpen         bool
	cbReopenAt     time.Time
	cbTrying       bool // the trial's probe is out: let through the open circuit and not landed yet
	clean          int  // readings in a row with no warning or critical rule active

	now              func() time.Time
	recoveryReadings int

	// L3 state machine
	sm *statemachine.Machine[HealthState, HealthEvent, struct{}]

	// lifecycle
	ctx    context.Context
	cancel context.CancelFunc
	wg     sync.WaitGroup

	// event system
	eventMu        sync.RWMutex
	listeners      map[string][]listenerEntry
	nextListenerID int
}

type listenerEntry struct {
	id int
	fn func(any)
}

// New creates a BugDetector that monitors the target using probeFn.
func New(target string, probeFn func(context.Context) ProbeResult, rules []DetectionRule, alertFn func(Alert), opts ...Option) *BugDetector {
	b := &BugDetector{
		probeFn:          probeFn,
		alertFn:          alertFn,
		rules:            rules,
		target:           target,
		interval:         5 * time.Second,
		cooldown:         60 * time.Second,
		maxHistory:       100,
		cbThreshold:      10,
		cbResetMs:        300000,
		consecutiveMap:   make(map[string]int),
		windowMap:        make(map[string][]bool),
		lastAlertTime:    make(map[string]time.Time),
		active:           make(map[string]bool),
		now:              time.Now,
		recoveryReadings: 3,
		listeners:        make(map[string][]listenerEntry),
	}
	for _, o := range opts {
		o(b)
	}

	// Initialize L3 state machine for health tracking.
	b.sm = statemachine.New(statemachine.Config[HealthState, HealthEvent, struct{}]{
		Initial: StateHealthy,
		States: map[HealthState]statemachine.StateConfig[HealthState, HealthEvent, struct{}]{
			StateHealthy: {
				On: map[HealthEvent]statemachine.Transition[HealthState, HealthEvent, struct{}]{
					EventWarn:     {Target: StateDegraded},
					EventCritical: {Target: StateCritical},
					EventDie:      {Target: StateDead},
				},
			},
			StateDegraded: {
				On: map[HealthEvent]statemachine.Transition[HealthState, HealthEvent, struct{}]{
					EventCritical: {Target: StateCritical},
					EventRecover:  {Target: StateHealthy},
					EventDie:      {Target: StateDead},
				},
			},
			StateCritical: {
				On: map[HealthEvent]statemachine.Transition[HealthState, HealthEvent, struct{}]{
					EventRecover: {Target: StateHealthy},
					EventWarn:    {Target: StateDegraded},
					EventDie:     {Target: StateDead},
				},
			},
			StateDead: {
				On: map[HealthEvent]statemachine.Transition[HealthState, HealthEvent, struct{}]{
					EventRevive: {Target: StateHealthy},
				},
			},
		},
	})

	return b
}

// Start begins the observation loop.
func (b *BugDetector) Start() {
	b.mu.Lock()
	if b.ctx != nil {
		b.mu.Unlock()
		return
	}
	b.ctx, b.cancel = context.WithCancel(context.Background())
	b.mu.Unlock()

	b.wg.Add(1)
	go b.loop()
}

// Stop halts the observation loop.
func (b *BugDetector) Stop() {
	b.mu.Lock()
	if b.cancel != nil {
		b.cancel()
	}
	b.mu.Unlock()
	b.wg.Wait()
	b.mu.Lock()
	b.ctx = nil
	b.cancel = nil
	b.mu.Unlock()
}

// Check performs a single manual probe.
// Check probes once, by the same rules as the loop.
func (b *BugDetector) Check(ctx context.Context) ProbeResult {
	return b.step(ctx)
}

// State returns the current health state.
func (b *BugDetector) State() HealthState {
	return b.sm.State()
}

// History returns the last n readings.
func (b *BugDetector) History(n int) []ProbeResult {
	b.mu.RLock()
	defer b.mu.RUnlock()

	h := b.history
	if n <= 0 || n > len(h) {
		n = len(h)
	}
	out := make([]ProbeResult, n)
	copy(out, h[len(h)-n:])
	return out
}

// AddRule adds a detection rule at runtime.
func (b *BugDetector) AddRule(rule DetectionRule) {
	b.mu.Lock()
	defer b.mu.Unlock()
	b.rules = append(b.rules, rule)
}

// RemoveRule removes a detection rule by name.
func (b *BugDetector) RemoveRule(name string) {
	b.mu.Lock()
	defer b.mu.Unlock()
	for i, r := range b.rules {
		if r.Name == name {
			b.rules = append(b.rules[:i], b.rules[i+1:]...)
			delete(b.consecutiveMap, name)
			delete(b.windowMap, name)
			delete(b.lastAlertTime, name)
			delete(b.active, name)
			return
		}
	}
}

// On registers an event listener. Returns unsubscribe function.
// Events: "probe", "anomaly", "alert", "recovery", "stateChange", "circuitOpen", "error"
func (b *BugDetector) On(event string, fn func(any)) func() {
	b.eventMu.Lock()
	id := b.nextListenerID
	b.nextListenerID++
	b.listeners[event] = append(b.listeners[event], listenerEntry{id: id, fn: fn})
	b.eventMu.Unlock()
	return func() {
		b.eventMu.Lock()
		defer b.eventMu.Unlock()
		ls := b.listeners[event]
		for i, entry := range ls {
			if entry.id == id {
				b.listeners[event] = append(ls[:i], ls[i+1:]...)
				break
			}
		}
	}
}

func (b *BugDetector) emit(event string, data any) {
	b.eventMu.RLock()
	entries := make([]listenerEntry, len(b.listeners[event]))
	copy(entries, b.listeners[event])
	b.eventMu.RUnlock()
	for _, entry := range entries {
		func() {
			defer func() { recover() }()
			entry.fn(data)
		}()
	}
}

func (b *BugDetector) loop() {
	defer b.wg.Done()

	// Immediate first check.
	b.tick()

	ticker := time.NewTicker(b.interval)
	defer ticker.Stop()

	for {
		select {
		case <-b.ctx.Done():
			return
		case <-ticker.C:
			b.tick()
		}
	}
}

func (b *BugDetector) tick() {
	b.mu.RLock()
	ctx := b.ctx
	b.mu.RUnlock()
	if ctx == nil {
		return
	}
	b.step(ctx)
}

// step is one probe by the rules of the circuit. Until 29 Nov 2026 a dead detector probed on
// every tick (the reset was never waited for), a check made by hand ignored the circuit, and the
// time was the real clock only.
//
// On an open circuit the first check to come once the reset has passed is the trial, and there is
// one: while its probe is out, every other check, from the loop or made by hand, probes nothing
// and gets ErrCircuitOpen. (7 Dec 2026: the circuit was read, the lock let go and then the probe
// made, so every check that came while the trial was out probed too: a dead target got two probes
// or more and each outcome moved the circuit.) A result that lands on an open circuit and is not
// the trial's (its probe was started before the circuit opened) is kept in the history and
// changes nothing else. (It was handled as on a closed circuit: a failure opened the circuit again
// and moved the wait, a clean reading made the health healthy with the circuit still open.)
// Lean: bAsk, bLand, bd_no_second_trial, bd_late_result_changes_nothing.
func (b *BugDetector) step(ctx context.Context) ProbeResult {
	t := b.now()
	reset := millis(b.cbResetMs)

	// the check asks to probe
	b.mu.Lock()
	trial := false
	if b.cbOpen {
		if b.cbTrying || t.Before(b.cbReopenAt) {
			b.mu.Unlock()
			return ProbeResult{Err: ErrCircuitOpen, Timestamp: t}
		}
		b.cbTrying, trial = true, true
	}
	b.mu.Unlock()

	result := b.safeProbe(ctx)
	b.keep(result)

	// its result lands: what it means is decided in one go
	const (
		late = iota
		retry
		revived
		opened
		reading
	)
	b.mu.Lock()
	var what int
	switch {
	case b.cbOpen && !trial:
		what = late
	case b.cbOpen && result.Err != nil:
		b.cbTrying, b.cbReopenAt = false, t.Add(reset)
		what = retry
	case b.cbOpen:
		b.cbTrying, b.cbOpen, b.cbFailures, b.clean = false, false, 0, 0
		what = revived
	default:
		if result.Err != nil {
			b.cbFailures++
		} else {
			b.cbFailures = 0
		}
		what = reading
		if b.cbFailures >= b.cbThreshold {
			b.cbOpen, b.cbReopenAt = true, t.Add(reset)
			what = opened
		}
	}
	b.mu.Unlock()

	switch what {
	case revived:
		b.setState(StateHealthy)
		b.evaluate(result, t)
	case opened:
		b.emit("circuitOpen", nil)
		b.setState(StateDead)
	case reading:
		b.evaluate(result, t)
	}
	return result
}

func (b *BugDetector) keep(result ProbeResult) {
	b.mu.Lock()
	b.history = append(b.history, result)
	if len(b.history) > b.maxHistory {
		b.history = b.history[1:]
	}
	b.mu.Unlock()
	b.emit("probe", result)
}

var healthEvents = map[[2]HealthState]HealthEvent{
	{StateHealthy, StateDegraded}: EventWarn, {StateHealthy, StateCritical}: EventCritical,
	{StateDegraded, StateCritical}: EventCritical, {StateDegraded, StateHealthy}: EventRecover,
	{StateCritical, StateDegraded}: EventWarn, {StateCritical, StateHealthy}: EventRecover,
	{StateDead, StateHealthy}: EventRevive,
}

func (b *BugDetector) setState(to HealthState) {
	from := b.sm.State()
	if from == to {
		return
	}
	ev, ok := healthEvents[[2]HealthState{from, to}]
	if to == StateDead {
		ev, ok = EventDie, true
	}
	if !ok {
		return
	}
	b.sm.Send(ev)
	if b.sm.State() != from {
		b.emit("stateChange", [2]HealthState{from, to})
		if b.onStateChange != nil {
			b.onStateChange(from, to)
		}
	}
}

// safeCheck runs a rule's check. One that panics says nothing about the reading: ok is false and
// err says what happened, and the caller leaves the rule exactly as it was. (Until 29 Nov 2026 the
// panic took the detector down; until 6 Dec 2026 it counted as "no anomaly", so an active rule
// recovered and the health improved because the check itself had broken.)
func safeCheck(rule DetectionRule, result ProbeResult) (anomaly, ok bool, err error) {
	defer func() {
		if p := recover(); p != nil {
			anomaly, ok, err = false, false, fmt.Errorf("bug-detector: the check of rule %q panicked: %v", rule.Name, p)
		}
	}()
	return rule.Check(result), true, nil
}

// evaluate runs every rule on one reading, then sets the health: the rules proved in Lean
// (Level4.lean). Until 29 Nov 2026 a rule's cooldown was forgotten when it recovered, so a
// flapping rule alerted on every return; and an info rule could count towards the health.
func (b *BugDetector) evaluate(result ProbeResult, t time.Time) {
	b.mu.Lock()
	historyCopy := make([]ProbeResult, len(b.history))
	copy(historyCopy, b.history)
	var alerts, recoveries []DetectionRule
	var failed []error
	unknown := false // a warning or critical rule could not be checked on this reading
	for _, rule := range b.rules {
		anomaly, ok, err := safeCheck(rule, result)
		if !ok { // the rule stays as it was: active or not, its streak, its window, its cooldown
			unknown = unknown || rule.Severity == SeverityCritical || rule.Severity == SeverityWarn
			failed = append(failed, err)
			continue
		}
		if anomaly {
			b.consecutiveMap[rule.Name]++
		} else {
			b.consecutiveMap[rule.Name] = 0
		}
		var triggered bool
		if rule.Window != nil {
			window := append(b.windowMap[rule.Name], anomaly)
			if len(window) > rule.Window.Size {
				window = window[len(window)-rule.Window.Size:]
			}
			b.windowMap[rule.Name] = window
			count := 0
			for _, v := range window {
				if v {
					count++
				}
			}
			triggered = count >= rule.Window.Threshold
		} else if rule.Consecutive > 1 {
			triggered = anomaly && b.consecutiveMap[rule.Name] >= rule.Consecutive
		} else {
			triggered = anomaly
		}
		was := b.active[rule.Name]
		b.active[rule.Name] = triggered
		if triggered {
			last, ok := b.lastAlertTime[rule.Name]
			if !ok || !t.Before(last.Add(b.cooldown)) {
				b.lastAlertTime[rule.Name] = t
				alerts = append(alerts, rule)
			}
		} else if was {
			recoveries = append(recoveries, rule)
		}
	}
	critical, warn := false, false
	for _, rule := range b.rules {
		if b.active[rule.Name] {
			critical = critical || rule.Severity == SeverityCritical
			warn = warn || rule.Severity == SeverityWarn
		}
	}
	// A reading on which a warning or critical rule could not be checked is not known to be clean:
	// it does not count towards the recovery, and does not undo the count either.
	if critical || warn {
		b.clean = 0
	} else if !unknown {
		b.clean++
	}
	clean := b.clean
	b.mu.Unlock()
	for _, err := range failed {
		b.emit("error", err)
	}

	switch {
	case critical:
		b.setState(StateCritical)
	case warn:
		b.setState(StateDegraded)
	case clean >= b.recoveryReadings:
		b.setState(StateHealthy)
	}
	state := b.sm.State()

	for _, rule := range alerts {
		alert := Alert{Rule: rule.Name, Severity: rule.Severity, Reading: result, History: historyCopy, Timestamp: t,
			Process: b.target, State: state, Message: fmt.Sprintf("Rule %q triggered: %s severity", rule.Name, rule.Severity)}
		b.emit("anomaly", alert)
		b.emit("alert", alert)
		if b.alertFn != nil {
			func() {
				defer func() { recover() }()
				b.alertFn(alert)
			}()
		}
	}
	for _, rule := range recoveries {
		recovery := Alert{Rule: rule.Name, Severity: rule.Severity, Reading: result, Timestamp: t,
			Process: b.target, State: state, Message: fmt.Sprintf("Rule %q recovered", rule.Name)}
		b.emit("recovery", recovery)
		if b.onRecovery != nil {
			func() {
				defer func() { recover() }()
				b.onRecovery(recovery)
			}()
		}
	}
}

func (b *BugDetector) safeProbe(ctx context.Context) ProbeResult {
	// Wrap probe in timeout (2x interval).
	probeCtx, cancel := context.WithTimeout(ctx, b.interval*2)
	defer cancel()

	start := time.Now()

	resultCh := make(chan ProbeResult, 1)
	go func() {
		defer func() {
			if r := recover(); r != nil {
				resultCh <- ProbeResult{
					Err:        fmt.Errorf("probe panic: %v", r),
					ResponseMs: time.Since(start).Milliseconds(),
					Timestamp:  time.Now(),
				}
			}
		}()
		res := b.probeFn(probeCtx)
		res.ResponseMs = time.Since(start).Milliseconds()
		if res.Timestamp.IsZero() {
			res.Timestamp = time.Now()
		}
		resultCh <- res
	}()

	select {
	case result := <-resultCh:
		return result
	case <-probeCtx.Done():
		return ProbeResult{
			Err:        fmt.Errorf("probe timeout"),
			ResponseMs: time.Since(start).Milliseconds(),
			Timestamp:  time.Now(),
		}
	}
}

// millis turns ms into a duration. Above about 292 years the multiplication wraps round to a
// negative one, and the circuit never stayed open. Such a wait is as long as a duration can be.
func millis(ms int) time.Duration {
	if int64(ms) > int64(math.MaxInt64/time.Millisecond) {
		return time.Duration(math.MaxInt64)
	}
	return time.Duration(ms) * time.Millisecond
}
