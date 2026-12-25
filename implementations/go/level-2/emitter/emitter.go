// Package emitter provides a thread-safe event emitter (pub/sub).
//
// Handlers are called synchronously in registration order. Panics in
// individual handlers are recovered so remaining handlers still execute.
// Recovered panics are silently discarded; wrap your handler with your
// own recover logic if you need panic reporting.
package emitter

import (
	"reflect"
	"runtime"
	"strings"
	"sync"
	"unsafe"
)

// HandlerFunc is the callback signature for event handlers.
type HandlerFunc func(data any)

type entry struct {
	id   int
	fn   HandlerFunc
	orig HandlerFunc // for Once: the handler the caller gave, so Off can find it
}

// Emitter is a thread-safe event hub. The zero value is not usable;
// create one with NewEmitter.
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
// Handlers are invoked in registration order.
func (e *Emitter) On(event string, handler HandlerFunc) func() {
	e.mu.Lock()
	id := e.nextID
	e.nextID++
	e.handlers[event] = append(e.handlers[event], entry{id: id, fn: handler})
	e.mu.Unlock()

	var once sync.Once
	return func() {
		once.Do(func() { e.offByID(event, id) })
	}
}

// Once registers a handler that fires exactly once, then auto-unsubscribes.
func (e *Emitter) Once(event string, handler HandlerFunc) {
	var fired sync.Once
	var id int
	wrapper := HandlerFunc(func(data any) {
		// Unsubscribe first, and run at most once even when emits overlap.
		fired.Do(func() {
			e.offByID(event, id)
			handler(data)
		})
	})
	e.mu.Lock()
	id = e.nextID
	e.nextID++
	e.handlers[event] = append(e.handlers[event], entry{id: id, fn: wrapper, orig: handler})
	e.mu.Unlock()
}

// Off removes handlers for event.
// With no argument (or nil), all handlers for the event are removed.
// With a handler argument, every subscription of that very function is removed, and
// nobody else's: closures of a loop are told apart, and so is one method of two objects.
//
// A method taken through a pointer (p.Handle) may be written again for Off. Any other
// function that is made anew is another function to Off, which then removes nothing: a
// closure, a method with a value receiver (v.Handle), a method taken through an interface
// or inside a generic function. Keep such a function in a variable and give the same one
// to On and Off, or use the unsubscribe function returned by On.
func (e *Emitter) Off(event string, fn ...HandlerFunc) {
	e.mu.Lock()
	defer e.mu.Unlock()

	if len(fn) == 0 || fn[0] == nil {
		delete(e.handlers, event)
		return
	}

	entries := e.handlers[event]
	kept := make([]entry, 0, len(entries))
	for _, en := range entries {
		// orig: a handler registered with Once is kept inside a wrapper
		if !same(fn[0], en.fn) && !(en.orig != nil && same(fn[0], en.orig)) {
			kept = append(kept, en)
		}
	}
	if len(kept) == 0 {
		delete(e.handlers, event)
	} else {
		e.handlers[event] = kept
	}
}

// same reports whether a and b are certainly one function. Go does not compare functions, and the
// code pointer that reflect gives is shared by all closures of a loop and by one method of all
// objects: until 25 Dec 2026 Off went by it, and took out the others too.
func same(a, b HandlerFunc) bool {
	x, y := valueOf(a), valueOf(b)
	if x == y {
		return true
	}
	// p.Handle is a new function value each time it is written. It captures the pointer p and nothing else.
	code := reflect.ValueOf(a).Pointer()
	return code == reflect.ValueOf(b).Pointer() && takenThroughPointer(code) && x.receiver == y.receiver
}

// funcValue is what a function value points to: its code pointer, then what it captured. receiver may
// be read only where takenThroughPointer says so.
type funcValue struct {
	code     uintptr
	receiver unsafe.Pointer
}

func valueOf(fn HandlerFunc) *funcValue { return *(**funcValue)(unsafe.Pointer(&fn)) }

// takenThroughPointer reports whether this is the code the compiler makes for p.Handle. It names that
// "pkg.(*T).Handle-fm", and for a method of a value or of an interface "pkg.T.Handle-fm".
func takenThroughPointer(code uintptr) bool {
	name, method := strings.CutSuffix(runtime.FuncForPC(code).Name(), "-fm")
	dot := strings.LastIndexByte(name, '.')
	return method && dot > 0 && name[dot-1] == ')'
}

func (e *Emitter) offByID(event string, id int) {
	e.mu.Lock()
	defer e.mu.Unlock()

	// Removed in place (29 Nov 2026): a new list for every unsubscribe made adding and then removing
	// 10,000 listeners take 1 s, and 40,000 take 16 s. Emit and Listeners work on copies, so
	// changing the list here is safe.
	entries := e.handlers[event]
	for i, en := range entries {
		if en.id == id {
			copy(entries[i:], entries[i+1:])
			entries[len(entries)-1] = entry{}
			entries = entries[:len(entries)-1]
			break
		}
	}
	if len(entries) == 0 {
		delete(e.handlers, event)
	} else {
		e.handlers[event] = entries
	}
}

// Emit dispatches data to all handlers registered for event (and wildcard "*").
// Panics inside individual handlers are recovered so all handlers run.
// Wildcard handlers receive []any{event, data}.
func (e *Emitter) Emit(event string, data any) {
	e.mu.RLock()
	regular := snapshotFns(e.handlers[event])
	var wildcards []HandlerFunc
	if event != "*" { // an event named "*" is told once, as a plain event
		wildcards = snapshotFns(e.handlers["*"])
	}
	e.mu.RUnlock()

	for _, fn := range regular {
		safeCall(fn, data)
	}
	for _, fn := range wildcards {
		safeCall(fn, []any{event, data})
	}
}

// Listeners returns a snapshot of the handler functions for event.
func (e *Emitter) Listeners(event string) []HandlerFunc {
	e.mu.RLock()
	defer e.mu.RUnlock()
	return snapshotFns(e.handlers[event])
}

// Clear removes all handlers for all events.
func (e *Emitter) Clear() {
	e.mu.Lock()
	defer e.mu.Unlock()
	e.handlers = make(map[string][]entry)
}

// snapshotFns extracts handler functions from entries.
func snapshotFns(entries []entry) []HandlerFunc {
	if len(entries) == 0 {
		return nil
	}
	fns := make([]HandlerFunc, len(entries))
	for i, en := range entries {
		fns[i] = en.fn
	}
	return fns
}

func safeCall(fn HandlerFunc, data any) {
	defer func() { recover() }() //nolint:errcheck
	fn(data)
}
