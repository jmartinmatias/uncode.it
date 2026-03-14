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

// WithMaxRetries sets handler retry count.
func WithMaxRetries(n int) Option {
	return func(b *EventBus) { b.maxRetries = n }
}

// WithDeadLetter enables dead-letter capture.
func WithDeadLetter(enabled bool) Option {
	return func(b *EventBus) { b.deadLetterEnabled = enabled }
}

// EventBus is a topic-based publish/subscribe event system.
type EventBus struct {
	mu sync.RWMutex

	subscriptions map[string][]*subscription // topic -> handlers
	persistent    bool
	maxRetries    int
	deadLetterEnabled bool

	// Event log persistence using L3 store.
	eventStore *store.Store[[]Event]

	// Dead letter queue
	deadLetterMu sync.Mutex
	deadLetters  []Event

	// Meta-event listeners
	metaMu    sync.RWMutex
	metaListeners map[string][]metaListenerEntry
	nextMetaID int

	nextSubID int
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
		b.eventStore = store.New([]Event(nil))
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
			for _, s := range subs {
				if s.once && atomic.LoadInt32(&s.fired) == 1 {
					continue
				}
				handlers = append(handlers, s)
			}
		}
	}
	b.mu.Unlock()

	// Execute handlers asynchronously (fan-out).
	var wg sync.WaitGroup
	for _, h := range handlers {
		h := h
		wg.Add(1)
		go func() {
			defer wg.Done()
			b.executeHandler(h, event)
		}()
	}

	// Wait for all handlers to complete.
	wg.Wait()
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
	defer unsub()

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
		b.mu.RLock()
		var handlers []*subscription
		for pattern, subs := range b.subscriptions {
			if matchTopic(pattern, e.Topic) {
				handlers = append(handlers, subs...)
			}
		}
		b.mu.RUnlock()

		for _, h := range handlers {
			b.executeHandler(h, e)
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
			if s.once {
				atomic.StoreInt32(&s.fired, 1)
			}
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
	if pattern == topic {
		return true
	}

	// Wildcard matching
	if strings.Contains(pattern, "*") {
		patParts := strings.Split(pattern, ".")
		topicParts := strings.Split(topic, ".")

		if len(patParts) != len(topicParts) {
			return false
		}

		for i, pp := range patParts {
			if pp == "*" {
				continue
			}
			if pp != topicParts[i] {
				return false
			}
		}
		return true
	}

	return false
}

func generateEventID() string {
	b := make([]byte, 8)
	rand.Read(b)
	return hex.EncodeToString(b)
}
