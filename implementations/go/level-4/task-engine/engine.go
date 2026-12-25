// Package taskengine provides a DAG workflow engine with topological sort,
// goroutine workers, pause/resume via context, retries, and human-in-the-loop
// steps. It composes L3 primitives: state-machine (task lifecycle) and
// store (workflow state persistence).
//
// DEVIATION: Uses Go-native goroutines and channels for parallel task execution
// and DAG scheduling instead of importing L3 pipeline/queue/worker. The DAG
// execution model (topological sort + dependency tracking) is fundamentally
// different from a linear pipeline, so Go-native concurrency patterns are more
// appropriate. The L3 state-machine is used for per-task lifecycle management.
package taskengine

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"errors"
	"fmt"
	"sync"
	"time"

	statemachine "github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine"
)

// WorkflowStatus describes the current state of a workflow run.
type WorkflowStatus string

const (
	StatusPending   WorkflowStatus = "pending"
	StatusRunning   WorkflowStatus = "running"
	StatusCompleted WorkflowStatus = "completed"
	StatusFailed    WorkflowStatus = "failed"
	StatusPaused    WorkflowStatus = "paused"
	StatusCancelled WorkflowStatus = "cancelled"
	StatusWaiting   WorkflowStatus = "waiting" // waiting for human input
)

// StepType classifies a workflow step.
type StepType string

const (
	StepAutomatic StepType = "automatic"
	StepHuman     StepType = "human"
)

// Step defines a workflow step.
type Step struct {
	Name      string
	Fn        func(ctx context.Context, input map[string]any) (any, error)
	DependsOn []string
	Type      StepType
	Parallel  bool // can run concurrently with peers at the same level
}

// StepResult holds the output of a completed step.
type StepResult struct {
	Name     string
	Output   any
	Error    error
	Duration time.Duration
	Status   WorkflowStatus
}

// WorkflowRun tracks the state of a running workflow.
type WorkflowRun struct {
	ID        string
	Name      string
	Status    WorkflowStatus
	Input     map[string]any
	Results   map[string]*StepResult
	Error     error
	StartedAt time.Time
}

// Option configures a TaskEngine.
type Option func(*TaskEngine)

// WithConcurrency sets the max concurrent workers.
func WithConcurrency(n int) Option {
	// Below 1 counts as 1 (until 29 Nov 2026, 0 made the first step wait for ever).
	return func(e *TaskEngine) {
		if n < 1 {
			n = 1
		}
		e.concurrency = n
	}
}

// WithRetries sets the per-step retry count.
func WithRetries(n int) Option {
	// Below zero counts as none (6 Dec 2026: -1 made no try at all, so the step never ran and Run
	// reported no error).
	return func(e *TaskEngine) {
		if n < 0 {
			n = 0
		}
		e.retries = n
	}
}

// TaskEngine orchestrates multi-step DAG workflows.
type TaskEngine struct {
	mu sync.RWMutex

	workflows   map[string][]Step         // workflow name -> step definitions
	runs        map[string]*workflowState // run ID -> state
	concurrency int
	retries     int

	// Events
	eventMu        sync.RWMutex
	listeners      map[string][]teListenerEntry
	nextListenerID int
}

// TaskEvent and TaskState for L3 state-machine integration.
type TaskState string

const (
	taskPending   TaskState = "pending"
	taskRunning   TaskState = "running"
	taskCompleted TaskState = "completed"
	taskFailed    TaskState = "failed"
)

// TaskEvent represents a lifecycle event emitted by the task engine.
type TaskEvent string

const (
	taskStart    TaskEvent = "start"
	taskComplete TaskEvent = "complete"
	taskFail     TaskEvent = "fail"
)

type teListenerEntry struct {
	id int
	fn func(any)
}

type workflowState struct {
	mu      sync.Mutex
	run     *WorkflowRun
	ctx     context.Context
	cancel  context.CancelFunc
	steps   []Step
	results map[string]*StepResult
	humanCh map[string]chan map[string]any // step name -> human input channel
	resumed chan struct{}                  // closed by Resume; nil when not paused
	failed  bool                           // a step has failed: no other step starts
	ended   bool                           // Run has its answer: a step still running adds nothing to it
	done    chan struct{}
}

// snapshot gives a copy of the run as it is now, its results too. Until 25 Dec 2026 the copies RunID and
// List gave out shared the map the engine writes the results to, and a caller that read it during a run
// could end the whole program. The caller holds ws.mu.
func (ws *workflowState) snapshot() *WorkflowRun {
	run := *ws.run
	run.Results = make(map[string]*StepResult, len(ws.results))
	for name, result := range ws.results {
		run.Results[name] = result
	}
	return &run
}

// setStatus is for the run's own steps: what a caller said, Pause or Cancel, stays.
func (ws *workflowState) setStatus(status WorkflowStatus) {
	ws.mu.Lock()
	defer ws.mu.Unlock()
	if ws.resumed == nil && ws.run.Status != StatusCancelled {
		ws.run.Status = status
	}
}

// hasEnded tells whether the run came to its end. The caller holds ws.mu.
func (ws *workflowState) hasEnded() bool {
	return ws.run.Status == StatusCompleted || ws.run.Status == StatusFailed || ws.run.Status == StatusCancelled
}

// errNotStarted is what a step reports when it did not start because another had failed.
var errNotStarted = errors.New("task-engine: not started, another step failed")

// New creates a TaskEngine.
func New(opts ...Option) *TaskEngine {
	e := &TaskEngine{
		workflows:   make(map[string][]Step),
		runs:        make(map[string]*workflowState),
		concurrency: 4,
		retries:     0,
		listeners:   make(map[string][]teListenerEntry),
	}
	for _, o := range opts {
		o(e)
	}
	return e
}

// Define registers a workflow template. Returns an error if the DAG contains a cycle.
func (e *TaskEngine) Define(name string, steps []Step) error {
	// Cycle detection via topological sort (Kahn's algorithm).
	inDegree := make(map[string]int)
	dependents := make(map[string][]string)
	stepNames := make(map[string]bool)

	for _, s := range steps {
		// Two steps with one name are refused (until 29 Nov 2026 they were merged).
		if stepNames[s.Name] {
			return fmt.Errorf("workflow %q has two steps named %q", name, s.Name)
		}
		stepNames[s.Name] = true
		if _, ok := inDegree[s.Name]; !ok {
			inDegree[s.Name] = 0
		}
		for _, dep := range s.DependsOn {
			dependents[dep] = append(dependents[dep], s.Name)
			inDegree[s.Name]++
		}
	}

	var queue []string
	for name, deg := range inDegree {
		if deg == 0 {
			queue = append(queue, name)
		}
	}

	visited := 0
	for len(queue) > 0 {
		node := queue[0]
		queue = queue[1:]
		visited++
		for _, dep := range dependents[node] {
			inDegree[dep]--
			if inDegree[dep] == 0 {
				queue = append(queue, dep)
			}
		}
	}

	if visited != len(stepNames) {
		return fmt.Errorf("workflow %q contains a cycle in its DAG", name)
	}

	e.mu.Lock()
	defer e.mu.Unlock()
	e.workflows[name] = steps
	return nil
}

// newTaskStateMachine creates an L3 state-machine for per-step lifecycle tracking.
func newTaskStateMachine() *statemachine.Machine[TaskState, TaskEvent, struct{}] {
	return statemachine.New(statemachine.Config[TaskState, TaskEvent, struct{}]{
		Initial: taskPending,
		States: map[TaskState]statemachine.StateConfig[TaskState, TaskEvent, struct{}]{
			taskPending: {
				On: map[TaskEvent]statemachine.Transition[TaskState, TaskEvent, struct{}]{
					taskStart: {Target: taskRunning},
				},
			},
			taskRunning: {
				On: map[TaskEvent]statemachine.Transition[TaskState, TaskEvent, struct{}]{
					taskComplete: {Target: taskCompleted},
					taskFail:     {Target: taskFailed},
				},
			},
			taskCompleted: {},
			taskFailed:    {},
		},
	})
}

// Run starts a workflow and returns when it completes.
func (e *TaskEngine) Run(ctx context.Context, name string, input map[string]any) (map[string]*StepResult, error) {
	e.mu.RLock()
	steps, ok := e.workflows[name]
	e.mu.RUnlock()
	if !ok {
		return nil, fmt.Errorf("workflow %q not defined", name)
	}

	id := generateRunID()
	runCtx, cancel := context.WithCancel(ctx)
	defer cancel()

	ws := &workflowState{
		run: &WorkflowRun{
			ID:        id,
			Name:      name,
			Status:    StatusRunning,
			Input:     input,
			StartedAt: time.Now(),
		},
		ctx:     runCtx,
		cancel:  cancel,
		steps:   steps,
		results: make(map[string]*StepResult),
		humanCh: make(map[string]chan map[string]any),
		done:    make(chan struct{}),
	}

	// Pre-create human input channels.
	for _, step := range steps {
		if step.Type == StepHuman {
			ws.humanCh[step.Name] = make(chan map[string]any, 1)
		}
	}

	e.mu.Lock()
	e.runs[id] = ws
	e.mu.Unlock()

	// Execute workflow.
	err := e.executeDAG(ws)

	// A cancelled run stays cancelled, and one paused during its last steps has completed. Until
	// 25 Dec 2026 the first ended as failed, with "workflow:failed", and the second stayed paused for ever.
	ws.mu.Lock()
	ws.ended = true
	switch {
	case ws.run.Status == StatusCancelled:
		if err == nil { // cancelled as its last step ended
			err = context.Canceled
		}
	case err != nil:
		ws.run.Status = StatusFailed
	default:
		ws.run.Status = StatusCompleted
	}
	ws.run.Error = err
	ended := ws.snapshot()
	ws.mu.Unlock()

	close(ws.done)

	if ended.Status == StatusCompleted {
		e.emit("workflow:complete", ended)
	} else if ended.Status == StatusFailed {
		e.emit("workflow:failed", ended)
	}

	// Clean up completed/failed workflow runs to avoid unbounded growth.
	e.cleanupRuns()

	return ended.Results, err
}

// RunID returns the status of a workflow run.
func (e *TaskEngine) RunID(id string) (*WorkflowRun, error) {
	e.mu.RLock()
	ws, ok := e.runs[id]
	e.mu.RUnlock()
	if !ok {
		return nil, fmt.Errorf("run %q not found", id)
	}

	ws.mu.Lock()
	defer ws.mu.Unlock()
	return ws.snapshot(), nil
}

// Pause pauses a running workflow.
func (e *TaskEngine) Pause(id string) error {
	e.mu.RLock()
	ws, ok := e.runs[id]
	e.mu.RUnlock()
	if !ok {
		return fmt.Errorf("run %q not found", id)
	}

	ws.mu.Lock()
	if ws.run.Status != StatusRunning {
		ws.mu.Unlock()
		return fmt.Errorf("workflow not running")
	}
	ws.resumed = make(chan struct{})
	ws.run.Status = StatusPaused
	ws.mu.Unlock()
	return nil
}

// Resume resumes a paused workflow.
func (e *TaskEngine) Resume(id string) error {
	e.mu.RLock()
	ws, ok := e.runs[id]
	e.mu.RUnlock()
	if !ok {
		return fmt.Errorf("run %q not found", id)
	}

	ws.mu.Lock()
	if ws.run.Status != StatusPaused {
		ws.mu.Unlock()
		return fmt.Errorf("workflow not paused")
	}
	// Every step that waits hears it. Until 25 Dec 2026 one of them did, and the others, and with them
	// Run, waited for ever.
	close(ws.resumed)
	ws.resumed = nil
	ws.run.Status = StatusRunning
	ws.mu.Unlock()
	return nil
}

// Cancel cancels a workflow that has not ended. One that has stays as it ended.
func (e *TaskEngine) Cancel(id string) error {
	e.mu.RLock()
	ws, ok := e.runs[id]
	e.mu.RUnlock()
	if !ok {
		return fmt.Errorf("run %q not found", id)
	}

	ws.mu.Lock()
	if !ws.hasEnded() {
		ws.run.Status = StatusCancelled
	}
	ws.mu.Unlock()
	ws.cancel()
	return nil
}

// Inject provides human input for a waiting step.
func (e *TaskEngine) Inject(id, stepName string, data map[string]any) error {
	e.mu.RLock()
	ws, ok := e.runs[id]
	e.mu.RUnlock()
	if !ok {
		return fmt.Errorf("run %q not found", id)
	}

	ch, ok := ws.humanCh[stepName]
	if !ok {
		return fmt.Errorf("step %q is not a human step", stepName)
	}

	select {
	case ch <- data:
		return nil
	default:
		return fmt.Errorf("step %q not waiting for input", stepName)
	}
}

// List returns all workflow runs matching an optional status filter.
func (e *TaskEngine) List(status WorkflowStatus) []*WorkflowRun {
	e.mu.RLock()
	defer e.mu.RUnlock()

	var runs []*WorkflowRun
	for _, ws := range e.runs {
		ws.mu.Lock()
		if status == "" || ws.run.Status == status {
			runs = append(runs, ws.snapshot())
		}
		ws.mu.Unlock()
	}
	return runs
}

// On registers an event listener. Returns unsubscribe function.
// Events: "step:start", "step:complete", "step:error", "workflow:complete", "workflow:failed", "waiting"
func (e *TaskEngine) On(event string, fn func(any)) func() {
	e.eventMu.Lock()
	id := e.nextListenerID
	e.nextListenerID++
	e.listeners[event] = append(e.listeners[event], teListenerEntry{id: id, fn: fn})
	e.eventMu.Unlock()
	return func() {
		e.eventMu.Lock()
		defer e.eventMu.Unlock()
		ls := e.listeners[event]
		for i, entry := range ls {
			if entry.id == id {
				e.listeners[event] = append(ls[:i], ls[i+1:]...)
				break
			}
		}
	}
}

func (e *TaskEngine) emit(event string, data any) {
	e.eventMu.RLock()
	entries := make([]teListenerEntry, len(e.listeners[event]))
	copy(entries, e.listeners[event])
	e.eventMu.RUnlock()
	for _, entry := range entries {
		func() {
			defer func() { recover() }()
			entry.fn(data)
		}()
	}
}

// executeDAG runs the workflow steps respecting dependencies via topological execution.
func (e *TaskEngine) executeDAG(ws *workflowState) error {
	// Build dependency graph.
	stepMap := make(map[string]Step)
	for _, s := range ws.steps {
		stepMap[s.Name] = s
	}

	// Compute in-degree and dependents.
	inDegree := make(map[string]int)
	dependents := make(map[string][]string) // step -> steps that depend on it

	for _, s := range ws.steps {
		if _, ok := inDegree[s.Name]; !ok {
			inDegree[s.Name] = 0
		}
		for _, dep := range s.DependsOn {
			dependents[dep] = append(dependents[dep], s.Name)
			inDegree[s.Name]++
		}
	}

	// Use a channel to report step completions back to the main scheduler.
	type stepDone struct {
		name string
		err  error
	}
	doneCh := make(chan stepDone, len(ws.steps))
	sem := make(chan struct{}, e.concurrency)

	// Launch a step in a goroutine.
	launchStep := func(name string) {
		step := stepMap[name]
		select {
		case sem <- struct{}{}: // acquire semaphore
		case <-ws.ctx.Done(): // cancelled while the steps before it run: it does not start
			doneCh <- stepDone{name: name, err: ws.ctx.Err()}
			return
		}
		go func(s Step) {
			defer func() { <-sem }()

			// Check for pause before executing.
			for {
				ws.mu.Lock()
				resumed := ws.resumed
				ws.mu.Unlock()
				if resumed == nil {
					break
				}
				select {
				case <-resumed:
				case <-ws.ctx.Done():
					doneCh <- stepDone{name: s.Name, err: ws.ctx.Err()}
					return
				}
			}

			// Once a step has failed, no other step starts (until 29 Nov 2026 a step that had
			// become ready before the failure was seen still ran).
			ws.mu.Lock()
			stopped := ws.failed
			ws.mu.Unlock()
			if stopped {
				doneCh <- stepDone{name: s.Name, err: errNotStarted}
				return
			}

			result := e.executeStep(ws, s)

			ws.mu.Lock()
			if !ws.ended {
				ws.results[s.Name] = result
			}
			if result.Error != nil {
				ws.failed = true
			}
			ws.mu.Unlock()

			doneCh <- stepDone{name: s.Name, err: result.Error}
		}(step)
	}

	// Run in waves, as in Python and TypeScript: every step whose dependencies have all completed
	// starts, in the order the workflow lists them, and the next wave starts when this one has
	// ended. Until 29 Nov 2026 Go started a step as soon as its dependencies were done, so the
	// order, and which steps ran before a failure, differed from the other two.
	inFlight := 0
	completed := 0
	total := len(ws.steps)
	launched := make(map[string]bool)
	launchWave := func() {
		for _, s := range ws.steps {
			if !launched[s.Name] && inDegree[s.Name] == 0 {
				launched[s.Name] = true
				launchStep(s.Name)
				inFlight++
			}
		}
	}
	launchWave()

	var firstErr error

	for completed < total && inFlight > 0 {
		select {
		case <-ws.ctx.Done():
			return ws.ctx.Err()
		case d := <-doneCh:
			inFlight--
			completed++

			if d.err != nil {
				if firstErr == nil && !errors.Is(d.err, errNotStarted) {
					firstErr = d.err
				}
			} else {
				for _, dep := range dependents[d.name] {
					inDegree[dep]--
				}
			}
			if inFlight == 0 && firstErr == nil {
				launchWave()
			}
		}
	}

	return firstErr
}

func (e *TaskEngine) executeStep(ws *workflowState, step Step) *StepResult {
	start := time.Now()
	// Use L3 state-machine for per-step lifecycle tracking.
	sm := newTaskStateMachine()
	sm.Send(taskStart)

	e.emit("step:start", map[string]any{"step": step.Name, "run": ws.run.ID})

	// Handle human steps.
	if step.Type == StepHuman {
		ws.setStatus(StatusWaiting)
		e.emit("waiting", map[string]any{"step": step.Name, "run": ws.run.ID})

		ch := ws.humanCh[step.Name]
		select {
		case data := <-ch:
			ws.setStatus(StatusRunning)

			result := &StepResult{
				Name:     step.Name,
				Output:   data,
				Duration: time.Since(start),
				Status:   StatusCompleted,
			}
			e.emit("step:complete", map[string]any{"step": step.Name, "result": result})
			return result
		case <-ws.ctx.Done():
			return &StepResult{
				Name:     step.Name,
				Error:    ws.ctx.Err(),
				Duration: time.Since(start),
				Status:   StatusCancelled,
			}
		}
	}

	// Automatic step: build input from dependencies.
	input := make(map[string]any)
	for k, v := range ws.run.Input {
		input[k] = v
	}
	// Add dependency outputs.
	ws.mu.Lock()
	for _, dep := range step.DependsOn {
		if r, ok := ws.results[dep]; ok && r.Output != nil {
			input[dep] = r.Output
		}
	}
	ws.mu.Unlock()

	// Execute with retries.
	var lastErr error
	var output any

	for attempt := 0; attempt <= e.retries; attempt++ {
		if ws.ctx.Err() != nil {
			return &StepResult{
				Name:     step.Name,
				Error:    ws.ctx.Err(),
				Duration: time.Since(start),
				Status:   StatusCancelled,
			}
		}

		var err error
		func() {
			defer func() {
				if r := recover(); r != nil {
					err = fmt.Errorf("step %q panic: %v", step.Name, r)
				}
			}()
			output, err = step.Fn(ws.ctx, input)
		}()

		if err == nil {
			sm.Send(taskComplete)
			result := &StepResult{
				Name:     step.Name,
				Output:   output,
				Duration: time.Since(start),
				Status:   StatusCompleted,
			}
			e.emit("step:complete", map[string]any{"step": step.Name, "result": result})
			return result
		}
		lastErr = err
	}

	sm.Send(taskFail)
	result := &StepResult{
		Name:     step.Name,
		Error:    lastErr,
		Duration: time.Since(start),
		Status:   StatusFailed,
	}
	e.emit("step:error", map[string]any{"step": step.Name, "error": lastErr})
	return result
}

// cleanupRuns removes completed and failed runs that are older than the most
// recent 100 to prevent unbounded memory growth.
func (e *TaskEngine) cleanupRuns() {
	e.mu.Lock()
	defer e.mu.Unlock()

	const maxRetained = 100
	if len(e.runs) <= maxRetained {
		return
	}

	for id, ws := range e.runs {
		ws.mu.Lock()
		status := ws.run.Status
		ws.mu.Unlock()
		if status == StatusCompleted || status == StatusFailed || status == StatusCancelled {
			delete(e.runs, id)
		}
		if len(e.runs) <= maxRetained {
			break
		}
	}
}

func generateRunID() string {
	b := make([]byte, 8)
	rand.Read(b)
	return "run-" + hex.EncodeToString(b)
}
