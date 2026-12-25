// Package queue implements a thread-safe in-memory message queue with FIFO
// ordering, multiple consumers (round-robin dispatch), retry with delay,
// dead-letter queue, pause/resume flow control, and typed event callbacks.
package queue

import (
	"container/list"
	"context"
	"errors"
	"fmt"
	"sync"
	"time"
)

// ErrClosed is Drain's answer when the queue was closed before it was empty.
var ErrClosed = errors.New("queue: closed")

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

// eventHandler holds a callback with a stable ID for unsubscription.
type eventHandler[F any] struct {
	id int
	fn F
}

// eventRegistry manages a slice of event handlers with thread-safe operations.
type eventRegistry[F any] struct {
	mu       sync.RWMutex
	handlers []eventHandler[F]
	nextID   int
}

func (r *eventRegistry[F]) add(fn F) int {
	r.mu.Lock()
	id := r.nextID
	r.nextID++
	r.handlers = append(r.handlers, eventHandler[F]{id, fn})
	r.mu.Unlock()
	return id
}

func (r *eventRegistry[F]) remove(id int) {
	r.mu.Lock()
	defer r.mu.Unlock()
	kept := make([]eventHandler[F], 0, len(r.handlers))
	for _, e := range r.handlers {
		if e.id != id {
			kept = append(kept, e)
		}
	}
	r.handlers = kept
}

func (r *eventRegistry[F]) snapshot() []F {
	r.mu.RLock()
	defer r.mu.RUnlock()
	if len(r.handlers) == 0 {
		return nil
	}
	fns := make([]F, len(r.handlers))
	for i, e := range r.handlers {
		fns[i] = e.fn
	}
	return fns
}

// Queue is a generic, thread-safe, in-memory message queue.
type Queue[T any] struct {
	mu         sync.Mutex
	items      *list.List // of *message[T]
	deadLetter []T
	consumers  []*consumer[T]
	nextCon    int // round-robin index
	paused     bool
	opts       Options
	busy       int           // messages taken off the list and not finished (being handled or waiting to retry)
	epoch      int           // goes up on Clear; a message taken before a Clear is dropped, not re-queued
	wake       chan struct{} // closed by Clear and Close, to end a retry wait early

	// Typed event registries.
	onEnqueue    eventRegistry[func(T)]
	onDequeue    eventRegistry[func(T)]
	onRetry      eventRegistry[func(T, int)]
	onDeadLetter eventRegistry[func(T)]
	onDrain      eventRegistry[func()]

	// Processing coordination.
	processing bool
	notify     chan struct{}

	// Drain support.
	drainMu  sync.Mutex
	drainChs []chan struct{}

	closed bool
	done   chan struct{} // closed by Close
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
		} else if opts.MaxRetries < 0 {
			// Zero keeps meaning "the default"; a negative count means no retries.
			o.MaxRetries = 0
		}
		if opts.RetryDelay > 0 {
			o.RetryDelay = opts.RetryDelay
		}
		o.MaxSize = opts.MaxSize
	}
	return &Queue[T]{
		opts:   o,
		items:  list.New(),
		notify: make(chan struct{}, 1),
		wake:   make(chan struct{}),
		done:   make(chan struct{}),
	}
}

// Push adds a message to the queue. Returns false if MaxSize > 0 and the
// queue is full (backpressure), or when it was closed: nothing would handle the message.
func (q *Queue[T]) Push(item T) bool {
	q.mu.Lock()
	if q.closed || q.opts.MaxSize > 0 && q.items.Len() >= q.opts.MaxSize {
		q.mu.Unlock()
		return false
	}
	q.items.PushBack(&message[T]{item: item})
	q.mu.Unlock()

	emitSafe(q.onEnqueue.snapshot(), func(fn func(T)) { fn(item) })
	q.poke()
	return true
}

// PushBatch adds multiple messages. Returns false if any would exceed MaxSize, or when the queue was closed.
func (q *Queue[T]) PushBatch(items []T) bool {
	q.mu.Lock()
	if q.closed || q.opts.MaxSize > 0 && q.items.Len()+len(items) > q.opts.MaxSize {
		q.mu.Unlock()
		return false
	}
	for i := range items {
		q.items.PushBack(&message[T]{item: items[i]})
	}
	q.mu.Unlock()

	for i := range items {
		item := items[i]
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
				if len(q.consumers) > 0 && q.nextCon >= len(q.consumers) {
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
	out := make([]T, len(q.deadLetter))
	copy(out, q.deadLetter)
	return out
}

// Peek returns the next message without consuming it.
func (q *Queue[T]) Peek() (T, bool) {
	q.mu.Lock()
	defer q.mu.Unlock()
	if q.items.Len() == 0 {
		var zero T
		return zero, false
	}
	return q.items.Front().Value.(*message[T]).item, true
}

// Clear removes all pending messages (does not affect dead-letter queue).
func (q *Queue[T]) Clear() {
	q.mu.Lock()
	q.items.Init()
	q.epoch++
	close(q.wake)
	q.wake = make(chan struct{})
	idle := q.busy == 0
	q.mu.Unlock()
	if idle {
		q.notifyDrain()
	}
}

// Drain blocks until the queue is empty and no message is being handled
// or waiting for a retry, or until the context is cancelled. A queue closed before that gives ErrClosed.
func (q *Queue[T]) Drain(ctx context.Context) error {
	q.mu.Lock()
	if q.items.Len() == 0 && q.busy == 0 {
		q.mu.Unlock()
		return nil // already empty: nothing became empty, so no drain event (as in Python and TypeScript)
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
	case <-q.done:
		q.mu.Lock()
		defer q.mu.Unlock()
		if q.items.Len() == 0 && q.busy == 0 { // it was empty before it was closed
			return nil
		}
		return ErrClosed
	case <-ctx.Done():
		return ctx.Err()
	}
}

// OnEnqueue registers a callback for enqueue events.
func (q *Queue[T]) OnEnqueue(fn func(T)) func() {
	id := q.onEnqueue.add(fn)
	var once sync.Once
	return func() { once.Do(func() { q.onEnqueue.remove(id) }) }
}

// OnDequeue registers a callback for successful dequeue events.
func (q *Queue[T]) OnDequeue(fn func(T)) func() {
	id := q.onDequeue.add(fn)
	var once sync.Once
	return func() { once.Do(func() { q.onDequeue.remove(id) }) }
}

// OnRetry registers a callback for retry events.
func (q *Queue[T]) OnRetry(fn func(T, int)) func() {
	id := q.onRetry.add(fn)
	var once sync.Once
	return func() { once.Do(func() { q.onRetry.remove(id) }) }
}

// OnDeadLetter registers a callback for dead-letter events.
func (q *Queue[T]) OnDeadLetter(fn func(T)) func() {
	id := q.onDeadLetter.add(fn)
	var once sync.Once
	return func() { once.Do(func() { q.onDeadLetter.remove(id) }) }
}

// OnDrain registers a callback for drain events.
func (q *Queue[T]) OnDrain(fn func()) func() {
	id := q.onDrain.add(fn)
	var once sync.Once
	return func() { once.Do(func() { q.onDrain.remove(id) }) }
}

// Close stops the processing loop and waits for it to exit: a handler that runs is waited for, a wait for
// a retry is not. What was not handled stays in the line. Not to be called from a handler or a listener:
// it would wait for itself.
func (q *Queue[T]) Close() {
	q.mu.Lock()
	if !q.closed {
		q.closed = true
		close(q.done)
		close(q.wake)
		q.wake = make(chan struct{})
	}
	q.mu.Unlock()
	q.poke()
	q.wg.Wait()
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

			front := q.items.Front()
			msg := front.Value.(*message[T])
			q.items.Remove(front)

			idx := q.nextCon % len(q.consumers)
			c := q.consumers[idx]
			q.nextCon = (q.nextCon + 1) % len(q.consumers)
			q.busy++
			taken := q.epoch
			// Read now, not after the handler: until 25 Dec 2026 a Close that came while it ran was missed,
			// and waited for the whole retry delay.
			wake := q.wake
			q.mu.Unlock()

			err := safeHandle(c.handler, msg.item)

			q.mu.Lock()
			cleared := q.epoch != taken
			q.mu.Unlock()

			if cleared {
				// The queue was cleared while this message was out: it is gone.
				q.finishOne()
			} else if err != nil {
				msg.retries++
				if msg.retries > q.opts.MaxRetries {
					q.mu.Lock()
					q.deadLetter = append(q.deadLetter, msg.item)
					q.mu.Unlock()
					emitSafe(q.onDeadLetter.snapshot(), func(fn func(T)) { fn(msg.item) })
					q.finishOne()
				} else {
					emitSafe(q.onRetry.snapshot(), func(fn func(T, int)) { fn(msg.item, msg.retries) })
					// The line waits: a message that failed keeps its place at the front,
					// as in TypeScript and Python. Clear and Close end the wait early.
					timer := time.NewTimer(q.opts.RetryDelay)
					select {
					case <-timer.C:
					case <-wake:
						timer.Stop()
					}
					q.mu.Lock()
					q.busy--
					if q.epoch == taken {
						q.items.PushFront(msg)
					}
					idle := q.items.Len() == 0 && q.busy == 0
					q.mu.Unlock()
					if idle {
						q.notifyDrain()
					}
				}
			} else {
				emitSafe(q.onDequeue.snapshot(), func(fn func(T)) { fn(msg.item) })
				q.finishOne()
			}
		}
	}
}

// finishOne records that a taken message is finished and tells the
// drain waiters when nothing is waiting and nothing is out.
func (q *Queue[T]) finishOne() {
	q.mu.Lock()
	q.busy--
	idle := q.items.Len() == 0 && q.busy == 0
	q.mu.Unlock()
	if idle {
		q.notifyDrain()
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
	// The listeners hear every time the queue becomes empty, as in Python and TypeScript. Until
	// 29 Nov 2026 they heard it only while someone waited in Drain.
	emitSafe(q.onDrain.snapshot(), func(fn func()) { fn() })
}

// safeHandle calls the handler, recovering from panics.
func safeHandle[T any](handler HandlerFunc[T], item T) (retErr error) {
	defer func() {
		if r := recover(); r != nil {
			retErr = fmt.Errorf("handler panicked: %v", r)
		}
	}()
	return handler(item)
}

// emitSafe calls each function via invoke, recovering from panics.
func emitSafe[F any](fns []F, invoke func(F)) {
	for _, fn := range fns {
		func() {
			defer func() { recover() }()
			invoke(fn)
		}()
	}
}
