// Package monitor observes a value over time, detects threshold breaches, and
// emits alert/recovery events. It polls a probe function at a configurable
// interval, evaluates readings against named thresholds with severity levels,
// and maintains a sliding window of recent readings.
//
// Thread-safe. Context-aware lifecycle management.
package monitor

import (
	"context"
	"sync"
	"time"
)

// Severity classifies threshold breach importance.
type Severity int

const (
	Info     Severity = iota // informational
	Warn                     // degraded operation
	Critical                 // critical failure
)

// Status describes the overall health of the monitored system.
type Status int

const (
	Healthy        Status = iota // no active breaches
	Degraded                     // worst active breach is Info or Warn
	CriticalStatus               // at least one Critical breach active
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

// Callback signatures for typed events.
type (
	ReadingFunc[T any]  func(value T)
	AlertFunc[T any]    func(threshold ThresholdConfig[T], value T)
	RecoveryFunc[T any] func(threshold ThresholdConfig[T], value T)
	ErrorFunc           func(err error)
)

// typed handler entry with stable ID for unsubscription.
type entry[F any] struct {
	id int
	fn F
}

// Options configures a Monitor.
type Options[T any] struct {
	Interval   time.Duration
	Thresholds []ThresholdConfig[T]
	WindowSize int
	Cooldown   time.Duration
}

// Monitor[T] polls a probe function and evaluates readings against thresholds.
type Monitor[T any] struct {
	mu sync.RWMutex

	probe      func() (T, error)
	interval   time.Duration
	thresholds []ThresholdConfig[T]
	windowSize int
	cooldown   time.Duration

	history   []Reading[T]
	breached  map[string]bool
	lastAlert map[string]time.Time
	status    Status
	running   bool

	ctx    context.Context
	cancel context.CancelFunc

	readingH  []entry[ReadingFunc[T]]
	alertH    []entry[AlertFunc[T]]
	recoveryH []entry[RecoveryFunc[T]]
	errorH    []entry[ErrorFunc]
	nextID    int
}

// New creates a Monitor that polls probeFn according to opts.
func New[T any](probeFn func() (T, error), opts Options[T]) *Monitor[T] {
	ws := opts.WindowSize
	if ws <= 0 {
		ws = 100
	}
	iv := opts.Interval
	if iv <= 0 {
		iv = time.Second
	}
	return &Monitor[T]{
		probe:      probeFn,
		interval:   iv,
		thresholds: opts.Thresholds,
		windowSize: ws,
		cooldown:   opts.Cooldown,
		history:    make([]Reading[T], 0, ws),
		breached:   make(map[string]bool),
		lastAlert:  make(map[string]time.Time),
	}
}

// OnReading registers a callback for each probe reading.
func (m *Monitor[T]) OnReading(fn ReadingFunc[T]) func() { return m.addHandler(&m.readingH, fn) }

// OnAlert registers a callback for threshold breaches.
func (m *Monitor[T]) OnAlert(fn AlertFunc[T]) func() { return m.addHandler(&m.alertH, fn) }

// OnRecovery registers a callback for threshold recoveries.
func (m *Monitor[T]) OnRecovery(fn RecoveryFunc[T]) func() { return m.addHandler(&m.recoveryH, fn) }

// OnError registers a callback for probe errors.
func (m *Monitor[T]) OnError(fn ErrorFunc) func() { return m.addHandler(&m.errorH, fn) }

func addEntry[F any](slice *[]entry[F], id int, fn F) {
	*slice = append(*slice, entry[F]{id, fn})
}

func removeEntry[F any](slice *[]entry[F], id int) {
	kept := make([]entry[F], 0, len(*slice))
	for _, e := range *slice {
		if e.id != id {
			kept = append(kept, e)
		}
	}
	*slice = kept
}

func (m *Monitor[T]) addHandler(target any, fn any) func() {
	m.mu.Lock()
	id := m.nextID
	m.nextID++

	switch t := target.(type) {
	case *[]entry[ReadingFunc[T]]:
		addEntry(t, id, fn.(ReadingFunc[T]))
	case *[]entry[AlertFunc[T]]:
		addEntry(t, id, fn.(AlertFunc[T]))
	case *[]entry[RecoveryFunc[T]]:
		addEntry(t, id, fn.(RecoveryFunc[T]))
	case *[]entry[ErrorFunc]:
		addEntry(t, id, fn.(ErrorFunc))
	}
	m.mu.Unlock()

	return func() {
		m.mu.Lock()
		defer m.mu.Unlock()
		switch t := target.(type) {
		case *[]entry[ReadingFunc[T]]:
			removeEntry(t, id)
		case *[]entry[AlertFunc[T]]:
			removeEntry(t, id)
		case *[]entry[RecoveryFunc[T]]:
			removeEntry(t, id)
		case *[]entry[ErrorFunc]:
			removeEntry(t, id)
		}
	}
}

func snapshotEntries[F any](m *sync.RWMutex, entries []entry[F]) []F {
	m.RLock()
	defer m.RUnlock()
	if len(entries) == 0 {
		return nil
	}
	fns := make([]F, len(entries))
	for i, e := range entries {
		fns[i] = e.fn
	}
	return fns
}

func emitSafe[F any](fns []F, invoke func(F)) {
	for _, fn := range fns {
		func() {
			defer func() { recover() }()
			invoke(fn)
		}()
	}
}

func (m *Monitor[T]) emitReading(val T) {
	emitSafe(snapshotEntries(&m.mu, m.readingH), func(fn ReadingFunc[T]) { fn(val) })
}

func (m *Monitor[T]) emitAlert(th ThresholdConfig[T], val T) {
	emitSafe(snapshotEntries(&m.mu, m.alertH), func(fn AlertFunc[T]) { fn(th, val) })
}

func (m *Monitor[T]) emitRecovery(th ThresholdConfig[T], val T) {
	emitSafe(snapshotEntries(&m.mu, m.recoveryH), func(fn RecoveryFunc[T]) { fn(th, val) })
}

func (m *Monitor[T]) emitError(err error) {
	emitSafe(snapshotEntries(&m.mu, m.errorH), func(fn ErrorFunc) { fn(err) })
}

// Start begins polling in a background goroutine. No-op if already running.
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
	m.appendReading(reading)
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

func (m *Monitor[T]) appendReading(r Reading[T]) {
	if len(m.history) >= m.windowSize {
		// Slide window: shift left by 1.
		copy(m.history, m.history[1:])
		m.history[len(m.history)-1] = r
	} else {
		m.history = append(m.history, r)
	}
}

func (m *Monitor[T]) evaluate(val T, now time.Time) {
	type pending[T any] struct {
		th  ThresholdConfig[T]
		val T
	}

	m.mu.Lock()

	var alerts, recoveries []pending[T]

	for _, th := range m.thresholds {
		breached := th.Check(val)
		was := m.breached[th.Name]

		if breached {
			m.breached[th.Name] = true
			lastTime, hasPrev := m.lastAlert[th.Name]
			if !was || !hasPrev || m.cooldown == 0 || now.Sub(lastTime) >= m.cooldown {
				m.lastAlert[th.Name] = now
				alerts = append(alerts, pending[T]{th, val})
			}
		} else if was {
			m.breached[th.Name] = false
			delete(m.lastAlert, th.Name)
			recoveries = append(recoveries, pending[T]{th, val})
		}
	}

	worst := Severity(-1)
	for _, th := range m.thresholds {
		if m.breached[th.Name] && th.Severity > worst {
			worst = th.Severity
		}
	}

	switch {
	case worst < 0:
		m.status = Healthy
	case worst >= Critical:
		m.status = CriticalStatus
	default:
		m.status = Degraded
	}

	m.mu.Unlock()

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
	m.appendReading(reading)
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

// Stop halts polling.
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
