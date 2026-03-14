// Package queue implements a thread-safe in-memory message queue with FIFO ordering,
// multiple consumers (round-robin dispatch), retry with delay, dead-letter queue,
// pause/resume flow control, and typed event callbacks.
//
// NOTE: L1/retry is not used for the queue's retry mechanism. The queue uses a
// fundamentally different retry pattern: failed messages are re-enqueued after a
// fixed delay via a goroutine (time.Sleep + re-append to queue), preserving FIFO
// ordering and allowing other messages to be processed in the meantime. L1 retry's
// Retry[T] blocks the caller until all attempts complete, which would block the
// entire processing loop. The queue's per-message async retry with re-enqueue is
// an intentional architectural choice, not a reimplementation of L1 retry.
package queue

import (
	"context"
	"sync"
	"time"
)

// HandlerFunc processes a single message. Return an error to trigger retry.
type HandlerFunc[T any] func(item T) error

// EnqueueFunc is called when a message is enqueued.
type EnqueueFunc[T any] func(item T)

// DequeueFunc is called when a message is successfully consumed.
type DequeueFunc[T any] func(item T)

// RetryFunc is called when a message is retried.
type RetryFunc[T any] func(item T, attempt int)

// DeadLetterFunc is called when a message is moved to the dead-letter queue.
type DeadLetterFunc[T any] func(item T)

// DrainFunc is called when the queue is drained.
type DrainFunc func()

// Options configures a Queue.
type Options struct {
	MaxSize    int           // 0 means unbounded
	MaxRetries int           // default 3
	RetryDelay time.Duration // default 1s
}

type message[T any] struct {
	item    T
	retries int
}

type consumer[T any] struct {
	handler HandlerFunc[T]
}

type enqueueEntry[T any] struct {
	id int
	fn EnqueueFunc[T]
}

type dequeueEntry[T any] struct {
	id int
	fn DequeueFunc[T]
}

type retryEntry[T any] struct {
	id int
	fn RetryFunc[T]
}

type deadLetterEntry[T any] struct {
	id int
	fn DeadLetterFunc[T]
}

type drainEntry struct {
	id int
	fn DrainFunc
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

	// Typed event handlers
	eventMu          sync.RWMutex
	enqueueHandlers  []enqueueEntry[T]
	dequeueHandlers  []dequeueEntry[T]
	retryHandlers    []retryEntry[T]
	deadLetterHandlers []deadLetterEntry[T]
	drainHandlers    []drainEntry
	nextID           int

	// Processing coordination
	processing bool
	notify     chan struct{} // signals new work available

	// Drain support
	drainMu  sync.Mutex
	drainChs []chan struct{}

	closed bool
	wg     sync.WaitGroup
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
		opts:   o,
		notify: make(chan struct{}, 1),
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

	q.emitEnqueue(item)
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
		q.emitEnqueue(item)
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
		q.emitDrain()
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

// OnEnqueue registers a callback for enqueue events and returns an unsubscribe function.
func (q *Queue[T]) OnEnqueue(fn EnqueueFunc[T]) func() {
	q.eventMu.Lock()
	id := q.nextID
	q.nextID++
	q.enqueueHandlers = append(q.enqueueHandlers, enqueueEntry[T]{id, fn})
	q.eventMu.Unlock()

	var once sync.Once
	return func() {
		once.Do(func() {
			q.eventMu.Lock()
			defer q.eventMu.Unlock()
			kept := q.enqueueHandlers[:0]
			for _, e := range q.enqueueHandlers {
				if e.id != id {
					kept = append(kept, e)
				}
			}
			q.enqueueHandlers = kept
		})
	}
}

// OnDequeue registers a callback for dequeue events and returns an unsubscribe function.
func (q *Queue[T]) OnDequeue(fn DequeueFunc[T]) func() {
	q.eventMu.Lock()
	id := q.nextID
	q.nextID++
	q.dequeueHandlers = append(q.dequeueHandlers, dequeueEntry[T]{id, fn})
	q.eventMu.Unlock()

	var once sync.Once
	return func() {
		once.Do(func() {
			q.eventMu.Lock()
			defer q.eventMu.Unlock()
			kept := q.dequeueHandlers[:0]
			for _, e := range q.dequeueHandlers {
				if e.id != id {
					kept = append(kept, e)
				}
			}
			q.dequeueHandlers = kept
		})
	}
}

// OnRetry registers a callback for retry events and returns an unsubscribe function.
func (q *Queue[T]) OnRetry(fn RetryFunc[T]) func() {
	q.eventMu.Lock()
	id := q.nextID
	q.nextID++
	q.retryHandlers = append(q.retryHandlers, retryEntry[T]{id, fn})
	q.eventMu.Unlock()

	var once sync.Once
	return func() {
		once.Do(func() {
			q.eventMu.Lock()
			defer q.eventMu.Unlock()
			kept := q.retryHandlers[:0]
			for _, e := range q.retryHandlers {
				if e.id != id {
					kept = append(kept, e)
				}
			}
			q.retryHandlers = kept
		})
	}
}

// OnDeadLetter registers a callback for dead-letter events and returns an unsubscribe function.
func (q *Queue[T]) OnDeadLetter(fn DeadLetterFunc[T]) func() {
	q.eventMu.Lock()
	id := q.nextID
	q.nextID++
	q.deadLetterHandlers = append(q.deadLetterHandlers, deadLetterEntry[T]{id, fn})
	q.eventMu.Unlock()

	var once sync.Once
	return func() {
		once.Do(func() {
			q.eventMu.Lock()
			defer q.eventMu.Unlock()
			kept := q.deadLetterHandlers[:0]
			for _, e := range q.deadLetterHandlers {
				if e.id != id {
					kept = append(kept, e)
				}
			}
			q.deadLetterHandlers = kept
		})
	}
}

// OnDrain registers a callback for drain events and returns an unsubscribe function.
func (q *Queue[T]) OnDrain(fn DrainFunc) func() {
	q.eventMu.Lock()
	id := q.nextID
	q.nextID++
	q.drainHandlers = append(q.drainHandlers, drainEntry{id, fn})
	q.eventMu.Unlock()

	var once sync.Once
	return func() {
		once.Do(func() {
			q.eventMu.Lock()
			defer q.eventMu.Unlock()
			kept := q.drainHandlers[:0]
			for _, e := range q.drainHandlers {
				if e.id != id {
					kept = append(kept, e)
				}
			}
			q.drainHandlers = kept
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

func (q *Queue[T]) emitEnqueue(item T) {
	q.eventMu.RLock()
	hs := make([]EnqueueFunc[T], len(q.enqueueHandlers))
	for i, e := range q.enqueueHandlers {
		hs[i] = e.fn
	}
	q.eventMu.RUnlock()

	for _, fn := range hs {
		func() {
			defer func() { recover() }()
			fn(item)
		}()
	}
}

func (q *Queue[T]) emitDequeue(item T) {
	q.eventMu.RLock()
	hs := make([]DequeueFunc[T], len(q.dequeueHandlers))
	for i, e := range q.dequeueHandlers {
		hs[i] = e.fn
	}
	q.eventMu.RUnlock()

	for _, fn := range hs {
		func() {
			defer func() { recover() }()
			fn(item)
		}()
	}
}

func (q *Queue[T]) emitRetry(item T, attempt int) {
	q.eventMu.RLock()
	hs := make([]RetryFunc[T], len(q.retryHandlers))
	for i, e := range q.retryHandlers {
		hs[i] = e.fn
	}
	q.eventMu.RUnlock()

	for _, fn := range hs {
		func() {
			defer func() { recover() }()
			fn(item, attempt)
		}()
	}
}

func (q *Queue[T]) emitDeadLetter(item T) {
	q.eventMu.RLock()
	hs := make([]DeadLetterFunc[T], len(q.deadLetterHandlers))
	for i, e := range q.deadLetterHandlers {
		hs[i] = e.fn
	}
	q.eventMu.RUnlock()

	for _, fn := range hs {
		func() {
			defer func() { recover() }()
			fn(item)
		}()
	}
}

func (q *Queue[T]) emitDrain() {
	q.eventMu.RLock()
	hs := make([]DrainFunc, len(q.drainHandlers))
	for i, e := range q.drainHandlers {
		hs[i] = e.fn
	}
	q.eventMu.RUnlock()

	for _, fn := range hs {
		func() {
			defer func() { recover() }()
			fn()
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
					q.emitDeadLetter(msg.item)
				} else {
					q.emitRetry(msg.item, msg.retries)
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
				q.emitDequeue(msg.item)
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
		q.emitDrain()
	}
}

type panicError struct {
	v any
}

func (e *panicError) Error() string {
	return "handler panicked"
}
