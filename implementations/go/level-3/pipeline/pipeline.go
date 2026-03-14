// Package pipeline implements a multi-stage data processing pipeline with
// error handling, rollback, retry, timeout, validation, and event callbacks.
// The pipeline is immutable: AddStage returns a new Pipeline.
package pipeline

import (
	"context"
	"fmt"
	"sync"
	"time"
)

// StageFunc is the function signature for a pipeline stage.
type StageFunc func(ctx context.Context, input any) (any, error)

// ValidateFunc validates the input before a stage runs.
type ValidateFunc func(input any) error

// RollbackFunc undoes the work of a completed stage on failure.
type RollbackFunc func(input any, err error)

// HandlerFunc is the signature for event callbacks.
type HandlerFunc func(data any)

// StageOptions configures optional behavior for a pipeline stage.
type StageOptions struct {
	Validate ValidateFunc
	Retry    int
	Timeout  time.Duration
	Rollback RollbackFunc
}

// PipelineError contains details about which stage failed and why.
type PipelineError struct {
	Stage string
	Input any
	Err   error
}

func (e *PipelineError) Error() string {
	return fmt.Sprintf("pipeline failed at stage %q: %v", e.Stage, e.Err)
}

func (e *PipelineError) Unwrap() error {
	return e.Err
}

type stage struct {
	name string
	fn   StageFunc
	opts StageOptions
}

type completedStage struct {
	stg   stage
	input any
}

// Pipeline is an immutable multi-stage processor.
type Pipeline struct {
	stages   []stage
	handlers map[string][]HandlerFunc
	mu       sync.RWMutex
}

// New creates an empty Pipeline.
func New() *Pipeline {
	return &Pipeline{
		handlers: make(map[string][]HandlerFunc),
	}
}

// AddStage returns a new Pipeline with the given stage appended.
// The original Pipeline is not modified (immutable builder pattern).
func (p *Pipeline) AddStage(name string, fn StageFunc, opts *StageOptions) *Pipeline {
	newStages := make([]stage, len(p.stages), len(p.stages)+1)
	copy(newStages, p.stages)

	s := stage{name: name, fn: fn}
	if opts != nil {
		s.opts = *opts
	}
	newStages = append(newStages, s)

	p.mu.RLock()
	newHandlers := make(map[string][]HandlerFunc, len(p.handlers))
	for k, v := range p.handlers {
		cp := make([]HandlerFunc, len(v))
		copy(cp, v)
		newHandlers[k] = cp
	}
	p.mu.RUnlock()

	return &Pipeline{
		stages:   newStages,
		handlers: newHandlers,
	}
}

// On registers an event handler and returns an unsubscribe function.
// Supported events: stage:start, stage:complete, stage:error, pipeline:complete, pipeline:error.
func (p *Pipeline) On(event string, fn HandlerFunc) func() {
	p.mu.Lock()
	p.handlers[event] = append(p.handlers[event], fn)
	id := len(p.handlers[event]) - 1
	p.mu.Unlock()

	var once sync.Once
	return func() {
		once.Do(func() {
			p.mu.Lock()
			defer p.mu.Unlock()
			hs := p.handlers[event]
			if id < len(hs) {
				p.handlers[event] = append(hs[:id], hs[id+1:]...)
			}
		})
	}
}

func (p *Pipeline) emit(event string, data any) {
	p.mu.RLock()
	hs := make([]HandlerFunc, len(p.handlers[event]))
	copy(hs, p.handlers[event])
	p.mu.RUnlock()

	for _, fn := range hs {
		func() {
			defer func() { recover() }()
			fn(data)
		}()
	}
}

// StageEvent carries data for stage-level events.
type StageEvent struct {
	Name   string
	Input  any
	Output any
	Err    error
}

// PipelineEvent carries data for pipeline-level events.
type PipelineEvent struct {
	Output any
	Err    error
}

// DryRun returns the stage names in order without executing anything.
func (p *Pipeline) DryRun() []string {
	names := make([]string, len(p.stages))
	for i, s := range p.stages {
		names[i] = s.name
	}
	return names
}

// Run executes all stages sequentially, passing each stage's output as the
// next stage's input. On failure it rolls back completed stages in reverse order.
func (p *Pipeline) Run(ctx context.Context, input any) (any, error) {
	var done []completedStage

	current := input
	for _, s := range p.stages {
		// Check context before each stage.
		if err := ctx.Err(); err != nil {
			pErr := &PipelineError{Stage: s.name, Input: current, Err: err}
			p.emit("stage:error", StageEvent{Name: s.name, Input: current, Err: err})
			p.emit("pipeline:error", PipelineEvent{Err: pErr})
			doRollback(done, pErr)
			return nil, pErr
		}

		p.emit("stage:start", StageEvent{Name: s.name, Input: current})

		// Validation.
		if s.opts.Validate != nil {
			if err := s.opts.Validate(current); err != nil {
				pErr := &PipelineError{Stage: s.name, Input: current, Err: fmt.Errorf("validation failed: %w", err)}
				p.emit("stage:error", StageEvent{Name: s.name, Input: current, Err: pErr.Err})
				p.emit("pipeline:error", PipelineEvent{Err: pErr})
				doRollback(done, pErr)
				return nil, pErr
			}
		}

		// Execute with retry and timeout.
		stageInput := current
		attempts := s.opts.Retry + 1 // at least 1 attempt
		var lastErr error
		var output any
		succeeded := false

		for attempt := 0; attempt < attempts; attempt++ {
			var runCtx context.Context
			var cancel context.CancelFunc
			if s.opts.Timeout > 0 {
				runCtx, cancel = context.WithTimeout(ctx, s.opts.Timeout)
			} else {
				runCtx, cancel = context.WithCancel(ctx)
			}

			out, err := s.fn(runCtx, stageInput)
			cancel()

			if err == nil {
				output = out
				succeeded = true
				break
			}
			lastErr = err
		}

		if !succeeded {
			pErr := &PipelineError{Stage: s.name, Input: stageInput, Err: lastErr}
			p.emit("stage:error", StageEvent{Name: s.name, Input: stageInput, Err: lastErr})
			p.emit("pipeline:error", PipelineEvent{Err: pErr})
			doRollback(done, pErr)
			return nil, pErr
		}

		p.emit("stage:complete", StageEvent{Name: s.name, Input: stageInput, Output: output})
		done = append(done, completedStage{stg: s, input: stageInput})
		current = output
	}

	p.emit("pipeline:complete", PipelineEvent{Output: current})
	return current, nil
}

// doRollback runs rollback functions for completed stages in reverse order.
func doRollback(done []completedStage, pErr *PipelineError) {
	for i := len(done) - 1; i >= 0; i-- {
		d := done[i]
		if d.stg.opts.Rollback != nil {
			func() {
				defer func() { recover() }()
				d.stg.opts.Rollback(d.input, pErr)
			}()
		}
	}
}
