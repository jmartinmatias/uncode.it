// Package agent provides an autonomous AI agent organism with planning,
// tool execution, memory persistence, safety limits, cost tracking, and
// self-correction. It composes all L4 organ patterns: task engine (plan
// execution as DAGs), event bus (tool calls and observation routing),
// data pipeline (input processing), API gateway (instruction interface),
// and notification system (result delivery).
//
// This is Level 5: pure composition, zero new primitives. The agent is the
// organism that, given specs, builds all other organisms.
package agent

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"errors"
	"fmt"
	"strings"
	"sync"
	"sync/atomic"
	"time"
)

// --- Agent State Machine ---

// AgentState represents the agent lifecycle.
type AgentState string

const (
	StateIdle      AgentState = "idle"
	StatePlanning  AgentState = "planning"
	StateExecuting AgentState = "executing"
	StateReporting AgentState = "reporting"
	StateStopped   AgentState = "stopped"
	StateError     AgentState = "error"
)

// --- Tool Interface ---

// Tool is a capability the agent can invoke.
type Tool interface {
	Name() string
	Description() string
	Execute(ctx context.Context, input map[string]any) (any, error)
}

// ToolFunc is a convenience adapter for simple tool functions.
type ToolFunc struct {
	ToolName string
	Desc     string
	Fn       func(ctx context.Context, input map[string]any) (any, error)
}

func (t *ToolFunc) Name() string        { return t.ToolName }
func (t *ToolFunc) Description() string { return t.Desc }
func (t *ToolFunc) Execute(ctx context.Context, input map[string]any) (any, error) {
	return t.Fn(ctx, input)
}

// --- Planner Interface ---

// Step represents a planned action.
// Coster is a tool with its own cost per call (added 29 Nov 2026). A tool that is not a Coster
// costs 0.01 a call.
type Coster interface {
	Cost() float64
}

// CostedTool gives a tool a cost per call.
type CostedTool struct {
	Tool
	Price float64
}

// Cost is the price of one call.
func (t CostedTool) Cost() float64 { return t.Price }

func toolCost(t Tool) float64 {
	if c, ok := t.(Coster); ok {
		return c.Cost()
	}
	return 0.01
}

// SafetyError is a call the guardrails refused before it ran: Reason is "denied", "cost" or "steps".
type SafetyError struct {
	Reason string
	Tool   string
	Msg    string
}

func (e *SafetyError) Error() string { return e.Msg }

type Step struct {
	ID        string
	ToolName  string
	Input     map[string]any
	DependsOn []string
}

// Plan is a decomposed task.
type Plan struct {
	Steps []Step
}

// Planner decomposes a task into executable steps.
type Planner interface {
	Plan(ctx context.Context, task string, memory *MemorySnapshot) (*Plan, error)
	Replan(ctx context.Context, task string, failedStep string, err error, memory *MemorySnapshot) (*Plan, error)
}

// --- Memory ---

// MemoryEntry is a single memory record.
type MemoryEntry struct {
	Key       string
	Value     any
	Timestamp time.Time
}

// MemorySnapshot captures the agent's current memory state.
type MemorySnapshot struct {
	Entries []MemoryEntry
	Facts   map[string]any
}

// --- Configuration ---

// SafetyConfig defines agent guardrails.
type SafetyConfig struct {
	MaxSteps       int           // max steps per task
	MaxCost        float64       // max cost per task
	MaxDuration    time.Duration // max time per task
	AllowedTools   []string      // tool allowlist (empty = all)
	ForbiddenTools []string      // tool denylist
	MaxRetries     int           // tries after a failed call of a tool (added 29 Nov 2026); 0 unless set, in all three languages since 6 Dec 2026
}

// Config configures an Agent.
type Config struct {
	Name    string
	Tools   []Tool
	Planner Planner
	Safety  SafetyConfig
}

// --- Result Types ---

// StepResult records the outcome of a single step.
type StepResult struct {
	StepID   string
	ToolName string
	Input    map[string]any
	Output   any
	Error    error
	Duration time.Duration
	Cost     float64
}

// TaskResult records the outcome of a full task.
type TaskResult struct {
	Task     string
	Steps    []StepResult
	Output   any
	Error    error
	Cost     float64
	Duration time.Duration
}

// AgentStatus reports the agent's current status.
type AgentStatus struct {
	State       AgentState
	TasksRun    int64
	TotalCost   float64
	CurrentTask string
}

// --- Event Bus ---

type eventBus struct {
	mu   sync.RWMutex
	subs map[string][]func(any)
	// Each subscription has an id, and its unsubscribe function removes the one with that id.
	// Until 29 Nov 2026 it removed the one at the position it was added at: once an earlier one was
	// removed, that was another subscription, or none (BUGS row 417).
	ids  map[string][]int
	next int
}

func newEventBus() *eventBus {
	return &eventBus{subs: make(map[string][]func(any)), ids: make(map[string][]int)}
}

func (b *eventBus) emit(event string, data any) {
	b.mu.RLock()
	fns := make([]func(any), len(b.subs[event]))
	copy(fns, b.subs[event])
	b.mu.RUnlock()
	for _, fn := range fns {
		func() {
			defer func() { recover() }()
			fn(data)
		}()
	}
}

func (b *eventBus) subscribe(event string, fn func(any)) func() {
	b.mu.Lock()
	id := b.next
	b.next++
	b.subs[event] = append(b.subs[event], fn)
	b.ids[event] = append(b.ids[event], id)
	b.mu.Unlock()
	return func() {
		b.mu.Lock()
		defer b.mu.Unlock()
		for i, x := range b.ids[event] {
			if x == id {
				s := b.subs[event]
				b.subs[event] = append(s[:i], s[i+1:]...)
				b.ids[event] = append(b.ids[event][:i], b.ids[event][i+1:]...)
				return
			}
		}
	}
}

// --- Agent ---

// Agent is an autonomous task-executing organism.
type Agent struct {
	mu     sync.RWMutex
	config Config
	state  AgentState

	// Tool registry
	tools map[string]Tool

	// Memory
	memoryMu sync.RWMutex
	memory   map[string]MemoryEntry
	facts    map[string]any

	// Event bus
	events *eventBus

	// Stats
	tasksRun  int64
	totalCost float64
	costMu    sync.Mutex
	// This run's spending and calls: the limits hold per task (rules proved in Lean, Level5.lean).
	runCost     float64
	runSteps    int
	currentTask string

	// Lifecycle
	cancel context.CancelFunc
}

// New creates an Agent.
func New(cfg Config) *Agent {
	tools := make(map[string]Tool)
	for _, t := range cfg.Tools {
		tools[t.Name()] = t
	}

	if cfg.Safety.MaxSteps == 0 {
		cfg.Safety.MaxSteps = 100
	}
	if cfg.Safety.MaxDuration == 0 {
		cfg.Safety.MaxDuration = 5 * time.Minute
	}

	return &Agent{
		config: cfg,
		state:  StateIdle,
		tools:  tools,
		memory: make(map[string]MemoryEntry),
		facts:  make(map[string]any),
		events: newEventBus(),
	}
}

// Run executes a task: plan -> execute steps -> report result.
func (a *Agent) Run(ctx context.Context, task string) (*TaskResult, error) {
	a.mu.Lock()
	if a.state == StateStopped {
		a.mu.Unlock()
		return nil, fmt.Errorf("agent is stopped")
	}
	a.state = StatePlanning
	a.currentTask = task
	a.mu.Unlock()
	a.costMu.Lock()
	a.runCost, a.runSteps = 0, 0
	a.costMu.Unlock()

	start := time.Now()

	// Apply safety timeout.
	taskCtx, cancel := context.WithTimeout(ctx, a.config.Safety.MaxDuration)
	defer cancel()

	a.mu.Lock()
	a.cancel = cancel
	a.mu.Unlock()

	a.events.emit("think", map[string]any{"task": task, "phase": "planning"})

	// Get memory snapshot for planner.
	snapshot := a.Memory()

	// Plan.
	plan, err := a.config.Planner.Plan(taskCtx, task, snapshot)
	if err != nil {
		a.mu.Lock()
		a.state = StateError
		a.mu.Unlock()
		a.events.emit("error", map[string]any{"phase": "planning", "error": err})
		return &TaskResult{Task: task, Error: err, Duration: time.Since(start)}, err
	}

	a.events.emit("plan", map[string]any{"task": task, "steps": len(plan.Steps)})

	// Safety: check step count.

	// Execute.
	a.mu.Lock()
	a.state = StateExecuting
	a.mu.Unlock()

	result := a.executePlan(taskCtx, task, plan, start)

	// Report.
	a.mu.Lock()
	a.state = StateReporting
	a.mu.Unlock()

	atomic.AddInt64(&a.tasksRun, 1)
	a.costMu.Lock()
	a.totalCost += result.Cost
	a.costMu.Unlock()

	a.events.emit("cost", map[string]any{"task": task, "cost": result.Cost})

	if result.Error != nil {
		a.events.emit("error", map[string]any{"task": task, "error": result.Error})
	} else {
		a.events.emit("complete", map[string]any{"task": task, "result": result})
	}

	// Store result in memory.
	a.Remember("last_task", task)
	a.Remember("last_result", result.Output)

	a.mu.Lock()
	a.state = StateIdle
	a.currentTask = ""
	a.mu.Unlock()

	return result, result.Error
}

// executePlan runs steps respecting dependencies (DAG execution).
func (a *Agent) executePlan(ctx context.Context, task string, plan *Plan, startTime time.Time) *TaskResult {
	results := make(map[string]*StepResult)
	var resultsMu sync.Mutex
	var stepResults []StepResult
	var totalCost float64

	// Build dependency graph.
	inDegree := make(map[string]int)
	dependents := make(map[string][]string)
	stepMap := make(map[string]Step)

	for _, s := range plan.Steps {
		stepMap[s.ID] = s
		if _, ok := inDegree[s.ID]; !ok {
			inDegree[s.ID] = 0
		}
		for _, dep := range s.DependsOn {
			dependents[dep] = append(dependents[dep], s.ID)
			inDegree[s.ID]++
		}
	}

	type stepDone struct {
		id  string
		err error
	}
	doneCh := make(chan stepDone, len(plan.Steps))

	launchStep := func(step Step) {
		go func() {
			result := a.executeStep(ctx, step, results, &resultsMu)
			resultsMu.Lock()
			results[step.ID] = result
			resultsMu.Unlock()
			doneCh <- stepDone{id: step.ID, err: result.Error}
		}()
	}

	// Launch ready steps.
	inFlight := 0
	completed := 0
	total := len(plan.Steps)

	for _, s := range plan.Steps {
		if inDegree[s.ID] == 0 {
			launchStep(s)
			inFlight++
		}
	}

	var firstErr error

	for completed < total && inFlight > 0 {
		select {
		case <-ctx.Done():
			return &TaskResult{
				Task:     task,
				Steps:    stepResults,
				Error:    ctx.Err(),
				Cost:     totalCost,
				Duration: time.Since(startTime),
			}
		case d := <-doneCh:
			inFlight--
			completed++

			resultsMu.Lock()
			if r, ok := results[d.id]; ok {
				stepResults = append(stepResults, *r)
				totalCost += r.Cost
			}
			resultsMu.Unlock()

			if d.err != nil {
				if firstErr == nil {
					firstErr = d.err
				}
				var refused *SafetyError
				if errors.As(d.err, &refused) {
					continue // a refusal by the guardrails ends the run: no re-planning around it
				}
				// Attempt self-correction via replanning.
				snapshot := a.Memory()
				newPlan, replanErr := a.config.Planner.Replan(ctx, task, d.id, d.err, snapshot)
				if replanErr != nil || newPlan == nil || len(newPlan.Steps) == 0 {
					continue // no recovery possible
				}
				// Execute recovery steps sequentially.
				for _, recoveryStep := range newPlan.Steps {
					recoveryResult := a.executeStep(ctx, recoveryStep, results, &resultsMu)
					resultsMu.Lock()
					results[recoveryStep.ID] = recoveryResult
					resultsMu.Unlock()
					stepResults = append(stepResults, *recoveryResult)
					totalCost += recoveryResult.Cost
					if recoveryResult.Error == nil {
						firstErr = nil // recovered
					}
				}
				continue
			}

			if firstErr != nil {
				continue
			}

			// Unlock dependents.
			for _, dep := range dependents[d.id] {
				inDegree[dep]--
				if inDegree[dep] == 0 {
					launchStep(stepMap[dep])
					inFlight++
				}
			}
		}
	}

	// Determine final output: last step's output.
	var finalOutput any
	if len(stepResults) > 0 {
		last := stepResults[len(stepResults)-1]
		if last.Error == nil {
			finalOutput = last.Output
		}
	}

	return &TaskResult{
		Task:     task,
		Steps:    stepResults,
		Output:   finalOutput,
		Error:    firstErr,
		Cost:     totalCost,
		Duration: time.Since(startTime),
	}
}

// executeStep runs a single step.
func (a *Agent) executeStep(ctx context.Context, step Step, results map[string]*StepResult, mu *sync.Mutex) *StepResult {
	start := time.Now()

	a.events.emit("tool:call", map[string]any{
		"step":  step.ID,
		"tool":  step.ToolName,
		"input": step.Input,
	})

	// Safety: check tool allowlist.
	tool, ok := a.tools[step.ToolName]
	if !ok {
		err := fmt.Errorf("tool %q not found", step.ToolName)
		return &StepResult{StepID: step.ID, ToolName: step.ToolName, Input: step.Input, Error: err, Duration: time.Since(start)}
	}

	input := make(map[string]any)
	for k, v := range step.Input {
		input[k] = v
	}
	mu.Lock()
	for _, dep := range step.DependsOn {
		if r, ok := results[dep]; ok && r.Output != nil {
			input["dep:"+dep] = r.Output
		}
	}
	mu.Unlock()

	// Every try is checked by the guardrails before it runs, counts as a step and costs the tool's
	// cost. Until 29 Nov 2026 every call cost 0.01 whatever the tool, the cost limit compared only
	// the cost of the tasks before this one, the step limit compared only the length of the plan,
	// and a failed call was not tried again.
	var output any
	var execErr error
	spent := 0.0
	for attempt := 0; attempt <= a.config.Safety.MaxRetries; attempt++ {
		cost := toolCost(tool)
		if err := a.reserve(step.ToolName, cost); err != nil {
			a.events.emit("tool:result", map[string]any{"step": step.ID, "error": err})
			return &StepResult{StepID: step.ID, ToolName: step.ToolName, Input: step.Input, Error: err, Duration: time.Since(start), Cost: spent}
		}
		spent += cost
		func() {
			defer func() {
				if r := recover(); r != nil {
					execErr = fmt.Errorf("tool %q panic: %v", step.ToolName, r)
				}
			}()
			output, execErr = tool.Execute(ctx, input)
		}()
		a.events.emit("tool:result", map[string]any{"step": step.ID, "output": output, "error": execErr, "cost": cost})
		if execErr == nil {
			break
		}
	}

	return &StepResult{StepID: step.ID, ToolName: step.ToolName, Input: step.Input, Output: output, Error: execErr,
		Duration: time.Since(start), Cost: spent}
}

// reserve refuses a call before it runs (a tool that is not allowed, one step past the step limit,
// a cost past the cost limit), else counts it against this run's limits. MaxCost 0 is no limit.
func (a *Agent) reserve(name string, cost float64) error {
	if err := a.checkToolAllowed(name); err != nil {
		return &SafetyError{Reason: "denied", Tool: name, Msg: err.Error()}
	}
	a.costMu.Lock()
	defer a.costMu.Unlock()
	if a.runSteps+1 > a.config.Safety.MaxSteps {
		return &SafetyError{Reason: "steps", Tool: name, Msg: fmt.Sprintf("max steps reached (%d)", a.config.Safety.MaxSteps)}
	}
	if a.config.Safety.MaxCost > 0 && a.runCost+cost > a.config.Safety.MaxCost {
		return &SafetyError{Reason: "cost", Tool: name, Msg: fmt.Sprintf("cost limit exceeded (%.2f + %.2f > %.2f)", a.runCost, cost, a.config.Safety.MaxCost)}
	}
	a.runSteps++
	a.runCost += cost
	return nil
}

func (a *Agent) checkToolAllowed(name string) error {
	safety := a.config.Safety

	// Check denylist.
	for _, forbidden := range safety.ForbiddenTools {
		if forbidden == name {
			return fmt.Errorf("tool %q is forbidden", name)
		}
	}

	// Check allowlist (if configured).
	if len(safety.AllowedTools) > 0 {
		for _, allowed := range safety.AllowedTools {
			if allowed == name {
				return nil
			}
		}
		return fmt.Errorf("tool %q not in allowlist", name)
	}

	return nil
}

// Status returns the agent's current status.
func (a *Agent) Status() AgentStatus {
	a.mu.RLock()
	state := a.state
	current := a.currentTask
	a.mu.RUnlock()

	a.costMu.Lock()
	cost := a.totalCost
	a.costMu.Unlock()

	return AgentStatus{
		State:       state,
		TasksRun:    atomic.LoadInt64(&a.tasksRun),
		TotalCost:   cost,
		CurrentTask: current,
	}
}

// Stop halts the agent, cancelling any running task.
func (a *Agent) Stop() {
	a.mu.Lock()
	defer a.mu.Unlock()

	if a.cancel != nil {
		a.cancel()
	}
	a.state = StateStopped
}

// --- Memory Operations ---

// Remember stores a fact in agent memory.
func (a *Agent) Remember(key string, value any) {
	a.memoryMu.Lock()
	defer a.memoryMu.Unlock()
	a.memory[key] = MemoryEntry{
		Key:       key,
		Value:     value,
		Timestamp: time.Now(),
	}
	a.facts[key] = value
}

// Recall retrieves a memory entry.
func (a *Agent) Recall(key string) (any, bool) {
	a.memoryMu.RLock()
	defer a.memoryMu.RUnlock()
	e, ok := a.memory[key]
	if !ok {
		return nil, false
	}
	return e.Value, true
}

// Forget removes a memory entry.
func (a *Agent) Forget(key string) {
	a.memoryMu.Lock()
	defer a.memoryMu.Unlock()
	delete(a.memory, key)
	delete(a.facts, key)
}

// Memory returns a snapshot of the agent's current memory.
func (a *Agent) Memory() *MemorySnapshot {
	a.memoryMu.RLock()
	defer a.memoryMu.RUnlock()

	entries := make([]MemoryEntry, 0, len(a.memory))
	for _, e := range a.memory {
		entries = append(entries, e)
	}

	facts := make(map[string]any, len(a.facts))
	for k, v := range a.facts {
		facts[k] = v
	}

	return &MemorySnapshot{
		Entries: entries,
		Facts:   facts,
	}
}

// On subscribes to agent events. Returns unsubscribe function.
// Events: "plan", "tool:call", "tool:result", "think", "complete", "error", "cost"
func (a *Agent) On(event string, fn func(any)) func() {
	return a.events.subscribe(event, fn)
}

// --- Helpers ---

func generateID() string {
	b := make([]byte, 8)
	rand.Read(b)
	return hex.EncodeToString(b)
}

// --- Built-in Planners ---

// SequentialPlanner creates a plan that runs tools in order.
type SequentialPlanner struct{}

func (p *SequentialPlanner) Plan(ctx context.Context, task string, memory *MemorySnapshot) (*Plan, error) {
	// Parse task as "tool1:input1 | tool2:input2 | ..."
	parts := strings.Split(task, "|")
	var steps []Step
	var prevID string

	for i, part := range parts {
		part = strings.TrimSpace(part)
		if part == "" {
			continue
		}

		colonIdx := strings.Index(part, ":")
		toolName := part
		input := make(map[string]any)
		if colonIdx >= 0 {
			toolName = strings.TrimSpace(part[:colonIdx])
			input["input"] = strings.TrimSpace(part[colonIdx+1:])
		}
		input["task"] = task

		stepID := fmt.Sprintf("step-%d", i)
		var deps []string
		if prevID != "" {
			deps = []string{prevID}
		}

		steps = append(steps, Step{
			ID:        stepID,
			ToolName:  toolName,
			Input:     input,
			DependsOn: deps,
		})
		prevID = stepID
	}

	if len(steps) == 0 {
		return nil, fmt.Errorf("no steps could be planned for task: %s", task)
	}

	return &Plan{Steps: steps}, nil
}

func (p *SequentialPlanner) Replan(ctx context.Context, task string, failedStep string, err error, memory *MemorySnapshot) (*Plan, error) {
	// No replan capability in sequential planner.
	return nil, fmt.Errorf("replan not supported")
}

// SingleStepPlanner creates a plan with exactly one step using the named tool.
type SingleStepPlanner struct {
	DefaultTool string
}

func (p *SingleStepPlanner) Plan(ctx context.Context, task string, memory *MemorySnapshot) (*Plan, error) {
	return &Plan{
		Steps: []Step{
			{
				ID:       "step-0",
				ToolName: p.DefaultTool,
				Input:    map[string]any{"task": task},
			},
		},
	}, nil
}

func (p *SingleStepPlanner) Replan(ctx context.Context, task string, failedStep string, err error, memory *MemorySnapshot) (*Plan, error) {
	return nil, fmt.Errorf("replan not supported")
}
