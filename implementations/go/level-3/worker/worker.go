// Package worker implements a generic concurrent task processor with lifecycle
// management. It supports configurable concurrency, per-task retries and
// timeouts, graceful and immediate shutdown, metrics, and typed event callbacks.
//
// Thread-safe. Context-aware. No external dependencies.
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

// TaskStartFunc is called when a task begins processing.
type TaskStartFunc[T any] func(input T)

// TaskCompleteFunc is called when a task completes successfully.
type TaskCompleteFunc[T, R any] func(input T, result R, duration time.Duration)

// TaskErrorFunc is called when a task fails.
type TaskErrorFunc[T any] func(input T, err error)

// WorkerLifecycleFunc is called on worker start/stop.
type WorkerLifecycleFunc func()

type taskStartEntry[T any] struct {
	id int
	fn TaskStartFunc[T]
}

type taskCompleteEntry[T, R any] struct {
	id int
	fn TaskCompleteFunc[T, R]
}

type taskErrorEntry[T any] struct {
	id int
	fn TaskErrorFunc[T]
}

type lifecycleEntry struct {
	id int
	fn WorkerLifecycleFunc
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
	completed  int64
	failed     int64
	pending    int64
	totalDurNs int64

	// lifecycle
	ctx    context.Context
	cancel context.CancelFunc
	wg     sync.WaitGroup
	killed atomic.Bool

	// typed event handlers
	emu               sync.RWMutex // separate lock for event handlers
	taskStartHandlers    []taskStartEntry[T]
	taskCompleteHandlers []taskCompleteEntry[T, R]
	taskErrorHandlers    []taskErrorEntry[T]
	workerStartHandlers  []lifecycleEntry
	workerStopHandlers   []lifecycleEntry
	nextID               int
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
	}
}

// OnTaskStart registers a callback for when a task begins and returns an unsubscribe function.
func (w *Worker[T, R]) OnTaskStart(fn TaskStartFunc[T]) func() {
	w.emu.Lock()
	id := w.nextID
	w.nextID++
	w.taskStartHandlers = append(w.taskStartHandlers, taskStartEntry[T]{id, fn})
	w.emu.Unlock()
	return func() {
		w.emu.Lock()
		defer w.emu.Unlock()
		kept := w.taskStartHandlers[:0]
		for _, e := range w.taskStartHandlers {
			if e.id != id {
				kept = append(kept, e)
			}
		}
		w.taskStartHandlers = kept
	}
}

// OnTaskComplete registers a callback for when a task completes successfully and returns an unsubscribe function.
func (w *Worker[T, R]) OnTaskComplete(fn TaskCompleteFunc[T, R]) func() {
	w.emu.Lock()
	id := w.nextID
	w.nextID++
	w.taskCompleteHandlers = append(w.taskCompleteHandlers, taskCompleteEntry[T, R]{id, fn})
	w.emu.Unlock()
	return func() {
		w.emu.Lock()
		defer w.emu.Unlock()
		kept := w.taskCompleteHandlers[:0]
		for _, e := range w.taskCompleteHandlers {
			if e.id != id {
				kept = append(kept, e)
			}
		}
		w.taskCompleteHandlers = kept
	}
}

// OnTaskError registers a callback for when a task fails and returns an unsubscribe function.
func (w *Worker[T, R]) OnTaskError(fn TaskErrorFunc[T]) func() {
	w.emu.Lock()
	id := w.nextID
	w.nextID++
	w.taskErrorHandlers = append(w.taskErrorHandlers, taskErrorEntry[T]{id, fn})
	w.emu.Unlock()
	return func() {
		w.emu.Lock()
		defer w.emu.Unlock()
		kept := w.taskErrorHandlers[:0]
		for _, e := range w.taskErrorHandlers {
			if e.id != id {
				kept = append(kept, e)
			}
		}
		w.taskErrorHandlers = kept
	}
}

// OnWorkerStart registers a callback for when the worker starts and returns an unsubscribe function.
func (w *Worker[T, R]) OnWorkerStart(fn WorkerLifecycleFunc) func() {
	w.emu.Lock()
	id := w.nextID
	w.nextID++
	w.workerStartHandlers = append(w.workerStartHandlers, lifecycleEntry{id, fn})
	w.emu.Unlock()
	return func() {
		w.emu.Lock()
		defer w.emu.Unlock()
		kept := w.workerStartHandlers[:0]
		for _, e := range w.workerStartHandlers {
			if e.id != id {
				kept = append(kept, e)
			}
		}
		w.workerStartHandlers = kept
	}
}

// OnWorkerStop registers a callback for when the worker stops and returns an unsubscribe function.
func (w *Worker[T, R]) OnWorkerStop(fn WorkerLifecycleFunc) func() {
	w.emu.Lock()
	id := w.nextID
	w.nextID++
	w.workerStopHandlers = append(w.workerStopHandlers, lifecycleEntry{id, fn})
	w.emu.Unlock()
	return func() {
		w.emu.Lock()
		defer w.emu.Unlock()
		kept := w.workerStopHandlers[:0]
		for _, e := range w.workerStopHandlers {
			if e.id != id {
				kept = append(kept, e)
			}
		}
		w.workerStopHandlers = kept
	}
}

func (w *Worker[T, R]) emitTaskStart(input T) {
	w.emu.RLock()
	snapshot := make([]TaskStartFunc[T], len(w.taskStartHandlers))
	for i, e := range w.taskStartHandlers {
		snapshot[i] = e.fn
	}
	w.emu.RUnlock()
	for _, fn := range snapshot {
		func() {
			defer func() { recover() }()
			fn(input)
		}()
	}
}

func (w *Worker[T, R]) emitTaskComplete(input T, result R, dur time.Duration) {
	w.emu.RLock()
	snapshot := make([]TaskCompleteFunc[T, R], len(w.taskCompleteHandlers))
	for i, e := range w.taskCompleteHandlers {
		snapshot[i] = e.fn
	}
	w.emu.RUnlock()
	for _, fn := range snapshot {
		func() {
			defer func() { recover() }()
			fn(input, result, dur)
		}()
	}
}

func (w *Worker[T, R]) emitTaskError(input T, err error) {
	w.emu.RLock()
	snapshot := make([]TaskErrorFunc[T], len(w.taskErrorHandlers))
	for i, e := range w.taskErrorHandlers {
		snapshot[i] = e.fn
	}
	w.emu.RUnlock()
	for _, fn := range snapshot {
		func() {
			defer func() { recover() }()
			fn(input, err)
		}()
	}
}

func (w *Worker[T, R]) emitWorkerStart() {
	w.emu.RLock()
	snapshot := make([]WorkerLifecycleFunc, len(w.workerStartHandlers))
	for i, e := range w.workerStartHandlers {
		snapshot[i] = e.fn
	}
	w.emu.RUnlock()
	for _, fn := range snapshot {
		func() {
			defer func() { recover() }()
			fn()
		}()
	}
}

func (w *Worker[T, R]) emitWorkerStop() {
	w.emu.RLock()
	snapshot := make([]WorkerLifecycleFunc, len(w.workerStopHandlers))
	for i, e := range w.workerStopHandlers {
		snapshot[i] = e.fn
	}
	w.emu.RUnlock()
	for _, fn := range snapshot {
		func() {
			defer func() { recover() }()
			fn()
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

	w.emitWorkerStart()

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
	w.emitTaskStart(t.input)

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
		w.emitTaskError(t.input, lastErr)
		return
	}

	atomic.AddInt64(&w.completed, 1)
	atomic.AddInt64(&w.pending, -1)
	atomic.AddInt64(&w.totalDurNs, int64(dur))
	t.resultC <- Result[R]{Value: value, IsOk: true}
	close(t.resultC)
	w.emitTaskComplete(t.input, value, dur)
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

	w.emitWorkerStop()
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

	w.emitWorkerStop()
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
