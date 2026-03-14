// Package monitor observes a value over time, detects threshold breaches, and
// emits alert/recovery events. It polls a probe function at a configurable
// interval, evaluates readings against named thresholds with severity levels,
// and maintains a sliding window of recent readings.
//
// Thread-safe. No external dependencies.
package monitor

import (
	"context"
	"sync"
	"time"
)

// Severity classifies how important a threshold breach is.
type Severity int

const (
	Info     Severity = iota // informational
	Warn                     // degraded operation
	Critical                 // critical failure
)

// Status describes the overall health of the monitored value.
type Status int

const (
	Healthy  Status = iota // no active breaches
	Degraded               // worst active breach is Info or Warn
	CriticalStatus         // at least one Critical breach active
)

// Reading is a single probe sample.
type Reading[T any] struct {
	Value     T
	Timestamp time.Time
	Err       error
}

// ThresholdConfig defines a named condition to evaluate against each reading.
type ThresholdConfig[T any] struct {
	Name     string
	Check    func(T) bool // returns true when the threshold is breached
	Severity Severity
}

// AlertEvent is emitted when a threshold is breached or recovered.
type AlertEvent struct {
	Threshold string
	Severity  Severity
	Timestamp time.Time
}

// ReadingFunc is called when a new reading is taken.
type ReadingFunc[T any] func(value T)

// AlertFunc is called when a threshold is breached.
type AlertFunc[T any] func(threshold ThresholdConfig[T], value T)

// RecoveryFunc is called when a threshold recovers.
type RecoveryFunc[T any] func(threshold ThresholdConfig[T], value T)

// ErrorFunc is called when the probe returns an error.
type ErrorFunc func(err error)

// typed handler entry with stable ID for unsubscription.
type readingEntry[T any] struct {
	id int
	fn ReadingFunc[T]
}

type alertEntry[T any] struct {
	id int
	fn AlertFunc[T]
}

type recoveryEntry[T any] struct {
	id int
	fn RecoveryFunc[T]
}

type errorEntry struct {
	id int
	fn ErrorFunc
}

// Options configures a Monitor.
type Options[T any] struct {
	Interval   time.Duration
	Thresholds []ThresholdConfig[T]
	WindowSize int
	Cooldown   time.Duration
}

// Monitor[T] polls a probe function at a configurable interval and evaluates
// readings against thresholds to determine system health.
type Monitor[T any] struct {
	mu sync.RWMutex

	probe      func() (T, error)
	interval   time.Duration
	thresholds []ThresholdConfig[T]
	windowSize int
	cooldown   time.Duration

	// state
	history   []Reading[T]
	breached  map[string]bool      // threshold name -> currently breached
	lastAlert map[string]time.Time // threshold name -> last alert emission time
	status    Status
	running   bool

	// lifecycle
	ctx    context.Context
	cancel context.CancelFunc

	// typed event handlers (guarded by mu)
	readingHandlers  []readingEntry[T]
	alertHandlers    []alertEntry[T]
	recoveryHandlers []recoveryEntry[T]
	errorHandlers    []errorEntry
	nextID           int
}

// New creates a Monitor that polls probeFn according to opts.
func New[T any](probeFn func() (T, error), opts Options[T]) *Monitor[T] {
	ws := opts.WindowSize
	if ws <= 0 {
		ws = 100
	}
	interval := opts.Interval
	if interval <= 0 {
		interval = time.Second
	}
	return &Monitor[T]{
		probe:      probeFn,
		interval:   interval,
		thresholds: opts.Thresholds,
		windowSize: ws,
		cooldown:   opts.Cooldown,
		history:    make([]Reading[T], 0, ws),
		breached:   make(map[string]bool),
		lastAlert:  make(map[string]time.Time),
		status:     Healthy,
	}
}

// OnReading registers a callback for each probe reading and returns an unsubscribe function.
func (m *Monitor[T]) OnReading(fn ReadingFunc[T]) func() {
	m.mu.Lock()
	id := m.nextID
	m.nextID++
	m.readingHandlers = append(m.readingHandlers, readingEntry[T]{id, fn})
	m.mu.Unlock()
	return func() {
		m.mu.Lock()
		defer m.mu.Unlock()
		kept := m.readingHandlers[:0]
		for _, e := range m.readingHandlers {
			if e.id != id {
				kept = append(kept, e)
			}
		}
		m.readingHandlers = kept
	}
}

// OnAlert registers a callback for threshold breaches and returns an unsubscribe function.
func (m *Monitor[T]) OnAlert(fn AlertFunc[T]) func() {
	m.mu.Lock()
	id := m.nextID
	m.nextID++
	m.alertHandlers = append(m.alertHandlers, alertEntry[T]{id, fn})
	m.mu.Unlock()
	return func() {
		m.mu.Lock()
		defer m.mu.Unlock()
		kept := m.alertHandlers[:0]
		for _, e := range m.alertHandlers {
			if e.id != id {
				kept = append(kept, e)
			}
		}
		m.alertHandlers = kept
	}
}

// OnRecovery registers a callback for threshold recoveries and returns an unsubscribe function.
func (m *Monitor[T]) OnRecovery(fn RecoveryFunc[T]) func() {
	m.mu.Lock()
	id := m.nextID
	m.nextID++
	m.recoveryHandlers = append(m.recoveryHandlers, recoveryEntry[T]{id, fn})
	m.mu.Unlock()
	return func() {
		m.mu.Lock()
		defer m.mu.Unlock()
		kept := m.recoveryHandlers[:0]
		for _, e := range m.recoveryHandlers {
			if e.id != id {
				kept = append(kept, e)
			}
		}
		m.recoveryHandlers = kept
	}
}

// OnError registers a callback for probe errors and returns an unsubscribe function.
func (m *Monitor[T]) OnError(fn ErrorFunc) func() {
	m.mu.Lock()
	id := m.nextID
	m.nextID++
	m.errorHandlers = append(m.errorHandlers, errorEntry{id, fn})
	m.mu.Unlock()
	return func() {
		m.mu.Lock()
		defer m.mu.Unlock()
		kept := m.errorHandlers[:0]
		for _, e := range m.errorHandlers {
			if e.id != id {
				kept = append(kept, e)
			}
		}
		m.errorHandlers = kept
	}
}

func (m *Monitor[T]) emitReading(val T) {
	m.mu.RLock()
	snapshot := make([]ReadingFunc[T], len(m.readingHandlers))
	for i, e := range m.readingHandlers {
		snapshot[i] = e.fn
	}
	m.mu.RUnlock()
	for _, fn := range snapshot {
		func() {
			defer func() { recover() }()
			fn(val)
		}()
	}
}

func (m *Monitor[T]) emitAlert(th ThresholdConfig[T], val T) {
	m.mu.RLock()
	snapshot := make([]AlertFunc[T], len(m.alertHandlers))
	for i, e := range m.alertHandlers {
		snapshot[i] = e.fn
	}
	m.mu.RUnlock()
	for _, fn := range snapshot {
		func() {
			defer func() { recover() }()
			fn(th, val)
		}()
	}
}

func (m *Monitor[T]) emitRecovery(th ThresholdConfig[T], val T) {
	m.mu.RLock()
	snapshot := make([]RecoveryFunc[T], len(m.recoveryHandlers))
	for i, e := range m.recoveryHandlers {
		snapshot[i] = e.fn
	}
	m.mu.RUnlock()
	for _, fn := range snapshot {
		func() {
			defer func() { recover() }()
			fn(th, val)
		}()
	}
}

func (m *Monitor[T]) emitError(err error) {
	m.mu.RLock()
	snapshot := make([]ErrorFunc, len(m.errorHandlers))
	for i, e := range m.errorHandlers {
		snapshot[i] = e.fn
	}
	m.mu.RUnlock()
	for _, fn := range snapshot {
		func() {
			defer func() { recover() }()
			fn(err)
		}()
	}
}

// Start begins polling in a background goroutine.
// It is a no-op if already running. Uses context.Context for lifecycle management.
func (m *Monitor[T]) Start() {
	m.mu.Lock()
	if m.running {
		m.mu.Unlock()
		return
	}
	m.running = true
	m.ctx, m.cancel = context.WithCancel(context.Background())
	m.mu.Unlock()

	go m.loop()
}

func (m *Monitor[T]) loop() {
	ticker := time.NewTicker(m.interval)
	defer ticker.Stop()

	// Perform an immediate first check.
	m.tick()

	for {
		select {
		case <-m.ctx.Done():
			return
		case <-ticker.C:
			m.tick()
		}
	}
}

func (m *Monitor[T]) tick() {
	val, err := m.probe()
	now := time.Now()
	reading := Reading[T]{Value: val, Timestamp: now, Err: err}

	m.mu.Lock()
	// Append to sliding window.
	if len(m.history) >= m.windowSize {
		m.history = m.history[1:]
	}
	m.history = append(m.history, reading)
	m.mu.Unlock()

	m.emitReading(val)

	if err != nil {
		m.emitError(err)
		m.mu.Lock()
		m.status = CriticalStatus
		m.mu.Unlock()
		return
	}

	m.evaluate(val, now)
}

func (m *Monitor[T]) evaluate(val T, now time.Time) {
	type pendingAlert struct {
		th  ThresholdConfig[T]
		val T
	}
	type pendingRecovery struct {
		th  ThresholdConfig[T]
		val T
	}

	m.mu.Lock()

	var alerts []pendingAlert
	var recoveries []pendingRecovery

	for _, th := range m.thresholds {
		breached := th.Check(val)
		wasBreach := m.breached[th.Name]

		if breached {
			m.breached[th.Name] = true
			// Emit alert if not in cooldown.
			lastTime, hasPrev := m.lastAlert[th.Name]
			if !wasBreach || !hasPrev || m.cooldown == 0 || now.Sub(lastTime) >= m.cooldown {
				m.lastAlert[th.Name] = now
				alerts = append(alerts, pendingAlert{th: th, val: val})
			}
		} else if wasBreach {
			// Recovery.
			m.breached[th.Name] = false
			delete(m.lastAlert, th.Name)
			recoveries = append(recoveries, pendingRecovery{th: th, val: val})
		}
	}

	// Determine overall status from worst active breach.
	worstSeverity := Severity(-1)
	for _, th := range m.thresholds {
		if m.breached[th.Name] && th.Severity > worstSeverity {
			worstSeverity = th.Severity
		}
	}

	if worstSeverity < 0 {
		m.status = Healthy
	} else if worstSeverity >= Critical {
		m.status = CriticalStatus
	} else {
		m.status = Degraded
	}

	m.mu.Unlock()

	// Emit events outside the lock to avoid deadlocks.
	for _, a := range alerts {
		m.emitAlert(a.th, a.val)
	}
	for _, r := range recoveries {
		m.emitRecovery(r.th, r.val)
	}
}

// Check performs a single manual probe and returns the reading.
func (m *Monitor[T]) Check() Reading[T] {
	val, err := m.probe()
	now := time.Now()
	reading := Reading[T]{Value: val, Timestamp: now, Err: err}

	m.mu.Lock()
	if len(m.history) >= m.windowSize {
		m.history = m.history[1:]
	}
	m.history = append(m.history, reading)
	m.mu.Unlock()

	m.emitReading(val)

	if err != nil {
		m.emitError(err)
		m.mu.Lock()
		m.status = CriticalStatus
		m.mu.Unlock()
	} else {
		m.evaluate(val, now)
	}

	return reading
}

// Stop halts polling. Blocks until the polling goroutine exits.
func (m *Monitor[T]) Stop() {
	m.mu.Lock()
	if !m.running {
		m.mu.Unlock()
		return
	}
	m.running = false
	m.cancel()
	m.mu.Unlock()
}

// Status returns the current health assessment.
func (m *Monitor[T]) Status() Status {
	m.mu.RLock()
	defer m.mu.RUnlock()
	return m.status
}

// History returns the last n readings (or all if n <= 0 or n > available).
func (m *Monitor[T]) History(n int) []Reading[T] {
	m.mu.RLock()
	defer m.mu.RUnlock()

	h := m.history
	if n <= 0 || n > len(h) {
		n = len(h)
	}
	out := make([]Reading[T], n)
	copy(out, h[len(h)-n:])
	return out
}
