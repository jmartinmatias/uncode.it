package store

import (
	"sync"
	"testing"
	"time"
)

// --- basic Get / Set / Update ---

func TestGetSet(t *testing.T) {
	s := New(0)
	if s.Get() != 0 {
		t.Fatalf("expected 0, got %d", s.Get())
	}
	s.Set(42)
	if s.Get() != 42 {
		t.Fatalf("expected 42, got %d", s.Get())
	}
}

func TestUpdate(t *testing.T) {
	s := New(10)
	s.Update(func(v int) int { return v + 5 })
	if s.Get() != 15 {
		t.Fatalf("expected 15, got %d", s.Get())
	}
}

// --- Subscribe ---

func TestSubscribe(t *testing.T) {
	s := New(0)
	var received []int
	unsub := s.Subscribe(func(v int) {
		received = append(received, v)
	})

	s.Set(1)
	s.Set(2)
	s.Set(3)

	if len(received) != 3 {
		t.Fatalf("expected 3 notifications, got %d", len(received))
	}
	if received[2] != 3 {
		t.Fatalf("expected last notification=3, got %d", received[2])
	}

	unsub()
	s.Set(4)
	if len(received) != 3 {
		t.Fatal("should not receive after unsub")
	}
}

func TestMultipleSubscribers(t *testing.T) {
	s := New("")
	var a, b []string
	s.Subscribe(func(v string) { a = append(a, v) })
	s.Subscribe(func(v string) { b = append(b, v) })

	s.Set("hello")
	if len(a) != 1 || len(b) != 1 {
		t.Fatal("both subscribers should be notified")
	}
}

// --- Lens ---

type person struct {
	Name string
	Age  int
}

func nameLens() Lens[person, string] {
	return Lens[person, string]{
		Get: func(p person) string { return p.Name },
		Set: func(p person, n string) person { p.Name = n; return p },
	}
}

func ageLens() Lens[person, int] {
	return Lens[person, int]{
		Get: func(p person) int { return p.Age },
		Set: func(p person, a int) person { p.Age = a; return p },
	}
}

func TestGetWith(t *testing.T) {
	s := New(person{Name: "Alice", Age: 30})
	name := GetWith(s, nameLens())
	if name != "Alice" {
		t.Fatalf("expected Alice, got %s", name)
	}
}

func TestSetWith(t *testing.T) {
	s := New(person{Name: "Alice", Age: 30})
	SetWith(s, nameLens(), "Bob")
	if s.Get().Name != "Bob" {
		t.Fatalf("expected Bob, got %s", s.Get().Name)
	}
	// Age should be unchanged.
	if s.Get().Age != 30 {
		t.Fatalf("expected age 30, got %d", s.Get().Age)
	}
}

// --- Select ---

func TestSelect(t *testing.T) {
	s := New(person{Name: "Alice", Age: 30})

	ch, stop := Select(s, func(p person) string { return p.Name })

	// Should receive initial value.
	select {
	case v := <-ch:
		if v != "Alice" {
			t.Fatalf("expected Alice, got %s", v)
		}
	case <-time.After(100 * time.Millisecond):
		t.Fatal("timeout waiting for initial value")
	}

	// Change name → should emit.
	SetWith(s, nameLens(), "Bob")
	select {
	case v := <-ch:
		if v != "Bob" {
			t.Fatalf("expected Bob, got %s", v)
		}
	case <-time.After(100 * time.Millisecond):
		t.Fatal("timeout waiting for name change")
	}

	// Change age only → name didn't change, should NOT emit.
	SetWith(s, ageLens(), 31)
	select {
	case v := <-ch:
		t.Fatalf("should not have received %v (name didn't change)", v)
	case <-time.After(50 * time.Millisecond):
		// expected
	}

	close(stop)
}

// --- Transaction ---

func TestTransaction(t *testing.T) {
	s := New(0)
	var notified []int
	s.Subscribe(func(v int) {
		notified = append(notified, v)
	})

	s.Transaction(func(state *int) {
		*state = 10
		// Intermediate mutation — subscriber should NOT fire here.
		*state = 20
	})

	// Should have received exactly one notification with final value.
	if len(notified) != 1 {
		t.Fatalf("expected 1 notification, got %d", len(notified))
	}
	if notified[0] != 20 {
		t.Fatalf("expected final value 20, got %d", notified[0])
	}
	if s.Get() != 20 {
		t.Fatalf("expected state=20, got %d", s.Get())
	}
}

func TestTransactionMultipleMutations(t *testing.T) {
	s := New(0)
	var count int
	s.Subscribe(func(v int) { count++ })

	s.Transaction(func(state *int) {
		*state = 5
		*state = 10
		*state = 15
	})

	// Should get exactly one notification despite three mutations.
	if count != 1 {
		t.Fatalf("expected 1 notification from transaction, got %d", count)
	}
	if s.Get() != 15 {
		t.Fatalf("expected 15, got %d", s.Get())
	}
}

// --- Undo / Redo ---

func TestUndoRedo(t *testing.T) {
	s := New(0)
	s.Set(1)
	s.Set(2)
	s.Set(3)

	if s.Get() != 3 {
		t.Fatalf("expected 3, got %d", s.Get())
	}

	ok := s.Undo()
	if !ok || s.Get() != 2 {
		t.Fatalf("expected undo to 2, got %d", s.Get())
	}
	s.Undo()
	if s.Get() != 1 {
		t.Fatalf("expected undo to 1, got %d", s.Get())
	}
	s.Undo()
	if s.Get() != 0 {
		t.Fatalf("expected undo to 0, got %d", s.Get())
	}

	// Can't undo past initial.
	ok = s.Undo()
	if ok {
		t.Fatal("should not be able to undo past initial state")
	}
	if s.Get() != 0 {
		t.Fatalf("expected 0 after extra undo, got %d", s.Get())
	}

	// Redo.
	ok = s.Redo()
	if !ok || s.Get() != 1 {
		t.Fatalf("expected redo to 1, got %d", s.Get())
	}
	s.Redo()
	if s.Get() != 2 {
		t.Fatalf("expected redo to 2, got %d", s.Get())
	}
}

func TestRedoClearedOnNewSet(t *testing.T) {
	s := New(0)
	s.Set(1)
	s.Set(2)
	s.Undo() // back to 1

	// New Set should clear redo stack.
	s.Set(99)
	ok := s.Redo()
	if ok {
		t.Fatal("redo should be empty after new Set")
	}
	if s.Get() != 99 {
		t.Fatalf("expected 99, got %d", s.Get())
	}
}

func TestCanUndoCanRedo(t *testing.T) {
	s := New(0)
	if s.CanUndo() {
		t.Fatal("should not be able to undo initial state")
	}
	if s.CanRedo() {
		t.Fatal("should not be able to redo initially")
	}

	s.Set(1)
	if !s.CanUndo() {
		t.Fatal("should be able to undo after set")
	}

	s.Undo()
	if !s.CanRedo() {
		t.Fatal("should be able to redo after undo")
	}
}

func TestHistory(t *testing.T) {
	s := New(0)
	s.Set(1)
	s.Set(2)

	h := s.History()
	if len(h) != 3 {
		t.Fatalf("expected 3 history entries, got %d", len(h))
	}
	if h[0] != 0 || h[1] != 1 || h[2] != 2 {
		t.Fatalf("unexpected history: %v", h)
	}
}

func TestMaxHistory(t *testing.T) {
	s := New(0, WithMaxHistory[int](3))
	s.Set(1)
	s.Set(2)
	s.Set(3)
	s.Set(4)

	h := s.History()
	if len(h) != 3 {
		t.Fatalf("expected max 3 history entries, got %d: %v", len(h), h)
	}
	// Oldest entries should have been trimmed.
	if h[0] != 2 || h[1] != 3 || h[2] != 4 {
		t.Fatalf("unexpected trimmed history: %v", h)
	}
}

func TestUndoRedoNotifiesSubscribers(t *testing.T) {
	s := New(0)
	var notified []int
	s.Subscribe(func(v int) { notified = append(notified, v) })

	s.Set(1)
	s.Undo()
	s.Redo()

	if len(notified) != 3 {
		t.Fatalf("expected 3 notifications, got %d", len(notified))
	}
	if notified[0] != 1 || notified[1] != 0 || notified[2] != 1 {
		t.Fatalf("unexpected notifications: %v", notified)
	}
}

// --- Thread safety ---

func TestConcurrentAccess(t *testing.T) {
	s := New(0)
	var wg sync.WaitGroup

	// Concurrent writers.
	for i := 0; i < 50; i++ {
		wg.Add(1)
		go func(v int) {
			defer wg.Done()
			s.Set(v)
		}(i)
	}

	// Concurrent readers.
	for i := 0; i < 50; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			_ = s.Get()
		}()
	}

	wg.Wait()
	// No panic or data race is the success criterion.
}

func TestConcurrentUndoRedo(t *testing.T) {
	s := New(0)
	for i := 1; i <= 20; i++ {
		s.Set(i)
	}

	var wg sync.WaitGroup
	for i := 0; i < 10; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			s.Undo()
			s.Redo()
		}()
	}
	wg.Wait()
}

// --- Struct state ---

type appState struct {
	Count int
	Label string
}

func TestStructState(t *testing.T) {
	s := New(appState{Count: 0, Label: "init"})

	s.Update(func(st appState) appState {
		st.Count = 5
		st.Label = "updated"
		return st
	})

	got := s.Get()
	if got.Count != 5 || got.Label != "updated" {
		t.Fatalf("unexpected state: %+v", got)
	}

	s.Undo()
	got = s.Get()
	if got.Count != 0 || got.Label != "init" {
		t.Fatalf("expected initial state after undo, got %+v", got)
	}
}

// Decision 3, 30 Nov 2026 (BUGS row 211): calls on the store from inside its own transaction
// waited for ever. They now go through, and the transaction is still one change.
func TestTransactionMayCallTheStore(t *testing.T) {
	s := New(0)
	var told []int
	s.Subscribe(func(v int) { told = append(told, v) })
	before := len(s.History())
	done := make(chan struct{})
	go func() {
		defer close(done)
		s.Transaction(func(p *int) {
			*p = 1
			s.Set(s.Get() + 10)
			s.Update(func(v int) int { return v * 2 })
			s.Transaction(func(q *int) { *q += 3 })
		})
	}()
	select {
	case <-done:
	case <-time.After(5 * time.Second):
		t.Fatal("a call on the store inside its transaction still waits for ever")
	}
	if s.Get() != 25 {
		t.Fatalf("state = %d, want 25", s.Get())
	}
	if len(told) != 1 || told[0] != 25 {
		t.Fatalf("subscribers were told %v, want one notice of 25", told)
	}
	if got := len(s.History()) - before; got != 1 {
		t.Fatalf("the transaction made %d history entries, want 1", got)
	}
}

func TestTransactionKeepsOtherGoroutinesOut(t *testing.T) {
	s := New(0)
	inside, release, wrote := make(chan struct{}), make(chan struct{}), make(chan struct{})
	go s.Transaction(func(p *int) {
		close(inside)
		<-release
		*p = 1
	})
	<-inside
	go func() {
		s.Update(func(v int) int { return v + 100 }) // must see the transaction's result, not run in the middle of it
		close(wrote)
	}()
	select {
	case <-wrote:
		t.Fatal("another goroutine wrote while the transaction was open")
	case <-time.After(50 * time.Millisecond):
	}
	close(release)
	<-wrote
	if s.Get() != 101 {
		t.Fatalf("state = %d, want 101", s.Get())
	}
}

func TestTransactionThatPanicsLeavesTheStoreOpen(t *testing.T) {
	s := New(0)
	func() {
		defer func() { _ = recover() }()
		s.Transaction(func(p *int) { panic("boom") })
	}()
	done := make(chan struct{})
	go func() { s.Set(7); close(done) }()
	select {
	case <-done:
	case <-time.After(5 * time.Second):
		t.Fatal("the store stayed closed after a transaction panicked")
	}
}
