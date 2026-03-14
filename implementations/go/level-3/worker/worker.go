// Package worker implements a generic concurrent task processor with lifecycle
// management. It supports configurable concurrency, per-task retries and timeouts,
// graceful and immediate shutdown, metrics, and event callbacks.
//
// Thread-safe. No external dependencies.
package worker

import (
	"context"
	"sync"
	"sync/atomic"
	"time"
)

// Result holds either a success value or an error.
type Result[R any] struct {
	Value R
	Err   error
	IsOk  bool
}

// WorkerStatus describes the lifecycle state of a Worker.
type WorkerStatus int

const (
	Idle     WorkerStatus = iota // created but not started
	Running                      // actively processing tasks
	Stopping                     // draining in-flight tasks
	Stopped                      // fully stopped
)

// TaskOptions configure per-task behavior.
type TaskOptions struct {
	Retries int
	Timeout time.Duration
}

// task is an internal representation of submitted work.
type task[T, R any] struct {
	input   T
	opts    TaskOptions
	resultC chan Result[R]
}

// Metrics captures throughput statistics.
type Metrics struct {
	Completed   int64
	Failed      int64
	Pending     int64
	AvgDuration time.Duration
}

// handlerFunc is the type for event callbacks.
type handlerFunc func(any)

type handlerEntry struct {
	id int
	fn handlerFunc
}

// Options configures a Worker.
type Options struct {
	Concurrency int
	Retries     int
	Timeout     time.Duration
}

// Worker[T, R] processes tasks of input type T producing results of type R.
type Worker[T, R any] struct {
	mu sync.RWMutex

	taskFn      func(context.Context, T) (R, error)
	concurrency int
	defRetries  int
	defTimeout  time.Duration

	status WorkerStatus
	taskQ  chan task[T, R]

	// metrics
	completed   int64
	failed      int64
	pending     int64
	totalDurNs  int64

	// lifecycle
	ctx       context.Context
	cancel    context.CancelFunc
	wg        sync.WaitGroup
	killed    atomic.Bool

	// events
	handlers map[string][]handlerEntry
	nextID   int
	emu      sync.RWMutex // separate lock for event handlers
}

// New creates a Worker that processes tasks using taskFn.
func New[T, R any](taskFn func(context.Context, T) (R, error), opts Options) *Worker[T, R] {
	conc := opts.Concurrency
	if conc <= 0 {
		conc = 1
	}
	return &Worker[T, R]{
		taskFn:      taskFn,
		concurrency: conc,
		defRetries:  opts.Retries,
		defTimeout:  opts.Timeout,
		status:      Idle,
		taskQ:       make(chan task[T, R], 1024),
		handlers:    make(map[string][]handlerEntry),
	}
}

// On registers a handler for the given event and returns an unsubscribe function.
// Events: "task:start", "task:complete", "task:error", "worker:start", "worker:stop".
func (w *Worker[T, R]) On(event string, handler func(any)) func() {
	w.emu.Lock()
	id := w.nextID
	w.nextID++
	w.handlers[event] = append(w.handlers[event], handlerEntry{id, handler})
	w.emu.Unlock()
	return func() {
		w.emu.Lock()
		defer w.emu.Unlock()
		entries := w.handlers[event]
		kept := entries[:0]
		for _, e := range entries {
			if e.id != id {
				kept = append(kept, e)
			}
		}
		w.handlers[event] = kept
	}
}

func (w *Worker[T, R]) emit(event string, data any) {
	w.emu.RLock()
	snapshot := make([]handlerFunc, len(w.handlers[event]))
	for i, e := range w.handlers[event] {
		snapshot[i] = e.fn
	}
	w.emu.RUnlock()
	for _, fn := range snapshot {
		func() {
			defer func() { recover() }()
			fn(data)
		}()
	}
}

// Start begins processing submitted tasks. No-op if already running.
func (w *Worker[T, R]) Start() {
	w.mu.Lock()
	if w.status == Running {
		w.mu.Unlock()
		return
	}
	w.ctx, w.cancel = context.WithCancel(context.Background())
	w.status = Running
	w.killed.Store(false)
	w.mu.Unlock()

	w.emit("worker:start", nil)

	// Launch worker goroutines.
	for i := 0; i < w.concurrency; i++ {
		w.wg.Add(1)
		go w.processingLoop()
	}
}

func (w *Worker[T, R]) processingLoop() {
	defer w.wg.Done()
	for {
		select {
		case t, ok := <-w.taskQ:
			if !ok {
				return
			}
			w.processTask(t)
		case <-w.ctx.Done():
			// Drain remaining tasks in queue for graceful shutdown.
			for {
				select {
				case t, ok := <-w.taskQ:
					if !ok {
						return
					}
					if w.killed.Load() {
						// Kill mode: reject remaining tasks.
						t.resultC <- Result[R]{Err: context.Canceled}
						close(t.resultC)
						atomic.AddInt64(&w.pending, -1)
						continue
					}
					w.processTask(t)
				default:
					return
				}
			}
		}
	}
}

func (w *Worker[T, R]) processTask(t task[T, R]) {
	w.emit("task:start", t.input)

	retries := t.opts.Retries
	timeout := t.opts.Timeout

	start := time.Now()
	var lastErr error
	var value R

	for attempt := 0; attempt <= retries; attempt++ {
		if w.killed.Load() {
			t.resultC <- Result[R]{Err: context.Canceled}
			close(t.resultC)
			atomic.AddInt64(&w.pending, -1)
			return
		}

		var taskCtx context.Context
		var taskCancel context.CancelFunc
		if timeout > 0 {
			taskCtx, taskCancel = context.WithTimeout(w.ctx, timeout)
		} else {
			taskCtx, taskCancel = context.WithCancel(w.ctx)
		}

		v, err := w.taskFn(taskCtx, t.input)
		taskCancel()

		if err == nil {
			value = v
			lastErr = nil
			break
		}
		lastErr = err
	}

	dur := time.Since(start)

	if lastErr != nil {
		atomic.AddInt64(&w.failed, 1)
		atomic.AddInt64(&w.pending, -1)
		atomic.AddInt64(&w.totalDurNs, int64(dur))
		t.resultC <- Result[R]{Err: lastErr}
		close(t.resultC)
		w.emit("task:error", lastErr)
		return
	}

	atomic.AddInt64(&w.completed, 1)
	atomic.AddInt64(&w.pending, -1)
	atomic.AddInt64(&w.totalDurNs, int64(dur))
	t.resultC <- Result[R]{Value: value, IsOk: true}
	close(t.resultC)
	w.emit("task:complete", value)
}

// Submit queues a task and returns a channel that will receive the result.
// If the worker is stopped or killed, the result will contain an error.
func (w *Worker[T, R]) Submit(input T) <-chan Result[R] {
	return w.SubmitWithOptions(input, TaskOptions{
		Retries: w.defRetries,
		Timeout: w.defTimeout,
	})
}

// SubmitWithOptions queues a task with per-task options.
func (w *Worker[T, R]) SubmitWithOptions(input T, opts TaskOptions) <-chan Result[R] {
	resultC := make(chan Result[R], 1)

	w.mu.RLock()
	status := w.status
	w.mu.RUnlock()

	if status == Stopped {
		resultC <- Result[R]{Err: context.Canceled}
		close(resultC)
		return resultC
	}

	atomic.AddInt64(&w.pending, 1)

	t := task[T, R]{
		input:   input,
		opts:    opts,
		resultC: resultC,
	}

	// Non-blocking send; if queue is full, spin up a goroutine to avoid blocking caller.
	select {
	case w.taskQ <- t:
	default:
		go func() { w.taskQ <- t }()
	}

	return resultC
}

// Stop performs a graceful shutdown: finishes in-flight tasks but does not accept
// new ones. The provided context can set a deadline. Blocks until complete.
func (w *Worker[T, R]) Stop(ctx context.Context) {
	w.mu.Lock()
	if w.status != Running {
		w.mu.Unlock()
		return
	}
	w.status = Stopping
	cancel := w.cancel
	w.mu.Unlock()

	// Signal workers to drain.
	cancel()

	// Wait for workers to finish.
	done := make(chan struct{})
	go func() {
		w.wg.Wait()
		close(done)
	}()

	select {
	case <-done:
	case <-ctx.Done():
	}

	w.mu.Lock()
	w.status = Stopped
	w.mu.Unlock()

	w.emit("worker:stop", nil)
}

// Kill immediately cancels all in-flight tasks and stops the worker.
func (w *Worker[T, R]) Kill() {
	w.mu.Lock()
	if w.status != Running && w.status != Stopping {
		w.mu.Unlock()
		return
	}
	w.killed.Store(true)
	w.status = Stopping
	cancel := w.cancel
	w.mu.Unlock()

	cancel()
	w.wg.Wait()

	w.mu.Lock()
	w.status = Stopped
	w.mu.Unlock()

	w.emit("worker:stop", nil)
}

// Status returns the current lifecycle state.
func (w *Worker[T, R]) Status() WorkerStatus {
	w.mu.RLock()
	defer w.mu.RUnlock()
	return w.status
}

// Metrics returns current throughput statistics.
func (w *Worker[T, R]) Metrics() Metrics {
	completed := atomic.LoadInt64(&w.completed)
	failed := atomic.LoadInt64(&w.failed)
	pending := atomic.LoadInt64(&w.pending)
	totalNs := atomic.LoadInt64(&w.totalDurNs)

	total := completed + failed
	var avg time.Duration
	if total > 0 {
		avg = time.Duration(totalNs / total)
	}

	return Metrics{
		Completed:   completed,
		Failed:      failed,
		Pending:     pending,
		AvgDuration: avg,
	}
}
