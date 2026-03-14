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
	"container/list"
	"context"
	"sync"
	"time"
)

// HandlerFunc processes a single message. Return an error to trigger retry.
type HandlerFunc[T any] func(item T) error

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

// eventHandler is a generic container for an event callback with an ID for unsubscription.
type eventHandler[F any] struct {
	id int
	fn F
}

// eventRegistry manages a slice of event handlers with thread-safe add/remove/snapshot.
type eventRegistry[F any] struct {
	mu       sync.RWMutex
	handlers []eventHandler[F]
	nextID   int
}

func (r *eventRegistry[F]) add(fn F) (id int) {
	r.mu.Lock()
	id = r.nextID
	r.nextID++
	r.handlers = append(r.handlers, eventHandler[F]{id, fn})
	r.mu.Unlock()
	return id
}

func (r *eventRegistry[F]) remove(id int) {
	r.mu.Lock()
	defer r.mu.Unlock()
	kept := r.handlers[:0]
	for _, e := range r.handlers {
		if e.id != id {
			kept = append(kept, e)
		}
	}
	r.handlers = kept
}

func (r *eventRegistry[F]) snapshot() []F {
	r.mu.RLock()
	fns := make([]F, len(r.handlers))
	for i, e := range r.handlers {
		fns[i] = e.fn
	}
	r.mu.RUnlock()
	return fns
}

// Queue is a generic, thread-safe, in-memory message queue.
type Queue[T any] struct {
	mu         sync.Mutex
	items      *list.List // of *message[T]; front = head, back = tail
	deadLetter []T
	consumers  []*consumer[T]
	nextCon    int // round-robin index
	paused     bool
	opts       Options

	// Typed event registries
	onEnqueue    eventRegistry[func(T)]
	onDequeue    eventRegistry[func(T)]
	onRetry      eventRegistry[func(T, int)]
	onDeadLetter eventRegistry[func(T)]
	onDrain      eventRegistry[func()]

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
		items:  list.New(),
		notify: make(chan struct{}, 1),
	}
	return q
}

// Push adds a message to the queue. If MaxSize > 0 and the queue is full,
// Push returns false (backpressure); otherwise returns true.
func (q *Queue[T]) Push(item T) bool {
	q.mu.Lock()
	if q.opts.MaxSize > 0 && q.items.Len() >= q.opts.MaxSize {
		q.mu.Unlock()
		return false
	}
	q.items.PushBack(&message[T]{item: item})
	q.mu.Unlock()

	emitSafe(q.onEnqueue.snapshot(), func(fn func(T)) { fn(item) })
	q.poke()
	return true
}

// PushBatch adds multiple messages. Returns false if any are rejected due to MaxSize.
func (q *Queue[T]) PushBatch(items []T) bool {
	q.mu.Lock()
	if q.opts.MaxSize > 0 && q.items.Len()+len(items) > q.opts.MaxSize {
		q.mu.Unlock()
		return false
	}
	for _, item := range items {
		q.items.PushBack(&message[T]{item: item})
	}
	q.mu.Unlock()

	for _, item := range items {
		emitSafe(q.onEnqueue.snapshot(), func(fn func(T)) { fn(item) })
	}
	q.poke()
	return true
}

// Consume registers a consumer handler and returns an unsubscribe function.
func (q *Queue[T]) Consume(handler HandlerFunc[T]) func() {
	q.mu.Lock()
	c := &consumer[T]{handler: handler}
	q.consumers = append(q.consumers, c)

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
	return q.items.Len()
}

// DeadLetters returns a copy of messages that exhausted retries.
func (q *Queue[T]) DeadLetters() []T {
	q.mu.Lock()
	defer q.mu.Unlock()
	cp := make([]T, len(q.deadLetter))
	copy(cp, q.deadLetter)
	return cp
}

// Peek returns the next message without consuming it.
func (q *Queue[T]) Peek() (T, bool) {
	q.mu.Lock()
	defer q.mu.Unlock()
	if q.items.Len() == 0 {
		var zero T
		return zero, false
	}
	front := q.items.Front().Value.(*message[T])
	return front.item, true
}

// Clear removes all pending messages (does not affect dead-letter queue).
func (q *Queue[T]) Clear() {
	q.mu.Lock()
	q.items.Init()
	q.mu.Unlock()
}

// Drain blocks until the queue is empty or the context is cancelled.
func (q *Queue[T]) Drain(ctx context.Context) error {
	q.mu.Lock()
	if q.items.Len() == 0 {
		q.mu.Unlock()
		emitSafe(q.onDrain.snapshot(), func(fn func()) { fn() })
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
func (q *Queue[T]) OnEnqueue(fn func(T)) func() {
	id := q.onEnqueue.add(fn)
	var once sync.Once
	return func() { once.Do(func() { q.onEnqueue.remove(id) }) }
}

// OnDequeue registers a callback for dequeue events and returns an unsubscribe function.
func (q *Queue[T]) OnDequeue(fn func(T)) func() {
	id := q.onDequeue.add(fn)
	var once sync.Once
	return func() { once.Do(func() { q.onDequeue.remove(id) }) }
}

// OnRetry registers a callback for retry events and returns an unsubscribe function.
func (q *Queue[T]) OnRetry(fn func(T, int)) func() {
	id := q.onRetry.add(fn)
	var once sync.Once
	return func() { once.Do(func() { q.onRetry.remove(id) }) }
}

// OnDeadLetter registers a callback for dead-letter events and returns an unsubscribe function.
func (q *Queue[T]) OnDeadLetter(fn func(T)) func() {
	id := q.onDeadLetter.add(fn)
	var once sync.Once
	return func() { once.Do(func() { q.onDeadLetter.remove(id) }) }
}

// OnDrain registers a callback for drain events and returns an unsubscribe function.
func (q *Queue[T]) OnDrain(fn func()) func() {
	id := q.onDrain.add(fn)
	var once sync.Once
	return func() { once.Do(func() { q.onDrain.remove(id) }) }
}

// Close stops the processing loop.
func (q *Queue[T]) Close() {
	q.mu.Lock()
	q.closed = true
	q.mu.Unlock()
	q.poke()
	q.wg.Wait()
}

// emitSafe calls each function in fns via invoke, recovering from panics.
func emitSafe[F any](fns []F, invoke func(F)) {
	for _, fn := range fns {
		func() {
			defer func() { recover() }()
			invoke(fn)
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
			if q.paused || q.items.Len() == 0 || len(q.consumers) == 0 {
				q.mu.Unlock()
				break
			}

			// O(1) dequeue from front of list
			front := q.items.Front()
			msg := front.Value.(*message[T])
			q.items.Remove(front)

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
					emitSafe(q.onDeadLetter.snapshot(), func(fn func(T)) { fn(msg.item) })
				} else {
					emitSafe(q.onRetry.snapshot(), func(fn func(T, int)) { fn(msg.item, msg.retries) })
					go func(m *message[T]) {
						time.Sleep(q.opts.RetryDelay)
						q.mu.Lock()
						q.items.PushBack(m)
						q.mu.Unlock()
						q.poke()
					}(msg)
				}
			} else {
				emitSafe(q.onDequeue.snapshot(), func(fn func(T)) { fn(msg.item) })
			}

			// Check if queue is empty and notify drain waiters.
			q.mu.Lock()
			empty := q.items.Len() == 0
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
		emitSafe(q.onDrain.snapshot(), func(fn func()) { fn() })
	}
}

type panicError struct {
	v any
}

func (e *panicError) Error() string {
	return "handler panicked"
}
