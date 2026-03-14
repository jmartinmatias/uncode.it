// Package pipeline implements a multi-stage data processing pipeline with
// error handling, rollback, retry, timeout, validation, and event callbacks.
// The pipeline is immutable: AddStage returns a new Pipeline.
package pipeline

import (
	"context"
	"fmt"
	"sync"
	"time"

	"github.com/jmartinmatias/uncode.it/go/level-1/retry"
)

// StageFunc is the function signature for a pipeline stage.
type StageFunc func(ctx context.Context, input any) (any, error)

// ValidateFunc validates the input before a stage runs.
type ValidateFunc func(input any) error

// RollbackFunc undoes the work of a completed stage on failure.
type RollbackFunc func(input any, err error)

// StageEventFunc is called for stage-level events (start, complete).
type StageEventFunc func(stageName string, input any)

// StageErrorFunc is called when a stage encounters an error.
type StageErrorFunc func(stageName string, err error)

// PipelineCompleteFunc is called when the pipeline completes successfully.
type PipelineCompleteFunc func(result any)

// PipelineErrorFunc is called when the pipeline fails.
type PipelineErrorFunc func(err error)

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

// handlers holds typed callback slices for the pipeline.
type handlers struct {
	stageStart       []StageEventFunc
	stageComplete    []StageEventFunc
	stageError       []StageErrorFunc
	pipelineComplete []PipelineCompleteFunc
	pipelineError    []PipelineErrorFunc
}

func (h *handlers) clone() handlers {
	out := handlers{
		stageStart:       make([]StageEventFunc, len(h.stageStart)),
		stageComplete:    make([]StageEventFunc, len(h.stageComplete)),
		stageError:       make([]StageErrorFunc, len(h.stageError)),
		pipelineComplete: make([]PipelineCompleteFunc, len(h.pipelineComplete)),
		pipelineError:    make([]PipelineErrorFunc, len(h.pipelineError)),
	}
	copy(out.stageStart, h.stageStart)
	copy(out.stageComplete, h.stageComplete)
	copy(out.stageError, h.stageError)
	copy(out.pipelineComplete, h.pipelineComplete)
	copy(out.pipelineError, h.pipelineError)
	return out
}

// Pipeline is an immutable multi-stage processor.
type Pipeline struct {
	stages stages
	h      handlers
	mu     sync.RWMutex
}

type stages = []stage

// New creates an empty Pipeline.
func New() *Pipeline {
	return &Pipeline{}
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
	newH := p.h.clone()
	p.mu.RUnlock()

	return &Pipeline{
		stages: newStages,
		h:      newH,
	}
}

// OnStageStart registers a callback for when a stage begins and returns an unsubscribe function.
func (p *Pipeline) OnStageStart(fn StageEventFunc) func() {
	p.mu.Lock()
	p.h.stageStart = append(p.h.stageStart, fn)
	idx := len(p.h.stageStart) - 1
	p.mu.Unlock()

	var once sync.Once
	return func() {
		once.Do(func() {
			p.mu.Lock()
			defer p.mu.Unlock()
			if idx < len(p.h.stageStart) {
				p.h.stageStart = append(p.h.stageStart[:idx], p.h.stageStart[idx+1:]...)
			}
		})
	}
}

// OnStageComplete registers a callback for when a stage completes successfully and returns an unsubscribe function.
func (p *Pipeline) OnStageComplete(fn StageEventFunc) func() {
	p.mu.Lock()
	p.h.stageComplete = append(p.h.stageComplete, fn)
	idx := len(p.h.stageComplete) - 1
	p.mu.Unlock()

	var once sync.Once
	return func() {
		once.Do(func() {
			p.mu.Lock()
			defer p.mu.Unlock()
			if idx < len(p.h.stageComplete) {
				p.h.stageComplete = append(p.h.stageComplete[:idx], p.h.stageComplete[idx+1:]...)
			}
		})
	}
}

// OnStageError registers a callback for when a stage fails and returns an unsubscribe function.
func (p *Pipeline) OnStageError(fn StageErrorFunc) func() {
	p.mu.Lock()
	p.h.stageError = append(p.h.stageError, fn)
	idx := len(p.h.stageError) - 1
	p.mu.Unlock()

	var once sync.Once
	return func() {
		once.Do(func() {
			p.mu.Lock()
			defer p.mu.Unlock()
			if idx < len(p.h.stageError) {
				p.h.stageError = append(p.h.stageError[:idx], p.h.stageError[idx+1:]...)
			}
		})
	}
}

// OnPipelineComplete registers a callback for when the pipeline completes successfully and returns an unsubscribe function.
func (p *Pipeline) OnPipelineComplete(fn PipelineCompleteFunc) func() {
	p.mu.Lock()
	p.h.pipelineComplete = append(p.h.pipelineComplete, fn)
	idx := len(p.h.pipelineComplete) - 1
	p.mu.Unlock()

	var once sync.Once
	return func() {
		once.Do(func() {
			p.mu.Lock()
			defer p.mu.Unlock()
			if idx < len(p.h.pipelineComplete) {
				p.h.pipelineComplete = append(p.h.pipelineComplete[:idx], p.h.pipelineComplete[idx+1:]...)
			}
		})
	}
}

// OnPipelineError registers a callback for when the pipeline fails and returns an unsubscribe function.
func (p *Pipeline) OnPipelineError(fn PipelineErrorFunc) func() {
	p.mu.Lock()
	p.h.pipelineError = append(p.h.pipelineError, fn)
	idx := len(p.h.pipelineError) - 1
	p.mu.Unlock()

	var once sync.Once
	return func() {
		once.Do(func() {
			p.mu.Lock()
			defer p.mu.Unlock()
			if idx < len(p.h.pipelineError) {
				p.h.pipelineError = append(p.h.pipelineError[:idx], p.h.pipelineError[idx+1:]...)
			}
		})
	}
}

func (p *Pipeline) emitStageStart(name string, input any) {
	p.mu.RLock()
	hs := make([]StageEventFunc, len(p.h.stageStart))
	copy(hs, p.h.stageStart)
	p.mu.RUnlock()

	for _, fn := range hs {
		func() {
			defer func() { recover() }()
			fn(name, input)
		}()
	}
}

func (p *Pipeline) emitStageComplete(name string, input any) {
	p.mu.RLock()
	hs := make([]StageEventFunc, len(p.h.stageComplete))
	copy(hs, p.h.stageComplete)
	p.mu.RUnlock()

	for _, fn := range hs {
		func() {
			defer func() { recover() }()
			fn(name, input)
		}()
	}
}

func (p *Pipeline) emitStageError(name string, err error) {
	p.mu.RLock()
	hs := make([]StageErrorFunc, len(p.h.stageError))
	copy(hs, p.h.stageError)
	p.mu.RUnlock()

	for _, fn := range hs {
		func() {
			defer func() { recover() }()
			fn(name, err)
		}()
	}
}

func (p *Pipeline) emitPipelineComplete(result any) {
	p.mu.RLock()
	hs := make([]PipelineCompleteFunc, len(p.h.pipelineComplete))
	copy(hs, p.h.pipelineComplete)
	p.mu.RUnlock()

	for _, fn := range hs {
		func() {
			defer func() { recover() }()
			fn(result)
		}()
	}
}

func (p *Pipeline) emitPipelineError(err error) {
	p.mu.RLock()
	hs := make([]PipelineErrorFunc, len(p.h.pipelineError))
	copy(hs, p.h.pipelineError)
	p.mu.RUnlock()

	for _, fn := range hs {
		func() {
			defer func() { recover() }()
			fn(err)
		}()
	}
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
			p.emitStageError(s.name, err)
			p.emitPipelineError(pErr)
			doRollback(done, pErr)
			return nil, pErr
		}

		p.emitStageStart(s.name, current)

		// Validation.
		if s.opts.Validate != nil {
			if err := s.opts.Validate(current); err != nil {
				valErr := fmt.Errorf("validation failed: %w", err)
				pErr := &PipelineError{Stage: s.name, Input: current, Err: valErr}
				p.emitStageError(s.name, valErr)
				p.emitPipelineError(pErr)
				doRollback(done, pErr)
				return nil, pErr
			}
		}

		// Execute with retry (via L1 retry) and timeout.
		//
		// NOTE: L2/validator is not imported for stage validation. The pipeline
		// uses a simple func(input any) error signature for validation, which is
		// Go-idiomatic. The L2 validator uses generic Rule[T]/Validator[T] types
		// that would require the pipeline to be generic over stage input types,
		// which conflicts with the pipeline's any-typed stage chaining design.
		// This is an intentional language-specific deviation, not a violation.
		stageInput := current
		stageOutput, stageErr := retry.Retry(func() (any, error) {
			var runCtx context.Context
			var cancel context.CancelFunc
			if s.opts.Timeout > 0 {
				runCtx, cancel = context.WithTimeout(ctx, s.opts.Timeout)
			} else {
				runCtx, cancel = context.WithCancel(ctx)
			}
			defer cancel()
			return s.fn(runCtx, stageInput)
		}, retry.Options{
			MaxAttempts: s.opts.Retry + 1, // Retry field = additional retries; +1 for the initial attempt
			DelayMs:     0,                // No delay between retries (matches original behavior)
			Backoff:     "fixed",          // No backoff needed with 0 delay
		})

		if stageErr != nil {
			pErr := &PipelineError{Stage: s.name, Input: stageInput, Err: stageErr}
			p.emitStageError(s.name, stageErr)
			p.emitPipelineError(pErr)
			doRollback(done, pErr)
			return nil, pErr
		}

		p.emitStageComplete(s.name, stageInput)
		done = append(done, completedStage{stg: s, input: stageInput})
		current = stageOutput
	}

	p.emitPipelineComplete(current)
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
