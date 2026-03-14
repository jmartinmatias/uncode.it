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
	"fmt"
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

// WithOnRecovery sets the recovery callback.
func WithOnRecovery(fn func(Alert)) Option {
	return func(b *BugDetector) { b.onRecovery = fn }
}

// BugDetector observes a target and detects anomalies.
type BugDetector struct {
	mu sync.RWMutex

	probeFn  func(context.Context) ProbeResult
	alertFn  func(Alert)
	rules    []DetectionRule
	target   string

	interval    time.Duration
	cooldown    time.Duration
	maxHistory  int
	cbThreshold int
	cbResetMs   int

	onStateChange func(from, to HealthState)
	onRecovery    func(Alert)

	// state
	history        []ProbeResult
	consecutiveMap map[string]int   // rule name -> consecutive anomaly count
	windowMap      map[string][]bool // rule name -> window of results
	lastAlertTime  map[string]time.Time
	activeAlerts   map[string]*Alert // rules currently in alert state
	cbFailures     int              // consecutive probe failures for circuit breaker

	// L3 state machine
	sm *statemachine.Machine[HealthState, HealthEvent, struct{}]

	// lifecycle
	ctx    context.Context
	cancel context.CancelFunc
	wg     sync.WaitGroup

	// event system
	eventMu   sync.RWMutex
	listeners map[string][]listenerEntry
	nextListenerID int
}

type listenerEntry struct {
	id int
	fn func(any)
}

// New creates a BugDetector that monitors the target using probeFn.
func New(target string, probeFn func(context.Context) ProbeResult, rules []DetectionRule, alertFn func(Alert), opts ...Option) *BugDetector {
	b := &BugDetector{
		probeFn:        probeFn,
		alertFn:        alertFn,
		rules:          rules,
		target:         target,
		interval:       5 * time.Second,
		cooldown:       60 * time.Second,
		maxHistory:     100,
		cbThreshold:    10,
		cbResetMs:      300000,
		consecutiveMap: make(map[string]int),
		windowMap:      make(map[string][]bool),
		lastAlertTime:  make(map[string]time.Time),
		activeAlerts:   make(map[string]*Alert),
		listeners:      make(map[string][]listenerEntry),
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
func (b *BugDetector) Check(ctx context.Context) ProbeResult {
	result := b.safeProbe(ctx)
	b.processResult(result)
	return result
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
			delete(b.activeAlerts, name)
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

	// Check if dead (circuit breaker open).
	if b.sm.State() == StateDead {
		// Try half-open probe.
		result := b.safeProbe(ctx)
		if result.Err == nil {
			b.sm.Send(EventRevive)
			b.mu.Lock()
			b.cbFailures = 0
			b.mu.Unlock()
			b.processResult(result)
		}
		return
	}

	result := b.safeProbe(ctx)
	b.processResult(result)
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

func (b *BugDetector) processResult(result ProbeResult) {
	b.mu.Lock()

	// Store in history.
	b.history = append(b.history, result)
	if len(b.history) > b.maxHistory {
		b.history = b.history[1:]
	}

	// Track circuit breaker failures.
	if result.Err != nil {
		b.cbFailures++
		if b.cbFailures >= b.cbThreshold {
			b.mu.Unlock()
			oldState := b.sm.State()
			b.sm.Send(EventDie)
			newState := b.sm.State()
			if oldState != newState {
				b.emit("circuitOpen", nil)
				b.emit("stateChange", [2]HealthState{oldState, newState})
				if b.onStateChange != nil {
					b.onStateChange(oldState, newState)
				}
			}
			return
		}
	} else {
		b.cbFailures = 0
	}

	// Evaluate rules.
	now := time.Now()
	rules := make([]DetectionRule, len(b.rules))
	copy(rules, b.rules)
	historyCopy := make([]ProbeResult, len(b.history))
	copy(historyCopy, b.history)

	var alerts []Alert
	var recoveries []Alert
	anyActive := false
	worstSeverity := SeverityInfo

	for _, rule := range rules {
		anomaly := rule.Check(result)

		if anomaly {
			b.consecutiveMap[rule.Name]++

			// Window tracking.
			if rule.Window != nil {
				window := b.windowMap[rule.Name]
				window = append(window, true)
				if len(window) > rule.Window.Size {
					window = window[1:]
				}
				b.windowMap[rule.Name] = window

				count := 0
				for _, v := range window {
					if v {
						count++
					}
				}
				if count < rule.Window.Threshold {
					continue // Window threshold not met.
				}
			} else if rule.Consecutive > 0 && b.consecutiveMap[rule.Name] < rule.Consecutive {
				continue // Consecutive threshold not met.
			}

			// Check cooldown.
			if lastTime, ok := b.lastAlertTime[rule.Name]; ok {
				if now.Sub(lastTime) < b.cooldown {
					anyActive = true
					if compareSeverity(rule.Severity, worstSeverity) > 0 {
						worstSeverity = rule.Severity
					}
					continue
				}
			}

			alert := Alert{
				Rule:      rule.Name,
				Severity:  rule.Severity,
				Reading:   result,
				History:   historyCopy,
				Timestamp: now,
				Process:   b.target,
				State:     b.sm.State(),
				Message:   fmt.Sprintf("Rule %q triggered: %s severity", rule.Name, rule.Severity),
			}
			b.lastAlertTime[rule.Name] = now
			b.activeAlerts[rule.Name] = &alert
			alerts = append(alerts, alert)
			anyActive = true
			if compareSeverity(rule.Severity, worstSeverity) > 0 {
				worstSeverity = rule.Severity
			}
		} else {
			b.consecutiveMap[rule.Name] = 0

			// Window tracking.
			if rule.Window != nil {
				window := b.windowMap[rule.Name]
				window = append(window, false)
				if len(window) > rule.Window.Size {
					window = window[1:]
				}
				b.windowMap[rule.Name] = window
			}

			// Check for recovery.
			if _, wasActive := b.activeAlerts[rule.Name]; wasActive {
				recoveries = append(recoveries, Alert{
					Rule:      rule.Name,
					Severity:  rule.Severity,
					Reading:   result,
					Timestamp: now,
					Process:   b.target,
					State:     b.sm.State(),
					Message:   fmt.Sprintf("Rule %q recovered", rule.Name),
				})
				delete(b.activeAlerts, rule.Name)
				delete(b.lastAlertTime, rule.Name)
			}
		}
	}

	// Check if any rules still active.
	if len(b.activeAlerts) > 0 {
		anyActive = true
		for _, a := range b.activeAlerts {
			if compareSeverity(a.Severity, worstSeverity) > 0 {
				worstSeverity = a.Severity
			}
		}
	}

	b.mu.Unlock()

	// Emit probe event after releasing mu to avoid potential deadlock.
	b.emit("probe", result)

	// Update state machine based on worst severity.
	oldState := b.sm.State()
	if anyActive {
		switch worstSeverity {
		case SeverityCritical:
			b.sm.Send(EventCritical)
		case SeverityWarn:
			b.sm.Send(EventWarn)
		}
	} else if len(recoveries) > 0 {
		b.sm.Send(EventRecover)
	}
	newState := b.sm.State()

	if oldState != newState {
		b.emit("stateChange", [2]HealthState{oldState, newState})
		if b.onStateChange != nil {
			b.onStateChange(oldState, newState)
		}
	}

	// Emit alerts.
	for _, alert := range alerts {
		alert.State = newState
		b.emit("anomaly", alert)
		b.emit("alert", alert)
		if b.alertFn != nil {
			func() {
				defer func() { recover() }()
				b.alertFn(alert)
			}()
		}
	}

	// Emit recoveries.
	for _, recovery := range recoveries {
		recovery.State = newState
		b.emit("recovery", recovery)
		if b.onRecovery != nil {
			func() {
				defer func() { recover() }()
				b.onRecovery(recovery)
			}()
		}
	}
}

func compareSeverity(a, b Severity) int {
	order := map[Severity]int{SeverityInfo: 0, SeverityWarn: 1, SeverityCritical: 2}
	return order[a] - order[b]
}
