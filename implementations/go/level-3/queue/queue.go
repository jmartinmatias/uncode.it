// Package queue implements a thread-safe in-memory message queue with FIFO ordering,
// multiple consumers (round-robin dispatch), retry with delay, dead-letter queue,
// pause/resume flow control, and event callbacks.
package queue

import (
	"context"
	"sync"
	"time"
)

// HandlerFunc processes a single message. Return an error to trigger retry.
type HandlerFunc[T any] func(item T) error

// EventFunc is called when a queue event occurs.
type EventFunc func(data any)

// Options configures a Queue.
type Options struct {
	MaxSize       int           // 0 means unbounded
	MaxRetries    int           // default 3
	RetryDelay    time.Duration // default 1s
}

type message[T any] struct {
	item    T
	retries int
}

type consumer[T any] struct {
	handler HandlerFunc[T]
}

// Queue is a generic, thread-safe, in-memory message queue.
type Queue[T any] struct {
	mu         sync.Mutex
	items      []message[T]
	deadLetter []T
	consumers  []*consumer[T]
	nextCon    int // round-robin index
	paused     bool
	opts       Options

	// Event handlers
	eventMu  sync.RWMutex
	handlers map[string][]EventFunc

	// Processing coordination
	processing bool
	notify     chan struct{} // signals new work available

	// Drain support
	drainMu   sync.Mutex
	drainChs  []chan struct{}

	closed bool
	wg     sync.WaitGroup
}

// EnqueueEvent is emitted on push.
type EnqueueEvent[T any] struct {
	Item T
}

// DequeueEvent is emitted on successful consumption.
type DequeueEvent[T any] struct {
	Item T
}

// RetryEvent is emitted when a message is retried.
type RetryEvent[T any] struct {
	Item    T
	Attempt int
}

// DeadLetterEvent is emitted when a message is moved to the dead-letter queue.
type DeadLetterEvent[T any] struct {
	Item T
}

// New creates a Queue with the given options. Pass nil for defaults.
func New[T any](opts *Options) *Queue[T] {
	o := Options{
		MaxRetries: 3,
		RetryDelay: time.Second,
	}
	if opts != nil {
		if opts.MaxRetries > 0 {
			o.MaxRetries = opts.MaxRetries
		}
		if opts.RetryDelay > 0 {
			o.RetryDelay = opts.RetryDelay
		}
		o.MaxSize = opts.MaxSize
	}
	q := &Queue[T]{
		opts:     o,
		handlers: make(map[string][]EventFunc),
		notify:   make(chan struct{}, 1),
	}
	return q
}

// Push adds a message to the queue. If MaxSize > 0 and the queue is full,
// Push returns false (backpressure); otherwise returns true.
func (q *Queue[T]) Push(item T) bool {
	q.mu.Lock()
	if q.opts.MaxSize > 0 && len(q.items) >= q.opts.MaxSize {
		q.mu.Unlock()
		return false
	}
	q.items = append(q.items, message[T]{item: item})
	q.mu.Unlock()

	q.emit("enqueue", item)
	q.poke()
	return true
}

// PushBatch adds multiple messages. Returns false if any are rejected due to MaxSize.
func (q *Queue[T]) PushBatch(items []T) bool {
	q.mu.Lock()
	if q.opts.MaxSize > 0 && len(q.items)+len(items) > q.opts.MaxSize {
		q.mu.Unlock()
		return false
	}
	for _, item := range items {
		q.items = append(q.items, message[T]{item: item})
	}
	q.mu.Unlock()

	for _, item := range items {
		q.emit("enqueue", item)
	}
	q.poke()
	return true
}

// Consume registers a consumer handler and returns an unsubscribe function.
// The handler is called with one message at a time.
func (q *Queue[T]) Consume(handler HandlerFunc[T]) func() {
	q.mu.Lock()
	c := &consumer[T]{handler: handler}
	q.consumers = append(q.consumers, c)

	// Start processing loop if not already running.
	if !q.processing {
		q.processing = true
		q.wg.Add(1)
		go q.processLoop()
	}
	q.mu.Unlock()

	q.poke()

	return func() {
		q.mu.Lock()
		defer q.mu.Unlock()
		for i, cc := range q.consumers {
			if cc == c {
				q.consumers = append(q.consumers[:i], q.consumers[i+1:]...)
				if q.nextCon >= len(q.consumers) && len(q.consumers) > 0 {
					q.nextCon = 0
				}
				break
			}
		}
	}
}

// Pause stops consumption. Messages accumulate but are not dispatched.
func (q *Queue[T]) Pause() {
	q.mu.Lock()
	q.paused = true
	q.mu.Unlock()
}

// Resume restarts consumption.
func (q *Queue[T]) Resume() {
	q.mu.Lock()
	q.paused = false
	q.mu.Unlock()
	q.poke()
}

// Size returns the number of pending messages.
func (q *Queue[T]) Size() int {
	q.mu.Lock()
	defer q.mu.Unlock()
	return len(q.items)
}

// DeadLetters returns a copy of messages that exhausted retries.
func (q *Queue[T]) DeadLetters() []T {
	q.mu.Lock()
	defer q.mu.Unlock()
	cp := make([]T, len(q.deadLetter))
	copy(cp, q.deadLetter)
	return cp
}

// Peek returns the next message without consuming it. Returns the zero value
// and false if the queue is empty.
func (q *Queue[T]) Peek() (T, bool) {
	q.mu.Lock()
	defer q.mu.Unlock()
	if len(q.items) == 0 {
		var zero T
		return zero, false
	}
	return q.items[0].item, true
}

// Clear removes all pending messages (does not affect dead-letter queue).
func (q *Queue[T]) Clear() {
	q.mu.Lock()
	q.items = nil
	q.mu.Unlock()
}

// Drain blocks until the queue is empty or the context is cancelled.
func (q *Queue[T]) Drain(ctx context.Context) error {
	q.mu.Lock()
	if len(q.items) == 0 {
		q.mu.Unlock()
		q.emit("drain", nil)
		return nil
	}
	ch := make(chan struct{})
	q.drainMu.Lock()
	q.drainChs = append(q.drainChs, ch)
	q.drainMu.Unlock()
	q.mu.Unlock()

	q.poke()

	select {
	case <-ch:
		return nil
	case <-ctx.Done():
		return ctx.Err()
	}
}

// On registers an event handler. Events: "enqueue", "dequeue", "retry", "dead-letter", "drain".
func (q *Queue[T]) On(event string, fn EventFunc) func() {
	q.eventMu.Lock()
	q.handlers[event] = append(q.handlers[event], fn)
	idx := len(q.handlers[event]) - 1
	q.eventMu.Unlock()

	var once sync.Once
	return func() {
		once.Do(func() {
			q.eventMu.Lock()
			defer q.eventMu.Unlock()
			hs := q.handlers[event]
			if idx < len(hs) {
				q.handlers[event] = append(hs[:idx], hs[idx+1:]...)
			}
		})
	}
}

// Close stops the processing loop. After Close, no more messages will be consumed.
func (q *Queue[T]) Close() {
	q.mu.Lock()
	q.closed = true
	q.mu.Unlock()
	q.poke()
	q.wg.Wait()
}

func (q *Queue[T]) emit(event string, data any) {
	q.eventMu.RLock()
	hs := make([]EventFunc, len(q.handlers[event]))
	copy(hs, q.handlers[event])
	q.eventMu.RUnlock()

	for _, fn := range hs {
		func() {
			defer func() { recover() }()
			fn(data)
		}()
	}
}

func (q *Queue[T]) poke() {
	select {
	case q.notify <- struct{}{}:
	default:
	}
}

func (q *Queue[T]) processLoop() {
	defer q.wg.Done()
	for {
		<-q.notify

		for {
			q.mu.Lock()
			if q.closed {
				q.mu.Unlock()
				return
			}
			if q.paused || len(q.items) == 0 || len(q.consumers) == 0 {
				q.mu.Unlock()
				break
			}

			msg := q.items[0]
			q.items = q.items[1:]
			idx := q.nextCon % len(q.consumers)
			c := q.consumers[idx]
			q.nextCon = (q.nextCon + 1) % len(q.consumers)
			q.mu.Unlock()

			err := func() (retErr error) {
				defer func() {
					if r := recover(); r != nil {
						retErr = &panicError{v: r}
					}
				}()
				return c.handler(msg.item)
			}()

			if err != nil {
				msg.retries++
				if msg.retries > q.opts.MaxRetries {
					q.mu.Lock()
					q.deadLetter = append(q.deadLetter, msg.item)
					q.mu.Unlock()
					q.emit("dead-letter", msg.item)
				} else {
					q.emit("retry", msg.item)
					// Schedule retry after delay in a goroutine to not block processing.
					go func(m message[T]) {
						time.Sleep(q.opts.RetryDelay)
						q.mu.Lock()
						q.items = append(q.items, m)
						q.mu.Unlock()
						q.poke()
					}(msg)
				}
			} else {
				q.emit("dequeue", msg.item)
			}

			// Check if queue is empty and notify drain waiters.
			q.mu.Lock()
			empty := len(q.items) == 0
			q.mu.Unlock()
			if empty {
				q.notifyDrain()
			}
		}
	}
}

func (q *Queue[T]) notifyDrain() {
	q.drainMu.Lock()
	chs := q.drainChs
	q.drainChs = nil
	q.drainMu.Unlock()

	for _, ch := range chs {
		close(ch)
	}
	if len(chs) > 0 {
		q.emit("drain", nil)
	}
}

type panicError struct {
	v any
}

func (e *panicError) Error() string {
	return "handler panicked"
}
