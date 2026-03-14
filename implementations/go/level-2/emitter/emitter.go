// Package emitter provides a thread-safe event emitter (pub/sub).
//
// Handlers are called synchronously in registration order when Emit is called.
// Panics in individual handlers are recovered via safeCall so that remaining
// handlers still execute. Recovered panics are silently discarded; if you need
// panic reporting, wrap your handler with your own recover logic.
//
// Limitations:
//   - Handlers run synchronously; a slow handler delays subsequent ones.
//   - Panics inside handlers are recovered but not reported (fire-and-forget).
//   - Off with a specific handler uses an internal ID lookup. Because Go
//     functions are not comparable, Off(event, fn) finds the handler by
//     matching the registration ID assigned during the On call that returned
//     the same function pointer. For reliable removal, prefer the unsubscribe
//     function returned by On.
package emitter

import (
	"reflect"
	"sync"
)

// HandlerFunc is the type for event handler callbacks.
type HandlerFunc func(data any)

type entry struct {
	id int
	fn HandlerFunc
}

// Emitter is the core event hub.
type Emitter struct {
	mu       sync.RWMutex
	handlers map[string][]entry
	nextID   int
}

// NewEmitter creates a ready-to-use Emitter.
func NewEmitter() *Emitter {
	return &Emitter{handlers: make(map[string][]entry)}
}

// On registers handler for event and returns an unsubscribe function.
func (e *Emitter) On(event string, handler HandlerFunc) func() {
	e.mu.Lock()
	id := e.nextID
	e.nextID++
	e.handlers[event] = append(e.handlers[event], entry{id, handler})
	e.mu.Unlock()

	return func() { e.offByID(event, id) }
}

// Once registers a handler that fires exactly once, then auto-unsubscribes.
func (e *Emitter) Once(event string, handler HandlerFunc) {
	var unsub func()
	wrapper := HandlerFunc(func(data any) {
		unsub()
		handler(data)
	})
	unsub = e.On(event, wrapper)
}

// Off removes handlers for event.
// With no fn argument (or nil), all handlers for the event are removed.
// With a fn argument, the handler is matched by function pointer identity
// using reflect.ValueOf. For reliable single-handler removal, prefer the
// unsubscribe function returned by On.
func (e *Emitter) Off(event string, fn ...HandlerFunc) {
	e.mu.Lock()
	defer e.mu.Unlock()
	if len(fn) == 0 || fn[0] == nil {
		delete(e.handlers, event)
		return
	}
	target := reflect.ValueOf(fn[0]).Pointer()
	entries := e.handlers[event]
	kept := make([]entry, 0, len(entries))
	for _, en := range entries {
		if reflect.ValueOf(en.fn).Pointer() != target {
			kept = append(kept, en)
		}
	}
	e.handlers[event] = kept
}

func (e *Emitter) offByID(event string, id int) {
	e.mu.Lock()
	defer e.mu.Unlock()
	entries := e.handlers[event]
	kept := entries[:0]
	for _, en := range entries {
		if en.id != id {
			kept = append(kept, en)
		}
	}
	e.handlers[event] = kept
}

// Emit dispatches data to all handlers registered for event (and wildcard "*").
// Panics inside individual handlers are recovered so all handlers run.
// Wildcard handlers receive (event string, data any) packed as []any{event, data}.
func (e *Emitter) Emit(event string, data any) {
	e.mu.RLock()
	regular := make([]HandlerFunc, len(e.handlers[event]))
	for i, en := range e.handlers[event] {
		regular[i] = en.fn
	}
	wildcards := make([]HandlerFunc, len(e.handlers["*"]))
	for i, en := range e.handlers["*"] {
		wildcards[i] = en.fn
	}
	e.mu.RUnlock()

	for _, fn := range regular {
		safeCall(fn, data)
	}
	// Wildcard handlers receive (event, data) — we pass them as []any{event, data}
	// but the spec says: e.on("*", (event, data) => log.push(event))
	// In Go we represent that as the handler receiving a []any{event, data}.
	for _, fn := range wildcards {
		safeCall(fn, []any{event, data})
	}
}

func safeCall(fn HandlerFunc, data any) {
	defer func() { recover() }() //nolint:errcheck
	fn(data)
}

// Listeners returns a snapshot of the handler functions for event.
func (e *Emitter) Listeners(event string) []HandlerFunc {
	e.mu.RLock()
	defer e.mu.RUnlock()
	entries := e.handlers[event]
	out := make([]HandlerFunc, len(entries))
	for i, en := range entries {
		out[i] = en.fn
	}
	return out
}

// Clear removes all handlers for all events.
func (e *Emitter) Clear() {
	e.mu.Lock()
	defer e.mu.Unlock()
	e.handlers = make(map[string][]entry)
}
