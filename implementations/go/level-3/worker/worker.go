// Package worker implements a generic concurrent task processor with lifecycle
// management. It supports configurable concurrency, per-task retries and
// timeouts, graceful and immediate shutdown, metrics, and typed event callbacks.
//
// Thread-safe. Context-aware. No external dependencies.
package worker

import (
	"context"
	"errors"
	"fmt"
	"sync"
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
	mu sync.Mutex

	taskFn      func(context.Context, T) (R, error)
	concurrency int
	defRetries  int
	defTimeout  time.Duration

	status WorkerStatus
	// Tasks waiting, in the order they were submitted, and the tasks running now with the
	// way to cancel each.
	waiting []*task[T, R]
	running map[*task[T, R]]context.CancelFunc
	// Kill is for good: a killed worker does not start again.
	killed bool
	// Closed when the worker becomes stopped; whoever waits in Stop is told.
	stopWaiters []chan struct{}

	// metrics (under mu)
	completed  int64
	failed     int64
	totalDurNs int64

	// typed event handlers
	emu                  sync.RWMutex // separate lock for event handlers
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
		running:     make(map[*task[T, R]]context.CancelFunc),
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

// ErrTaskPanicked is the error of a task that panicked: the panic is caught, the task fails,
// and the worker goes on.
var ErrTaskPanicked = errors.New("worker: task panicked")

// Start begins processing submitted tasks. No-op if already running or stopping, and after
// Kill: a killed worker does not start again.
func (w *Worker[T, R]) Start() {
	w.mu.Lock()
	if w.killed || (w.status != Idle && w.status != Stopped) {
		w.mu.Unlock()
		return
	}
	w.status = Running
	w.mu.Unlock()

	w.emitWorkerStart()
	w.pump()
}

// pump begins waiting tasks, front first, while the worker is running and under its limit.
func (w *Worker[T, R]) pump() {
	w.mu.Lock()
	defer w.mu.Unlock()
	for w.status == Running && len(w.running) < w.concurrency && len(w.waiting) > 0 {
		t := w.waiting[0]
		w.waiting[0] = nil
		w.waiting = w.waiting[1:]
		ctx, cancel := context.WithCancel(context.Background())
		w.running[t] = cancel
		go w.processTask(ctx, t)
	}
}

// settle makes a stopping worker with nothing running stopped, and turns away what waited.
func (w *Worker[T, R]) settle() {
	w.mu.Lock()
	if w.status != Stopping || len(w.running) > 0 {
		w.mu.Unlock()
		return
	}
	turnedAway := w.waiting
	w.waiting = nil
	w.status = Stopped
	waiters := w.stopWaiters
	w.stopWaiters = nil
	w.mu.Unlock()

	for _, t := range turnedAway {
		t.resultC <- Result[R]{Err: context.Canceled}
		close(t.resultC)
	}
	w.emitWorkerStop()
	for _, ch := range waiters {
		close(ch)
	}
}

// attempt runs the task function once. The answer is the function's own, unless the limit
// passes or the task is cancelled first: then it is the context's error, and whatever the
// function gives later is dropped. A panic comes out as ErrTaskPanicked.
func (w *Worker[T, R]) attempt(ctx context.Context, input T, timeout time.Duration) (R, error) {
	attemptCtx, cancel := context.WithCancel(ctx)
	if timeout > 0 {
		attemptCtx, cancel = context.WithTimeout(ctx, timeout)
	}
	defer cancel()

	type outcome struct {
		value R
		err   error
	}
	done := make(chan outcome, 1)
	go func() {
		defer func() {
			if p := recover(); p != nil {
				done <- outcome{err: fmt.Errorf("%w: %v", ErrTaskPanicked, p)}
			}
		}()
		v, err := w.taskFn(attemptCtx, input)
		done <- outcome{v, err}
	}()

	select {
	case o := <-done:
		return o.value, o.err
	case <-attemptCtx.Done():
		// A task that honours its context is given a moment to say so itself.
		select {
		case o := <-done:
			if o.err != nil {
				return o.value, o.err
			}
		case <-time.After(time.Millisecond):
		}
		var zero R
		return zero, attemptCtx.Err()
	}
}

func (w *Worker[T, R]) processTask(ctx context.Context, t *task[T, R]) {
	w.emitTaskStart(t.input)

	// At least one attempt, whatever the retries setting says.
	attempts := t.opts.Retries + 1
	if attempts < 1 {
		attempts = 1
	}

	start := time.Now()
	var lastErr error
	var value R
	for i := 0; i < attempts; i++ {
		if ctx.Err() != nil {
			lastErr = ctx.Err()
			break
		}
		value, lastErr = w.attempt(ctx, t.input, t.opts.Timeout)
		if lastErr == nil {
			break
		}
	}
	dur := time.Since(start)

	w.mu.Lock()
	cancel, mine := w.running[t]
	if !mine {
		// Killed while this task ran: Kill answered it, and it counts for nothing.
		w.mu.Unlock()
		return
	}
	delete(w.running, t)
	cancel()
	if lastErr != nil {
		w.failed++
	} else {
		w.completed++
	}
	w.totalDurNs += int64(dur)
	w.mu.Unlock()

	if lastErr != nil {
		t.resultC <- Result[R]{Err: lastErr}
		close(t.resultC)
		w.emitTaskError(t.input, lastErr)
	} else {
		t.resultC <- Result[R]{Value: value, IsOk: true}
		close(t.resultC)
		w.emitTaskComplete(t.input, value, dur)
	}

	w.pump()
	w.settle()
}

// Submit enqueues a task with default options and returns a channel that will
// receive exactly one Result when the task completes.
func (w *Worker[T, R]) Submit(input T) <-chan Result[R] {
	return w.SubmitWithOptions(input, TaskOptions{
		Retries: w.defRetries,
		Timeout: w.defTimeout,
	})
}

// SubmitWithOptions enqueues a task with per-task overrides. A stopped worker turns the task
// away at once; a stopping one turns it away when it becomes stopped.
func (w *Worker[T, R]) SubmitWithOptions(input T, opts TaskOptions) <-chan Result[R] {
	resultC := make(chan Result[R], 1)

	w.mu.Lock()
	if w.status == Stopped {
		w.mu.Unlock()
		resultC <- Result[R]{Err: context.Canceled}
		close(resultC)
		return resultC
	}
	w.waiting = append(w.waiting, &task[T, R]{input: input, opts: opts, resultC: resultC})
	w.mu.Unlock()

	w.pump()
	return resultC
}

// Stop gracefully stops the worker: the tasks that are running finish undisturbed, the ones
// that are waiting are turned away. It comes back when the worker is stopped, or when ctx is
// done; in that case the worker is still stopping and becomes stopped when its last running
// task finishes. Stopping a worker that was never started turns away what waited.
func (w *Worker[T, R]) Stop(ctx context.Context) {
	w.mu.Lock()
	if w.status == Stopped {
		w.mu.Unlock()
		return
	}
	w.status = Stopping
	done := make(chan struct{})
	w.stopWaiters = append(w.stopWaiters, done)
	w.mu.Unlock()

	w.settle()

	select {
	case <-done:
	case <-ctx.Done():
	}
}

// Kill stops the worker at once and for good. The running tasks are cancelled and answered
// with an error without waiting for them; the waiting ones are turned away; the worker does
// not start again.
func (w *Worker[T, R]) Kill() {
	w.mu.Lock()
	if w.killed {
		w.mu.Unlock()
		return
	}
	w.killed = true
	wasStopped := w.status == Stopped
	w.status = Stopped
	dropped := w.waiting
	w.waiting = nil
	for t, cancel := range w.running {
		cancel()
		dropped = append(dropped, t)
	}
	w.running = make(map[*task[T, R]]context.CancelFunc)
	waiters := w.stopWaiters
	w.stopWaiters = nil
	w.mu.Unlock()

	for _, t := range dropped {
		t.resultC <- Result[R]{Err: context.Canceled}
		close(t.resultC)
	}
	if !wasStopped {
		w.emitWorkerStop()
	}
	for _, ch := range waiters {
		close(ch)
	}
}

// Status returns the current worker status.
func (w *Worker[T, R]) Status() WorkerStatus {
	w.mu.Lock()
	defer w.mu.Unlock()
	return w.status
}

// Metrics returns a snapshot of worker metrics. Pending counts the tasks waiting and the
// tasks running.
func (w *Worker[T, R]) Metrics() Metrics {
	w.mu.Lock()
	defer w.mu.Unlock()

	total := w.completed + w.failed
	var avg time.Duration
	if total > 0 {
		avg = time.Duration(w.totalDurNs / total)
	}
	return Metrics{
		Completed:   w.completed,
		Failed:      w.failed,
		Pending:     int64(len(w.waiting) + len(w.running)),
		AvgDuration: avg,
	}
}
