// Package statemachine provides a generic, config-driven finite state machine
// with guards, actions, entry/exit effects, and event callbacks.
// All operations are thread-safe.
package statemachine

import (
	"errors"
	"sync"
)

// Errors returned by Machine operations.
var (
	ErrInvalidEvent = errors.New("invalid event for current state")
	ErrGuardBlocked = errors.New("transition blocked by guard")
	ErrNoTransition = errors.New("no transition defined")
	ErrUnknownState = errors.New("unknown state in configuration")
	// ErrEffectFailed is returned when a guard, an exit, an action or an entry
	// panicked. The machine is left as it was before the event.
	ErrEffectFailed = errors.New("a guard or effect panicked; the machine is unchanged")
)

// TransitionInfo carries data about a completed or attempted transition.
type TransitionInfo[S comparable, E comparable] struct {
	From  S
	To    S
	Event E
}

// Transition defines a single event-driven state change.
type Transition[S comparable, E comparable, C any] struct {
	Target S
	Guard  func(ctx C) bool // optional; if returns false, transition is rejected
	Action func(ctx *C)     // optional; mutates context during transition
}

// StateConfig defines the behaviour of one state.
type StateConfig[S comparable, E comparable, C any] struct {
	On    map[E]Transition[S, E, C] // event → transition
	Entry func(ctx *C)              // optional; runs when entering this state
	Exit  func(ctx *C)              // optional; runs when leaving this state
}

// Config is the full machine specification.
type Config[S comparable, E comparable, C any] struct {
	Initial S
	States  map[S]StateConfig[S, E, C]
	Context C
}

// Snapshot is a serializable representation of the machine's current position.
type Snapshot[S comparable, C any] struct {
	State   S `json:"state"`
	Context C `json:"context"`
}

// callbackEntry holds an id and handler for ordered removal.
type callbackEntry[S comparable, E comparable] struct {
	id int
	fn func(TransitionInfo[S, E])
}

// Machine is a generic finite state machine.
type Machine[S comparable, E comparable, C any] struct {
	mu sync.Mutex

	initial S
	initCtx C
	state   S
	ctx     C
	states  map[S]StateConfig[S, E, C]

	// callbacks
	transitionCBs []callbackEntry[S, E]
	guardBlockCBs []callbackEntry[S, E]
	nextCBID      int
}

// New creates a Machine from the given configuration.
func New[S comparable, E comparable, C any](cfg Config[S, E, C]) *Machine[S, E, C] {
	m := &Machine[S, E, C]{
		initial: cfg.Initial,
		initCtx: deepCopy(cfg.Context),
		state:   cfg.Initial,
		ctx:     deepCopy(cfg.Context),
		states:  cfg.States,
	}
	// Run entry effect for the initial state.
	if sc, ok := m.states[m.state]; ok && sc.Entry != nil {
		sc.Entry(&m.ctx)
	}
	return m
}

// NewFromSnapshot creates a Machine restored from a previous snapshot.
func NewFromSnapshot[S comparable, E comparable, C any](cfg Config[S, E, C], snap Snapshot[S, C]) *Machine[S, E, C] {
	m := &Machine[S, E, C]{
		initial: cfg.Initial,
		initCtx: deepCopy(cfg.Context),
		state:   snap.State,
		ctx:     deepCopy(snap.Context),
		states:  cfg.States,
	}
	return m
}

// State returns the current state.
func (m *Machine[S, E, C]) State() S {
	m.mu.Lock()
	defer m.mu.Unlock()
	return m.state
}

// Context returns a copy of the current context.
func (m *Machine[S, E, C]) Context() C {
	m.mu.Lock()
	defer m.mu.Unlock()
	return m.ctx
}

// Matches returns true if the current state equals s.
func (m *Machine[S, E, C]) Matches(s S) bool {
	m.mu.Lock()
	defer m.mu.Unlock()
	return m.state == s
}

// Can reports whether the event would be accepted now: there is an arrow for it
// from the current state, the arrow points at a defined state, and its guard passes.
func (m *Machine[S, E, C]) Can(event E) (can bool) {
	m.mu.Lock()
	defer m.mu.Unlock()
	defer func() {
		if recover() != nil { // a guard that panics does not let the event through
			can = false
		}
	}()
	sc, ok := m.states[m.state]
	if !ok {
		return false
	}
	tr, ok := sc.On[event]
	if !ok {
		return false
	}
	// The same questions Send asks, so the two never disagree.
	if _, known := m.states[tr.Target]; !known {
		return false
	}
	if tr.Guard != nil && !tr.Guard(m.ctx) {
		return false
	}
	return true
}

// Send processes an event. On success it returns the new state. On failure the
// machine is exactly as it was: the state it returns is the current one.
//
// A move happens whole or not at all. An arrow that points at a state the
// configuration does not define is refused with ErrUnknownState. If a guard, an
// exit, an action or an entry panics, the state and the context are put back and
// ErrEffectFailed comes out; what an effect already did to the outside world
// cannot be undone. The lock is always released, so a failed event never leaves
// the machine stuck.
func (m *Machine[S, E, C]) Send(event E) (S, error) {
	state, info, cbs, err := m.move(event)
	for _, fn := range cbs {
		fn(info)
	}
	return state, err
}

func (m *Machine[S, E, C]) move(event E) (state S, info TransitionInfo[S, E], cbs []func(TransitionInfo[S, E]), err error) {
	m.mu.Lock()
	defer m.mu.Unlock()
	from, before := m.state, deepCopy(m.ctx)
	defer func() {
		if recover() != nil {
			m.state, m.ctx = from, before
			state, cbs, err = from, nil, ErrEffectFailed
		}
	}()
	sc, ok := m.states[m.state]
	if !ok {
		return m.state, info, nil, ErrUnknownState
	}
	tr, ok := sc.On[event]
	if !ok {
		return m.state, info, nil, ErrInvalidEvent
	}
	target, known := m.states[tr.Target]
	if !known {
		return m.state, info, nil, ErrUnknownState
	}
	info = TransitionInfo[S, E]{From: from, To: tr.Target, Event: event}
	if tr.Guard != nil && !tr.Guard(m.ctx) {
		return m.state, info, m.snapshotCBs(m.guardBlockCBs), ErrGuardBlocked
	}
	if sc.Exit != nil {
		sc.Exit(&m.ctx)
	}
	if tr.Action != nil {
		tr.Action(&m.ctx)
	}
	m.state = tr.Target
	if target.Entry != nil {
		target.Entry(&m.ctx)
	}
	return m.state, info, m.snapshotCBs(m.transitionCBs), nil
}

// Reset returns the machine to its initial state and context.
// Entry effect for the initial state is re-run.
func (m *Machine[S, E, C]) Reset() {
	m.mu.Lock()
	defer m.mu.Unlock()
	m.state = m.initial
	m.ctx = deepCopy(m.initCtx)
	if sc, ok := m.states[m.state]; ok && sc.Entry != nil {
		sc.Entry(&m.ctx)
	}
}

// Snapshot returns a serializable snapshot of the current state and context.
func (m *Machine[S, E, C]) Snapshot() Snapshot[S, C] {
	m.mu.Lock()
	defer m.mu.Unlock()
	return Snapshot[S, C]{State: m.state, Context: deepCopy(m.ctx)} // a copy, as toJSON and to_json give (29 Nov 2026)
}

// OnTransition registers a callback invoked after every successful transition.
// Returns an unsubscribe function.
func (m *Machine[S, E, C]) OnTransition(fn func(TransitionInfo[S, E])) func() {
	m.mu.Lock()
	id := m.nextCBID
	m.nextCBID++
	m.transitionCBs = append(m.transitionCBs, callbackEntry[S, E]{id: id, fn: fn})
	m.mu.Unlock()
	return func() { m.removeCB(&m.transitionCBs, id) }
}

// OnGuardBlock registers a callback invoked when a guard blocks a transition.
// Returns an unsubscribe function.
func (m *Machine[S, E, C]) OnGuardBlock(fn func(TransitionInfo[S, E])) func() {
	m.mu.Lock()
	id := m.nextCBID
	m.nextCBID++
	m.guardBlockCBs = append(m.guardBlockCBs, callbackEntry[S, E]{id: id, fn: fn})
	m.mu.Unlock()
	return func() { m.removeCB(&m.guardBlockCBs, id) }
}

// snapshotCBs returns a slice of handler functions (snapshot under lock).
func (m *Machine[S, E, C]) snapshotCBs(entries []callbackEntry[S, E]) []func(TransitionInfo[S, E]) {
	fns := make([]func(TransitionInfo[S, E]), len(entries))
	for i, e := range entries {
		fns[i] = e.fn
	}
	return fns
}

func (m *Machine[S, E, C]) removeCB(list *[]callbackEntry[S, E], id int) {
	m.mu.Lock()
	defer m.mu.Unlock()
	entries := *list
	kept := make([]callbackEntry[S, E], 0, len(entries))
	for _, e := range entries {
		if e.id != id {
			kept = append(kept, e)
		}
	}
	*list = kept
}
