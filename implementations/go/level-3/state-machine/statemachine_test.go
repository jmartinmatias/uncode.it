package statemachine

import (
	"sync"
	"testing"
)

// --- test helpers ---

type tState string
type tEvent string

const (
	idle    tState = "idle"
	loading tState = "loading"
	success tState = "success"
	failure tState = "failure"
	locked  tState = "locked"
)

const (
	fetch   tEvent = "FETCH"
	resolve tEvent = "RESOLVE"
	reject  tEvent = "REJECT"
	retry   tEvent = "RETRY"
	reset   tEvent = "RESET"
	lock    tEvent = "LOCK"
)

type tCtx struct {
	Retries int
	Data    string
}

func basicConfig() Config[tState, tEvent, tCtx] {
	return Config[tState, tEvent, tCtx]{
		Initial: idle,
		Context: tCtx{},
		States: map[tState]StateConfig[tState, tEvent, tCtx]{
			idle: {
				On: map[tEvent]Transition[tState, tEvent, tCtx]{
					fetch: {Target: loading},
					lock:  {Target: locked},
				},
			},
			loading: {
				On: map[tEvent]Transition[tState, tEvent, tCtx]{
					resolve: {
						Target: success,
						Action: func(ctx *tCtx) { ctx.Data = "done" },
					},
					reject: {Target: failure},
				},
			},
			success: {
				On: map[tEvent]Transition[tState, tEvent, tCtx]{
					reset: {Target: idle},
				},
			},
			failure: {
				On: map[tEvent]Transition[tState, tEvent, tCtx]{
					retry: {
						Target: loading,
						Guard:  func(ctx tCtx) bool { return ctx.Retries < 3 },
						Action: func(ctx *tCtx) { ctx.Retries++ },
					},
					reset: {Target: idle},
				},
			},
			locked: {},
		},
	}
}

// --- tests ---

func TestBasicTransitions(t *testing.T) {
	m := New(basicConfig())

	if m.State() != idle {
		t.Fatalf("expected idle, got %v", m.State())
	}

	s, err := m.Send(fetch)
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if s != loading {
		t.Fatalf("expected loading, got %v", s)
	}

	s, err = m.Send(resolve)
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if s != success {
		t.Fatalf("expected success, got %v", s)
	}

	// context should have been mutated by action
	if m.Context().Data != "done" {
		t.Fatalf("expected ctx.Data='done', got %q", m.Context().Data)
	}
}

func TestInvalidEvent(t *testing.T) {
	m := New(basicConfig())
	_, err := m.Send(resolve) // resolve is not valid from idle
	if err != ErrInvalidEvent {
		t.Fatalf("expected ErrInvalidEvent, got %v", err)
	}
}

func TestGuardBlocks(t *testing.T) {
	cfg := basicConfig()
	cfg.Context = tCtx{Retries: 3} // already at max
	m := New(cfg)

	// Navigate to failure state.
	m.Send(fetch)
	m.Send(reject)

	if m.State() != failure {
		t.Fatalf("expected failure, got %v", m.State())
	}

	_, err := m.Send(retry)
	if err != ErrGuardBlocked {
		t.Fatalf("expected ErrGuardBlocked, got %v", err)
	}
	if m.State() != failure {
		t.Fatalf("state should remain failure, got %v", m.State())
	}
}

func TestGuardAllows(t *testing.T) {
	cfg := basicConfig()
	cfg.Context = tCtx{Retries: 0}
	m := New(cfg)

	m.Send(fetch)
	m.Send(reject)
	s, err := m.Send(retry)
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if s != loading {
		t.Fatalf("expected loading, got %v", s)
	}
	if m.Context().Retries != 1 {
		t.Fatalf("expected retries=1, got %d", m.Context().Retries)
	}
}

func TestCan(t *testing.T) {
	m := New(basicConfig())
	if !m.Can(fetch) {
		t.Fatal("should be able to fetch from idle")
	}
	if m.Can(resolve) {
		t.Fatal("should not be able to resolve from idle")
	}
}

func TestCanWithGuard(t *testing.T) {
	cfg := basicConfig()
	cfg.Context = tCtx{Retries: 3}
	m := New(cfg)
	m.Send(fetch)
	m.Send(reject)

	if m.Can(retry) {
		t.Fatal("Can should return false when guard blocks")
	}
}

func TestMatches(t *testing.T) {
	m := New(basicConfig())
	if !m.Matches(idle) {
		t.Fatal("should match idle")
	}
	if m.Matches(loading) {
		t.Fatal("should not match loading")
	}
}

func TestEntryExitEffects(t *testing.T) {
	var log []string

	cfg := Config[tState, tEvent, tCtx]{
		Initial: idle,
		Context: tCtx{},
		States: map[tState]StateConfig[tState, tEvent, tCtx]{
			idle: {
				On: map[tEvent]Transition[tState, tEvent, tCtx]{
					fetch: {Target: loading},
				},
				Entry: func(ctx *tCtx) { log = append(log, "enter:idle") },
				Exit:  func(ctx *tCtx) { log = append(log, "exit:idle") },
			},
			loading: {
				Entry: func(ctx *tCtx) { log = append(log, "enter:loading") },
				Exit:  func(ctx *tCtx) { log = append(log, "exit:loading") },
			},
		},
	}

	m := New(cfg)
	// Entry for initial state should have fired.
	if len(log) != 1 || log[0] != "enter:idle" {
		t.Fatalf("expected [enter:idle], got %v", log)
	}

	m.Send(fetch)
	expected := []string{"enter:idle", "exit:idle", "enter:loading"}
	if len(log) != len(expected) {
		t.Fatalf("expected %v, got %v", expected, log)
	}
	for i, v := range expected {
		if log[i] != v {
			t.Fatalf("log[%d]: expected %q, got %q", i, v, log[i])
		}
	}
}

func TestReset(t *testing.T) {
	m := New(basicConfig())
	m.Send(fetch)
	m.Send(resolve)

	if m.State() != success {
		t.Fatalf("expected success, got %v", m.State())
	}

	m.Reset()
	if m.State() != idle {
		t.Fatalf("expected idle after reset, got %v", m.State())
	}
	if m.Context().Data != "" {
		t.Fatalf("expected empty data after reset, got %q", m.Context().Data)
	}
}

func TestSnapshot(t *testing.T) {
	m := New(basicConfig())
	m.Send(fetch)
	m.Send(resolve)

	snap := m.Snapshot()
	if snap.State != success {
		t.Fatalf("snap state: expected success, got %v", snap.State)
	}
	if snap.Context.Data != "done" {
		t.Fatalf("snap ctx.Data: expected 'done', got %q", snap.Context.Data)
	}
}

func TestRestoreFromSnapshot(t *testing.T) {
	cfg := basicConfig()
	snap := Snapshot[tState, tCtx]{
		State:   failure,
		Context: tCtx{Retries: 2, Data: "restored"},
	}

	m := NewFromSnapshot(cfg, snap)
	if m.State() != failure {
		t.Fatalf("expected failure, got %v", m.State())
	}
	if m.Context().Data != "restored" {
		t.Fatalf("expected 'restored', got %q", m.Context().Data)
	}
}

func TestTransitionCallback(t *testing.T) {
	m := New(basicConfig())

	var infos []TransitionInfo[tState, tEvent]
	unsub := m.OnTransition(func(info TransitionInfo[tState, tEvent]) {
		infos = append(infos, info)
	})

	m.Send(fetch)
	m.Send(resolve)

	if len(infos) != 2 {
		t.Fatalf("expected 2 transition events, got %d", len(infos))
	}
	if infos[0].From != idle || infos[0].To != loading || infos[0].Event != fetch {
		t.Fatalf("unexpected first transition: %+v", infos[0])
	}

	unsub()
	m.Send(reset)
	if len(infos) != 2 {
		t.Fatal("callback should not fire after unsub")
	}
}

func TestGuardBlockCallback(t *testing.T) {
	cfg := basicConfig()
	cfg.Context = tCtx{Retries: 3}
	m := New(cfg)
	m.Send(fetch)
	m.Send(reject)

	var blocked []TransitionInfo[tState, tEvent]
	m.OnGuardBlock(func(info TransitionInfo[tState, tEvent]) {
		blocked = append(blocked, info)
	})

	m.Send(retry)
	if len(blocked) != 1 {
		t.Fatalf("expected 1 guard-block event, got %d", len(blocked))
	}
	if blocked[0].Event != retry {
		t.Fatalf("expected retry event, got %v", blocked[0].Event)
	}
}

func TestNoTransitionFromTerminalState(t *testing.T) {
	m := New(basicConfig())
	m.Send(lock)

	if m.State() != locked {
		t.Fatalf("expected locked, got %v", m.State())
	}

	_, err := m.Send(fetch)
	if err != ErrInvalidEvent {
		t.Fatalf("expected ErrInvalidEvent from terminal state, got %v", err)
	}
}

func TestConcurrentSend(t *testing.T) {
	// Simple concurrency smoke test. Multiple goroutines send events;
	// the machine must never panic or corrupt state.
	cfg := Config[tState, tEvent, tCtx]{
		Initial: idle,
		Context: tCtx{},
		States: map[tState]StateConfig[tState, tEvent, tCtx]{
			idle: {
				On: map[tEvent]Transition[tState, tEvent, tCtx]{
					fetch: {Target: loading},
				},
			},
			loading: {
				On: map[tEvent]Transition[tState, tEvent, tCtx]{
					resolve: {Target: idle},
				},
			},
		},
	}

	m := New(cfg)
	var wg sync.WaitGroup
	for i := 0; i < 100; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			m.Send(fetch)
			m.Send(resolve)
		}()
	}
	wg.Wait()

	// Just verify the machine is still in a valid state.
	s := m.State()
	if s != idle && s != loading {
		t.Fatalf("unexpected state %v after concurrent sends", s)
	}
}
