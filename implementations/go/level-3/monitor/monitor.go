// Package monitor observes a value over time, detects threshold breaches, and
// emits alert/recovery events. It polls a probe function at a configurable
// interval, evaluates readings against named thresholds with severity levels,
// and maintains a sliding window of recent readings.
//
// Thread-safe. Context-aware lifecycle management.
package monitor

import (
	"context"
	"errors"
	"fmt"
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
	// Now is the clock (added 29 Nov 2026, as TypeScript and Python have one); time.Now when nil.
	Now func() time.Time
}

// ErrPanicked is the error of a probe or a check that panicked.
var ErrPanicked = errors.New("monitor: a probe or a check panicked")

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
	failed    bool
	now       func() time.Time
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
	now := opts.Now
	if now == nil {
		now = time.Now
	}
	return &Monitor[T]{
		probe:      probeFn,
		interval:   iv,
		thresholds: opts.Thresholds,
		windowSize: ws,
		cooldown:   opts.Cooldown,
		now:        now,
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

	go m.loop(m.ctx)
}

func (m *Monitor[T]) loop(ctx context.Context) {
	ticker := time.NewTicker(m.interval)
	defer ticker.Stop()

	m.tick(ctx)

	for {
		select {
		case <-ctx.Done():
			return
		case <-ticker.C:
			m.tick(ctx)
		}
	}
}

// tick takes a polled reading. One that comes back after Stop is not kept and tells no one
// (SCENARIOS S10: after stop, no new readings). Until 29 Nov 2026 the first reading, taken by the
// polling goroutine, could land after Stop had returned.
func (m *Monitor[T]) tick(ctx context.Context) { m.check(ctx) }

func (m *Monitor[T]) appendReading(r Reading[T]) {
	if len(m.history) >= m.windowSize {
		copy(m.history, m.history[1:])
		m.history[len(m.history)-1] = r
	} else {
		m.history = append(m.history, r)
	}
}

// probeSafely runs the probe; a panic is a failed reading (until 29 Nov 2026 it went up the
// polling goroutine and ended the program).
func (m *Monitor[T]) probeSafely() (val T, err error) {
	defer func() {
		if p := recover(); p != nil {
			var zero T
			val, err = zero, fmt.Errorf("%w: %v", ErrPanicked, p)
		}
	}()
	return m.probe()
}

// breaches runs a check. One that panics says nothing about the value: ok is false, the error is
// emitted, and the caller leaves that threshold exactly as it was. (6 Dec 2026: since 29 Nov a
// panic counted as not breached, so a threshold that was breached "recovered" and the status
// improved, because the check itself had broken.)
func (m *Monitor[T]) breaches(th ThresholdConfig[T], val T) (b, ok bool) {
	defer func() {
		if p := recover(); p != nil {
			b, ok = false, false
			m.emitError(fmt.Errorf("%w: threshold %q: %v", ErrPanicked, th.Name, p))
		}
	}()
	return th.Check(val), true
}

type event[T any] struct {
	th       ThresholdConfig[T]
	recovery bool
}

// evaluate applies the thresholds to a good reading, as the Lean model does (monitor section of
// proofs/lean/Uncode/Level3.lean): a threshold alerts on a new breach, unless it alerted less than
// the cooldown ago; it recovers when a reading no longer breaches it. Until 29 Nov 2026 Go alerted
// again every cooldown while a breach lasted, on every reading with no cooldown, and forgot the
// last alert on recovery, so a flapping threshold alerted on every flap; and it sent all alerts
// before all recoveries. Events now come in threshold order.
func (m *Monitor[T]) evaluate(val T, now time.Time) {
	breached := make([]bool, len(m.thresholds))
	known := make([]bool, len(m.thresholds))
	for i, th := range m.thresholds {
		breached[i], known[i] = m.breaches(th, val)
	}
	m.mu.Lock()
	var evs []event[T]
	for i, th := range m.thresholds {
		was := m.breached[th.Name]
		switch {
		case !known[i]: // the check panicked: this threshold stays as it was
		case breached[i] && !was:
			m.breached[th.Name] = true
			last, has := m.lastAlert[th.Name]
			if !has || now.Sub(last) >= m.cooldown {
				m.lastAlert[th.Name] = now
				evs = append(evs, event[T]{th: th})
			}
		case !breached[i] && was:
			m.breached[th.Name] = false
			evs = append(evs, event[T]{th: th, recovery: true})
		}
	}
	m.failed = false
	m.status = m.worst()
	m.mu.Unlock()
	for _, e := range evs {
		if e.recovery {
			m.emitRecovery(e.th, val)
		} else {
			m.emitAlert(e.th, val)
		}
	}
}

func (m *Monitor[T]) worst() Status {
	worst := Severity(-1)
	for _, th := range m.thresholds {
		if m.breached[th.Name] && th.Severity > worst {
			worst = th.Severity
		}
	}
	switch {
	case m.failed || worst >= Critical:
		return CriticalStatus
	case worst < 0:
		return Healthy
	default:
		return Degraded
	}
}

// Check performs a single manual probe and returns the reading. A failed probe is kept in the
// history with its error, emits an error and no reading event (until 29 Nov 2026 it also emitted a
// reading event with an empty value), and makes the status critical until the next good reading;
// the thresholds are not looked at.
func (m *Monitor[T]) Check() Reading[T] { return m.check(nil) }

// check takes a reading; with a ctx, it is kept only while that ctx is live.
func (m *Monitor[T]) check(ctx context.Context) Reading[T] {
	val, err := m.probeSafely()
	now := m.now()
	reading := Reading[T]{Value: val, Timestamp: now, Err: err}
	m.mu.Lock()
	if ctx != nil && ctx.Err() != nil {
		m.mu.Unlock()
		return reading
	}
	m.appendReading(reading)
	if err != nil {
		m.failed = true
		m.status = CriticalStatus
	}
	m.mu.Unlock()
	if err != nil {
		m.emitError(err)
		return reading
	}
	m.emitReading(val)
	m.evaluate(val, now)
	return reading
}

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
