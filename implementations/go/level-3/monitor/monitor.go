// Package monitor observes a value over time, detects threshold breaches, and
// emits alert/recovery events. It polls a probe function at a configurable
// interval, evaluates readings against named thresholds with severity levels,
// and maintains a sliding window of recent readings.
//
// Thread-safe. No external dependencies.
package monitor

import (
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

// Threshold defines a named condition to evaluate against each reading.
type Threshold[T any] struct {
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

// handlerFunc is the type for event handler callbacks.
type handlerFunc func(any)

type handlerEntry struct {
	id int
	fn handlerFunc
}

// Options configures a Monitor.
type Options[T any] struct {
	Interval   time.Duration
	Thresholds []Threshold[T]
	WindowSize int
	Cooldown   time.Duration
}

// Monitor[T] polls a probe function at a configurable interval and evaluates
// readings against thresholds to determine system health.
type Monitor[T any] struct {
	mu sync.RWMutex

	probe      func() (T, error)
	interval   time.Duration
	thresholds []Threshold[T]
	windowSize int
	cooldown   time.Duration

	// state
	history  []Reading[T]
	breached map[string]bool      // threshold name → currently breached
	lastAlert map[string]time.Time // threshold name → last alert emission time
	status   Status
	running  bool

	// lifecycle
	stopCh chan struct{}
	doneCh chan struct{}

	// event system (separate lock to avoid deadlock with mu)
	emu      sync.RWMutex
	handlers map[string][]handlerEntry
	nextID   int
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
		handlers:   make(map[string][]handlerEntry),
	}
}

// On registers a handler for event and returns an unsubscribe function.
// Events: "reading", "alert", "recovery", "error".
func (m *Monitor[T]) On(event string, handler func(any)) func() {
	m.emu.Lock()
	id := m.nextID
	m.nextID++
	m.handlers[event] = append(m.handlers[event], handlerEntry{id, handler})
	m.emu.Unlock()
	return func() {
		m.emu.Lock()
		defer m.emu.Unlock()
		entries := m.handlers[event]
		kept := entries[:0]
		for _, e := range entries {
			if e.id != id {
				kept = append(kept, e)
			}
		}
		m.handlers[event] = kept
	}
}

func (m *Monitor[T]) emit(event string, data any) {
	m.emu.RLock()
	snapshot := make([]handlerFunc, len(m.handlers[event]))
	for i, e := range m.handlers[event] {
		snapshot[i] = e.fn
	}
	m.emu.RUnlock()
	for _, fn := range snapshot {
		func() {
			defer func() { recover() }()
			fn(data)
		}()
	}
}

// Start begins polling in a background goroutine.
// It is a no-op if already running.
func (m *Monitor[T]) Start() {
	m.mu.Lock()
	if m.running {
		m.mu.Unlock()
		return
	}
	m.running = true
	m.stopCh = make(chan struct{})
	m.doneCh = make(chan struct{})
	m.mu.Unlock()

	go m.loop()
}

func (m *Monitor[T]) loop() {
	defer close(m.doneCh)
	ticker := time.NewTicker(m.interval)
	defer ticker.Stop()

	// Perform an immediate first check.
	m.tick()

	for {
		select {
		case <-m.stopCh:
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

	m.emit("reading", reading)

	if err != nil {
		m.emit("error", err)
		m.mu.Lock()
		m.status = CriticalStatus
		m.mu.Unlock()
		return
	}

	m.evaluate(val, now)
}

func (m *Monitor[T]) evaluate(val T, now time.Time) {
	type pendingEvent struct {
		name string
		data AlertEvent
	}

	m.mu.Lock()

	var events []pendingEvent

	for _, th := range m.thresholds {
		breached := th.Check(val)
		wasBreach := m.breached[th.Name]

		if breached {
			m.breached[th.Name] = true
			// Emit alert if not in cooldown.
			lastTime, hasPrev := m.lastAlert[th.Name]
			if !wasBreach || !hasPrev || m.cooldown == 0 || now.Sub(lastTime) >= m.cooldown {
				m.lastAlert[th.Name] = now
				events = append(events, pendingEvent{
					name: "alert",
					data: AlertEvent{Threshold: th.Name, Severity: th.Severity, Timestamp: now},
				})
			}
		} else if wasBreach {
			// Recovery.
			m.breached[th.Name] = false
			delete(m.lastAlert, th.Name)
			events = append(events, pendingEvent{
				name: "recovery",
				data: AlertEvent{Threshold: th.Name, Severity: th.Severity, Timestamp: now},
			})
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
	for _, e := range events {
		m.emit(e.name, e.data)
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

	m.emit("reading", reading)

	if err != nil {
		m.emit("error", err)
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
	close(m.stopCh)
	doneCh := m.doneCh
	m.mu.Unlock()
	<-doneCh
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
