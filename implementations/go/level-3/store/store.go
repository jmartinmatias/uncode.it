// Package store provides a generic, thread-safe state container with
// subscriptions, lens-based access, undo/redo, transactions, and derived
// value selection.
//
// All mutations are serialised via a mutex (a transaction keeps other goroutines out for its whole length). Subscribers are notified outside
// the lock to prevent deadlocks. The store is safe for concurrent use.
package store

import (
	"bytes"
	"runtime"
	"strconv"
	"sync"
)

// Lens focuses on a value of type A inside a structure of type S.
type Lens[S, A any] struct {
	Get func(S) A
	Set func(S, A) S
}

// subscriberEntry holds an id and handler for ordered removal.
type subscriberEntry[S any] struct {
	id int
	fn func(S)
}

// Store is a generic state container.
type Store[S any] struct {
	mu sync.Mutex
	// A transaction lets go of mu while its function runs and keeps every other goroutine out by
	// txOwner instead, so that the function's own calls on the store are not locked out.
	txOwner int64 // the goroutine inside Transaction; 0 when there is none
	txDone  *sync.Cond

	state   S
	history []S // undo stack (includes current state at top)
	future  []S // redo stack

	maxHistory int

	subscribers []subscriberEntry[S]
	nextID      int

	inTransaction bool
	txDirty       bool // whether state changed during a transaction
}

// Option configures a Store.
type Option[S any] func(*Store[S])

// WithMaxHistory sets the maximum undo history depth. Default is 100.
func WithMaxHistory[S any](n int) Option[S] {
	return func(s *Store[S]) {
		if n > 0 {
			s.maxHistory = n
		}
	}
}

// New creates a Store with the given initial state.
func New[S any](initial S, opts ...Option[S]) *Store[S] {
	st := &Store[S]{
		state:      initial,
		history:    []S{initial},
		maxHistory: 100,
	}
	st.txDone = sync.NewCond(&st.mu)
	for _, o := range opts {
		o(st)
	}
	return st
}

// Get returns the current state.
func (s *Store[S]) Get() S {
	s.lock()
	defer s.mu.Unlock()
	return s.state
}

// Set replaces the entire state.
func (s *Store[S]) Set(state S) {
	s.lock()
	s.setState(state)
	if s.inTransaction {
		s.txDirty = true
		s.mu.Unlock()
		return
	}
	subs := s.snapshotSubs()
	cur := s.state
	s.mu.Unlock()
	s.notifySubs(subs, cur)
}

// Update applies a pure function to produce the next state.
func (s *Store[S]) Update(fn func(S) S) {
	s.lock()
	s.setState(fn(s.state))
	if s.inTransaction {
		s.txDirty = true
		s.mu.Unlock()
		return
	}
	subs := s.snapshotSubs()
	cur := s.state
	s.mu.Unlock()
	s.notifySubs(subs, cur)
}

// Subscribe registers a callback invoked on every state change.
// Returns an unsubscribe function.
func (s *Store[S]) Subscribe(fn func(S)) func() {
	s.lock()
	id := s.nextID
	s.nextID++
	s.subscribers = append(s.subscribers, subscriberEntry[S]{id: id, fn: fn})
	s.mu.Unlock()
	return func() {
		s.lock()
		defer s.mu.Unlock()
		kept := make([]subscriberEntry[S], 0, len(s.subscribers))
		for _, e := range s.subscribers {
			if e.id != id {
				kept = append(kept, e)
			}
		}
		s.subscribers = kept
	}
}

// GetWith reads a focused value through a lens.
func GetWith[S, A any](s *Store[S], l Lens[S, A]) A {
	s.lock()
	defer s.mu.Unlock()
	return l.Get(s.state)
}

// SetWith updates a focused value through a lens.
func SetWith[S, A any](s *Store[S], l Lens[S, A], val A) {
	s.lock()
	s.setState(l.Set(s.state, val))
	if s.inTransaction {
		s.txDirty = true
		s.mu.Unlock()
		return
	}
	subs := s.snapshotSubs()
	cur := s.state
	s.mu.Unlock()
	s.notifySubs(subs, cur)
}

// Select returns a channel that emits deduplicated derived values whenever the
// state changes. The equal function determines deduplication. Close the
// returned stop channel to unsubscribe and close the output channel.
func Select[S any, T comparable](s *Store[S], selector func(S) T) (<-chan T, chan<- struct{}) {
	out := make(chan T, 1)
	stop := make(chan struct{})

	s.lock()
	last := selector(s.state)
	s.mu.Unlock()

	// Send initial value.
	out <- last

	unsub := s.Subscribe(func(state S) {
		val := selector(state)
		if val != last {
			last = val
			select {
			case out <- val:
			default:
			}
		}
	})

	go func() {
		<-stop
		unsub()
		close(out)
	}()

	return out, stop
}

// Transaction batches multiple updates; subscribers are notified only once at the end. The
// function receives a pointer to the state for direct mutation, and may also call Get, Set,
// Update, SetWith and Transaction on the same store: until 30 Nov 2026 those waited for ever,
// because the transaction held the store's lock while the function ran. Now the goroutine in the
// transaction is let through and every other goroutine waits until it ends. (A goroutine the
// function starts is another goroutine: do not wait in the function for one that uses this store.)
// Since we cannot compare arbitrary S values, every transaction counts as one change: one entry in
// the history, one notification.
func (s *Store[S]) Transaction(fn func(*S)) {
	me := goid()
	s.lock()
	if s.txOwner == me { // a transaction inside a transaction is part of the outer one
		s.mu.Unlock()
		fn(&s.state)
		return
	}
	s.txOwner, s.inTransaction, s.txDirty = me, true, false
	s.mu.Unlock()

	defer func() { // also when fn panics: the store must not stay closed to everyone
		s.mu.Lock()
		s.txOwner, s.inTransaction = 0, false
		s.pushHistory(s.state)
		subs := s.snapshotSubs()
		cur := s.state
		s.txDone.Broadcast()
		s.mu.Unlock()
		s.notifySubs(subs, cur)
	}()
	fn(&s.state)
}

// lock takes mu, waiting first for a transaction of another goroutine to end.
func (s *Store[S]) lock() {
	s.mu.Lock()
	if s.txOwner == 0 {
		return
	}
	me := goid()
	for s.txOwner != 0 && s.txOwner != me {
		s.txDone.Wait()
	}
}

// goid is the number of the running goroutine, read from its stack header ("goroutine 12 [").
// Go offers no other way to ask; it is used only while a transaction is open.
func goid() int64 {
	var buf [64]byte
	b := buf[:runtime.Stack(buf[:], false)]
	b = bytes.TrimPrefix(b, []byte("goroutine "))
	if i := bytes.IndexByte(b, ' '); i > 0 {
		if n, err := strconv.ParseInt(string(b[:i]), 10, 64); err == nil {
			return n
		}
	}
	panic("store: cannot read the goroutine number")
}

// History returns the undo history stack (oldest first, current state last).
func (s *Store[S]) History() []S {
	s.lock()
	defer s.mu.Unlock()
	out := make([]S, len(s.history))
	copy(out, s.history)
	return out
}

// Undo reverts to the previous state. No-op if at the beginning of history.
func (s *Store[S]) Undo() bool {
	s.lock()
	if len(s.history) <= 1 {
		s.mu.Unlock()
		return false
	}
	// Push current to future.
	s.future = append(s.future, s.history[len(s.history)-1])
	s.history = s.history[:len(s.history)-1]
	s.state = s.history[len(s.history)-1]

	subs := s.snapshotSubs()
	cur := s.state
	s.mu.Unlock()
	s.notifySubs(subs, cur)
	return true
}

// Redo re-applies the last undone state. No-op if nothing to redo.
func (s *Store[S]) Redo() bool {
	s.lock()
	if len(s.future) == 0 {
		s.mu.Unlock()
		return false
	}
	next := s.future[len(s.future)-1]
	s.future = s.future[:len(s.future)-1]
	s.history = append(s.history, next)
	s.state = next

	subs := s.snapshotSubs()
	cur := s.state
	s.mu.Unlock()
	s.notifySubs(subs, cur)
	return true
}

// CanUndo reports whether Undo will succeed.
func (s *Store[S]) CanUndo() bool {
	s.lock()
	defer s.mu.Unlock()
	return len(s.history) > 1
}

// CanRedo reports whether Redo will succeed.
func (s *Store[S]) CanRedo() bool {
	s.lock()
	defer s.mu.Unlock()
	return len(s.future) > 0
}

// --- internal helpers ---

// setState updates state, pushes history, clears redo stack.
// Must be called with mu held.
func (s *Store[S]) setState(state S) {
	s.state = state
	if !s.inTransaction { // a transaction is one entry in the history, pushed when it ends
		s.pushHistory(state)
	}
}

// pushHistory appends to history and trims to maxHistory. Clears redo.
// Must be called with mu held.
func (s *Store[S]) pushHistory(state S) {
	s.history = append(s.history, state)
	if len(s.history) > s.maxHistory {
		excess := len(s.history) - s.maxHistory
		s.history = s.history[excess:]
	}
	s.future = nil
}

func (s *Store[S]) snapshotSubs() []func(S) {
	if len(s.subscribers) == 0 {
		return nil
	}
	fns := make([]func(S), len(s.subscribers))
	for i, e := range s.subscribers {
		fns[i] = e.fn
	}
	return fns
}

func (s *Store[S]) notifySubs(subs []func(S), state S) {
	for _, fn := range subs {
		func() {
			defer func() { recover() }()
			fn(state)
		}()
	}
}
