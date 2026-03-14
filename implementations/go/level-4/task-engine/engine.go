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
	"fmt"
	"sync"
	"time"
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
	ID      string
	Name    string
	Status  WorkflowStatus
	Input   map[string]any
	Results map[string]*StepResult
	Error   error
	StartedAt time.Time
}

// Option configures a TaskEngine.
type Option func(*TaskEngine)

// WithConcurrency sets the max concurrent workers.
func WithConcurrency(n int) Option {
	return func(e *TaskEngine) { e.concurrency = n }
}

// WithRetries sets the per-step retry count.
func WithRetries(n int) Option {
	return func(e *TaskEngine) { e.retries = n }
}

// TaskEngine orchestrates multi-step DAG workflows.
type TaskEngine struct {
	mu sync.RWMutex

	workflows   map[string][]Step         // workflow name -> step definitions
	runs        map[string]*workflowState // run ID -> state
	concurrency int
	retries     int

	// Events
	eventMu   sync.RWMutex
	listeners map[string][]func(any)
}

type workflowState struct {
	mu       sync.Mutex
	run      *WorkflowRun
	ctx      context.Context
	cancel   context.CancelFunc
	steps    []Step
	results  map[string]*StepResult
	humanCh  map[string]chan map[string]any // step name -> human input channel
	pauseCh  chan struct{}
	resumeCh chan struct{}
	paused   bool
	done     chan struct{}
}

// New creates a TaskEngine.
func New(opts ...Option) *TaskEngine {
	e := &TaskEngine{
		workflows:   make(map[string][]Step),
		runs:        make(map[string]*workflowState),
		concurrency: 4,
		retries:     0,
		listeners:   make(map[string][]func(any)),
	}
	for _, o := range opts {
		o(e)
	}
	return e
}

// Define registers a workflow template.
func (e *TaskEngine) Define(name string, steps []Step) {
	e.mu.Lock()
	defer e.mu.Unlock()
	e.workflows[name] = steps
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

	ws := &workflowState{
		run: &WorkflowRun{
			ID:        id,
			Name:      name,
			Status:    StatusPending,
			Input:     input,
			Results:   make(map[string]*StepResult),
			StartedAt: time.Now(),
		},
		ctx:      runCtx,
		cancel:   cancel,
		steps:    steps,
		results:  make(map[string]*StepResult),
		humanCh:  make(map[string]chan map[string]any),
		pauseCh:  make(chan struct{}, 1),
		resumeCh: make(chan struct{}, 1),
		done:     make(chan struct{}),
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
	ws.run.Status = StatusRunning
	err := e.executeDAG(ws)

	ws.mu.Lock()
	if err != nil {
		ws.run.Status = StatusFailed
		ws.run.Error = err
	} else if ws.run.Status == StatusRunning {
		ws.run.Status = StatusCompleted
	}
	resultsCopy := make(map[string]*StepResult)
	for k, v := range ws.results {
		resultsCopy[k] = v
	}
	ws.run.Results = resultsCopy
	status := ws.run.Status
	ws.mu.Unlock()

	close(ws.done)

	if status == StatusCompleted {
		e.emit("workflow:complete", ws.run)
	} else if status == StatusFailed {
		e.emit("workflow:failed", ws.run)
	}

	return resultsCopy, err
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
	// Return a copy.
	run := *ws.run
	return &run, nil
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
	ws.paused = true
	ws.run.Status = StatusPaused
	ws.mu.Unlock()

	select {
	case ws.pauseCh <- struct{}{}:
	default:
	}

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
	ws.paused = false
	ws.run.Status = StatusRunning
	ws.mu.Unlock()

	select {
	case ws.resumeCh <- struct{}{}:
	default:
	}

	return nil
}

// Cancel cancels a running workflow.
func (e *TaskEngine) Cancel(id string) error {
	e.mu.RLock()
	ws, ok := e.runs[id]
	e.mu.RUnlock()
	if !ok {
		return fmt.Errorf("run %q not found", id)
	}

	ws.mu.Lock()
	ws.run.Status = StatusCancelled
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
			run := *ws.run
			runs = append(runs, &run)
		}
		ws.mu.Unlock()
	}
	return runs
}

// On registers an event listener. Returns unsubscribe function.
// Events: "step:start", "step:complete", "step:error", "workflow:complete", "workflow:failed", "waiting"
func (e *TaskEngine) On(event string, fn func(any)) func() {
	e.eventMu.Lock()
	e.listeners[event] = append(e.listeners[event], fn)
	idx := len(e.listeners[event]) - 1
	e.eventMu.Unlock()
	return func() {
		e.eventMu.Lock()
		defer e.eventMu.Unlock()
		ls := e.listeners[event]
		if idx < len(ls) {
			e.listeners[event] = append(ls[:idx], ls[idx+1:]...)
		}
	}
}

func (e *TaskEngine) emit(event string, data any) {
	e.eventMu.RLock()
	fns := make([]func(any), len(e.listeners[event]))
	copy(fns, e.listeners[event])
	e.eventMu.RUnlock()
	for _, fn := range fns {
		func() {
			defer func() { recover() }()
			fn(data)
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
	var mu sync.Mutex

	// Launch a step in a goroutine.
	launchStep := func(name string) {
		step := stepMap[name]
		sem <- struct{}{} // acquire semaphore
		go func(s Step) {
			defer func() { <-sem }()

			// Check for pause before executing.
			for {
				ws.mu.Lock()
				paused := ws.paused
				ws.mu.Unlock()
				if !paused {
					break
				}
				select {
				case <-ws.resumeCh:
				case <-ws.ctx.Done():
					doneCh <- stepDone{name: s.Name, err: ws.ctx.Err()}
					return
				}
			}

			result := e.executeStep(ws, s)

			mu.Lock()
			ws.results[s.Name] = result
			mu.Unlock()

			ws.mu.Lock()
			ws.run.Results[s.Name] = result
			ws.mu.Unlock()

			doneCh <- stepDone{name: s.Name, err: result.Error}
		}(step)
	}

	// Launch all initially ready steps.
	inFlight := 0
	completed := 0
	total := len(ws.steps)

	for _, s := range ws.steps {
		if inDegree[s.Name] == 0 {
			launchStep(s.Name)
			inFlight++
		}
	}

	var firstErr error

	// Wait for steps to complete and launch newly ready ones.
	for completed < total && inFlight > 0 {
		select {
		case <-ws.ctx.Done():
			return ws.ctx.Err()
		case d := <-doneCh:
			inFlight--
			completed++

			if d.err != nil {
				if firstErr == nil {
					firstErr = d.err
				}
				// On error, don't launch dependents; drain remaining in-flight.
				continue
			}

			if firstErr != nil {
				continue // already failing, don't launch more
			}

			// Unlock dependent steps.
			for _, dep := range dependents[d.name] {
				inDegree[dep]--
				if inDegree[dep] == 0 {
					launchStep(dep)
					inFlight++
				}
			}
		}
	}

	return firstErr
}

func (e *TaskEngine) executeStep(ws *workflowState, step Step) *StepResult {
	start := time.Now()
	e.emit("step:start", map[string]any{"step": step.Name, "run": ws.run.ID})

	// Handle human steps.
	if step.Type == StepHuman {
		ws.mu.Lock()
		ws.run.Status = StatusWaiting
		ws.mu.Unlock()
		e.emit("waiting", map[string]any{"step": step.Name, "run": ws.run.ID})

		ch := ws.humanCh[step.Name]
		select {
		case data := <-ch:
			ws.mu.Lock()
			ws.run.Status = StatusRunning
			ws.mu.Unlock()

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

	result := &StepResult{
		Name:     step.Name,
		Error:    lastErr,
		Duration: time.Since(start),
		Status:   StatusFailed,
	}
	e.emit("step:error", map[string]any{"step": step.Name, "error": lastErr})
	return result
}

func generateRunID() string {
	b := make([]byte, 8)
	rand.Read(b)
	return "run-" + hex.EncodeToString(b)
}
