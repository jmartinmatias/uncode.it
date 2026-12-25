// Package eventbus provides an application-wide event system with topic-based
// pub/sub, wildcard subscriptions, persistence, replay, request-reply, and
// dead-letter handling. It composes L3 primitives: store (event log persistence).
//
// DEVIATION: Rather than importing L3 queue/router/worker directly, the event bus
// uses Go-native channels and goroutines for async handler execution and routing.
// This is more natural for Go's concurrency model. The L3 store is used for event
// log persistence. Wildcard matching uses Go string pattern matching rather than
// the L3 router's path-param extraction.
package eventbus

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"fmt"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/store"
)

// Event is an immutable event record.
type Event struct {
	ID        string    `json:"id"`
	Topic     string    `json:"topic"`
	Payload   any       `json:"payload"`
	Timestamp time.Time `json:"timestamp"`
}

// HandlerFunc processes an event.
type HandlerFunc func(Event) error

// Option configures an EventBus.
type Option func(*EventBus)

// WithPersistence enables event persistence for replay.
func WithPersistence(enabled bool) Option {
	return func(b *EventBus) { b.persistent = enabled }
}

// WithMaxRetries sets handler retry count. Less than 0 is 0: a handler is always tried once.
func WithMaxRetries(n int) Option {
	return func(b *EventBus) { b.maxRetries = max(n, 0) }
}

// WithDeadLetter enables dead-letter capture.
func WithDeadLetter(enabled bool) Option {
	return func(b *EventBus) { b.deadLetterEnabled = enabled }
}

// EventBus is a topic-based publish/subscribe event system.
type EventBus struct {
	mu sync.RWMutex

	subscriptions     map[string][]*subscription // topic -> handlers
	persistent        bool
	maxRetries        int
	deadLetterEnabled bool

	// Event log persistence using L3 store.
	eventStore *store.Store[[]Event]

	// Dead letter queue
	deadLetterMu sync.Mutex
	deadLetters  []Event

	// Meta-event listeners
	metaMu        sync.RWMutex
	metaListeners map[string][]metaListenerEntry
	nextMetaID    int

	nextSubID int

	pendingMu sync.Mutex
	pending   int           // deliveries queued and not yet ended
	idle      chan struct{} // closed when pending is 0 again; nil when nobody waits
}

type metaListenerEntry struct {
	id int
	fn func(any)
}

type subscription struct {
	id      int
	pattern string // original pattern (may contain wildcards)
	handler HandlerFunc
	once    bool
	fired   int32 // atomic: 0 = not fired, 1 = fired

	mu      sync.Mutex
	mailbox []letter
	running bool
}

// New creates an EventBus with the given options.
func New(opts ...Option) *EventBus {
	b := &EventBus{
		subscriptions: make(map[string][]*subscription),
		maxRetries:    3,
		metaListeners: make(map[string][]metaListenerEntry),
	}
	for _, o := range opts {
		o(b)
	}

	// Initialize L3 store for event log persistence.
	if b.persistent {
		// One state, no undo history (29 Nov 2026): the store kept every past state by default, and each change copied the whole value, so memory grew with the square of the changes (4,000 events took 98 MB).
		b.eventStore = store.New([]Event(nil), store.WithMaxHistory[[]Event](1))
	}

	return b
}

// Publish sends an event to all matching subscribers asynchronously.
func (b *EventBus) Publish(topic string, payload any) {
	event := Event{
		ID:        generateEventID(),
		Topic:     topic,
		Payload:   payload,
		Timestamp: time.Now(),
	}

	// Persist event using L3 store.
	if b.persistent && b.eventStore != nil {
		b.eventStore.Update(func(log []Event) []Event {
			return append(log, event)
		})
	}

	b.emitMeta("publish", event)

	// Find matching handlers.
	b.mu.Lock()
	var handlers []*subscription
	for pattern, subs := range b.subscriptions {
		if matchTopic(pattern, topic) {
			handlers = append(handlers, b.takers(pattern, subs)...)
		}
	}
	b.mu.Unlock()

	// Each subscription has a mailbox and gets its events one after another, in the order
	// published. Publish does not wait for them, as the spec says (until 29 Nov 2026 it waited for
	// every handler); Flush waits.
	for _, h := range handlers {
		b.deliver(h, event, nil)
	}
}

// takers gives the subscriptions of a pattern that get the next event. A one-event subscription takes
// the first event that matches, whatever its handler then does (until 29 Nov 2026 it stayed until a
// delivery succeeded, so a failing one got every later event too), and goes. The caller holds b.mu.
// Until 25 Dec 2026 it stayed in the list for ever, passed over at every later event.
func (b *EventBus) takers(pattern string, subs []*subscription) (takers []*subscription) {
	var stay []*subscription
	for _, s := range subs {
		if !s.once {
			stay = append(stay, s)
		} else if !atomic.CompareAndSwapInt32(&s.fired, 0, 1) {
			continue
		}
		takers = append(takers, s)
	}
	if len(stay) < len(subs) {
		b.subscriptions[pattern] = stay
	}
	return takers
}

type letter struct {
	event Event
	done  *sync.WaitGroup
}

func (b *EventBus) deliver(s *subscription, event Event, done *sync.WaitGroup) {
	b.pendingMu.Lock()
	b.pending++
	b.pendingMu.Unlock()
	if done != nil {
		done.Add(1)
	}
	s.mu.Lock()
	s.mailbox = append(s.mailbox, letter{event, done})
	start := !s.running
	s.running = true
	s.mu.Unlock()
	if start {
		go b.drain(s)
	}
}

func (b *EventBus) drain(s *subscription) {
	for {
		s.mu.Lock()
		if len(s.mailbox) == 0 {
			s.running = false
			s.mu.Unlock()
			return
		}
		l := s.mailbox[0]
		s.mailbox = s.mailbox[1:]
		s.mu.Unlock()
		b.executeHandler(s, l.event)
		if l.done != nil {
			l.done.Done()
		}
		b.pendingMu.Lock()
		if b.pending--; b.pending == 0 && b.idle != nil {
			close(b.idle)
			b.idle = nil
		}
		b.pendingMu.Unlock()
	}
}

// Flush waits until every delivery started so far has ended (added 29 Nov 2026). Until 25 Dec 2026 it
// was a WaitGroup's Wait, which ends the whole program when a Publish comes as it wakes.
func (b *EventBus) Flush() {
	b.pendingMu.Lock()
	if b.pending == 0 {
		b.pendingMu.Unlock()
		return
	}
	if b.idle == nil {
		b.idle = make(chan struct{})
	}
	idle := b.idle
	b.pendingMu.Unlock()
	<-idle
}

// Subscribe registers a handler for a topic pattern. Supports wildcards: "user.*".
// Returns an unsubscribe function.
func (b *EventBus) Subscribe(topic string, handler HandlerFunc) func() {
	b.mu.Lock()
	id := b.nextSubID
	b.nextSubID++
	s := &subscription{id: id, pattern: topic, handler: handler}
	b.subscriptions[topic] = append(b.subscriptions[topic], s)
	b.mu.Unlock()

	return func() {
		b.mu.Lock()
		defer b.mu.Unlock()
		subs := b.subscriptions[topic]
		for i, sub := range subs {
			if sub.id == id {
				b.subscriptions[topic] = append(subs[:i], subs[i+1:]...)
				break
			}
		}
	}
}

// SubscribeOnce registers a handler that fires only once.
func (b *EventBus) SubscribeOnce(topic string, handler HandlerFunc) func() {
	b.mu.Lock()
	id := b.nextSubID
	b.nextSubID++
	s := &subscription{id: id, pattern: topic, handler: handler, once: true}
	b.subscriptions[topic] = append(b.subscriptions[topic], s)
	b.mu.Unlock()

	return func() {
		b.mu.Lock()
		defer b.mu.Unlock()
		subs := b.subscriptions[topic]
		for i, sub := range subs {
			if sub.id == id {
				b.subscriptions[topic] = append(subs[:i], subs[i+1:]...)
				break
			}
		}
	}
}

// Request implements request-reply: publishes an event and waits for a response.
func (b *EventBus) Request(ctx context.Context, topic string, payload any, timeout time.Duration) (any, error) {
	replyTopic := topic + ".reply." + generateEventID()
	resultCh := make(chan any, 1)

	unsub := b.SubscribeOnce(replyTopic, func(e Event) error {
		resultCh <- e.Payload
		return nil
	})
	defer func() {
		unsub()
		// Nobody else uses this topic. Until 25 Dec 2026 its empty entry stayed, one for each request, and
		// every Publish looked through them all.
		b.mu.Lock()
		if len(b.subscriptions[replyTopic]) == 0 {
			delete(b.subscriptions, replyTopic)
		}
		b.mu.Unlock()
	}()

	// Include reply topic in the payload.
	b.Publish(topic, map[string]any{
		"payload":    payload,
		"replyTopic": replyTopic,
	})

	timeoutCtx, cancel := context.WithTimeout(ctx, timeout)
	defer cancel()

	select {
	case result := <-resultCh:
		return result, nil
	case <-timeoutCtx.Done():
		if err := ctx.Err(); err != nil { // the caller gave up; it was not the time limit
			return nil, fmt.Errorf("request on topic %q: %w", topic, err)
		}
		return nil, fmt.Errorf("request timeout on topic %q", topic)
	}
}

// Reply sends a response to a request-reply interaction.
func (b *EventBus) Reply(replyTopic string, payload any) {
	b.Publish(replyTopic, payload)
}

// Replay re-emits historical events to current subscribers.
func (b *EventBus) Replay(topic string, from, to time.Time) {
	if !b.persistent || b.eventStore == nil {
		return
	}

	eventLog := b.eventStore.Get()
	var events []Event
	for _, e := range eventLog {
		if !matchTopic(topic, e.Topic) {
			continue
		}
		if !from.IsZero() && e.Timestamp.Before(from) {
			continue
		}
		if !to.IsZero() && e.Timestamp.After(to) {
			continue
		}
		events = append(events, e)
	}

	for _, e := range events {
		// As published: a one-event subscription takes one. (Until 25 Dec 2026 it got every replayed
		// event, even when it had had its own.)
		b.mu.Lock()
		var handlers []*subscription
		for pattern, subs := range b.subscriptions {
			if matchTopic(pattern, e.Topic) {
				handlers = append(handlers, b.takers(pattern, subs)...)
			}
		}
		b.mu.Unlock()

		for _, h := range handlers {
			b.deliver(h, e, nil)
		}
	}
}

// History returns the last N events for a topic (or all if limit <= 0).
func (b *EventBus) History(topic string, limit int) []Event {
	if !b.persistent || b.eventStore == nil {
		return nil
	}

	eventLog := b.eventStore.Get()

	var events []Event
	for _, e := range eventLog {
		if matchTopic(topic, e.Topic) {
			events = append(events, e)
		}
	}

	if limit > 0 && len(events) > limit {
		events = events[len(events)-limit:]
	}
	return events
}

// Topics returns all known topics.
func (b *EventBus) Topics() []string {
	seen := make(map[string]bool)

	if b.persistent && b.eventStore != nil {
		eventLog := b.eventStore.Get()
		for _, e := range eventLog {
			seen[e.Topic] = true
		}
	}

	b.mu.RLock()
	for topic := range b.subscriptions {
		seen[topic] = true
	}
	b.mu.RUnlock()

	topics := make([]string, 0, len(seen))
	for t := range seen {
		topics = append(topics, t)
	}
	return topics
}

// DeadLetters returns events that failed handler delivery.
func (b *EventBus) DeadLetters() []Event {
	b.deadLetterMu.Lock()
	defer b.deadLetterMu.Unlock()
	out := make([]Event, len(b.deadLetters))
	copy(out, b.deadLetters)
	return out
}

// On registers a meta-event listener. Returns unsubscribe function.
// Meta-events: "publish", "deliver", "dead-letter", "error"
func (b *EventBus) On(event string, fn func(any)) func() {
	b.metaMu.Lock()
	id := b.nextMetaID
	b.nextMetaID++
	b.metaListeners[event] = append(b.metaListeners[event], metaListenerEntry{id: id, fn: fn})
	b.metaMu.Unlock()
	return func() {
		b.metaMu.Lock()
		defer b.metaMu.Unlock()
		ls := b.metaListeners[event]
		for i, entry := range ls {
			if entry.id == id {
				b.metaListeners[event] = append(ls[:i], ls[i+1:]...)
				break
			}
		}
	}
}

func (b *EventBus) emitMeta(event string, data any) {
	b.metaMu.RLock()
	entries := make([]metaListenerEntry, len(b.metaListeners[event]))
	copy(entries, b.metaListeners[event])
	b.metaMu.RUnlock()
	for _, entry := range entries {
		func() {
			defer func() { recover() }()
			entry.fn(data)
		}()
	}
}

func (b *EventBus) executeHandler(s *subscription, event Event) {
	var lastErr error
	maxAttempts := b.maxRetries + 1

	for attempt := 0; attempt < maxAttempts; attempt++ {
		err := func() (retErr error) {
			defer func() {
				if r := recover(); r != nil {
					retErr = fmt.Errorf("handler panic: %v", r)
				}
			}()
			return s.handler(event)
		}()

		if err == nil {
			b.emitMeta("deliver", event)
			return
		}
		lastErr = err
	}

	// All retries exhausted — dead letter.
	if b.deadLetterEnabled {
		b.deadLetterMu.Lock()
		b.deadLetters = append(b.deadLetters, event)
		b.deadLetterMu.Unlock()
		b.emitMeta("dead-letter", event)
	}
	b.emitMeta("error", map[string]any{"event": event, "error": lastErr})
}

// matchTopic checks if a concrete topic matches a pattern.
// Supports "*" wildcard: "user.*" matches "user.created", "user.deleted".
func matchTopic(pattern, topic string) bool {
	// Part by part between dots: "*" is exactly one part, "**" one part or more, a part a star
	// stands for is never empty, any other text is literal; as Python and TypeScript now do (until
	// 29 Nov 2026 Go had no "**", and "*" also took an empty part).
	return matchParts(strings.Split(pattern, "."), strings.Split(topic, "."))
}

// matchParts works the answer out from the ends backwards, one row of answers per pattern part, so
// the work is the two lengths multiplied. (6 Dec 2026: it tried every way of sharing the parts out
// among the "**"s, one after another, so a pattern of many "**" against a long topic that did not
// match took seconds. The answers are the same.)
func matchParts(ps, ts []string) bool {
	m := len(ts)
	// row[j]: do the pattern parts from here on match the topic parts from j on?
	row := make([]bool, m+1)
	row[m] = true
	for i := len(ps) - 1; i >= 0; i-- {
		above := row
		row = make([]bool, m+1)
		for j := m - 1; j >= 0; j-- {
			switch ps[i] {
			case "**":
				row[j] = ts[j] != "" && (above[j+1] || row[j+1])
			case "*":
				row[j] = ts[j] != "" && above[j+1]
			default:
				row[j] = ps[i] == ts[j] && above[j+1]
			}
		}
	}
	return row[0]
}

func generateEventID() string {
	b := make([]byte, 8)
	rand.Read(b)
	return hex.EncodeToString(b)
}
