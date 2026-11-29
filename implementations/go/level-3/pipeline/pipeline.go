// Package pipeline implements a multi-stage data processing pipeline with
// error handling, rollback, retry, timeout, validation, and event callbacks.
// The pipeline is immutable: AddStage returns a new Pipeline.
package pipeline

import (
	"context"
	"errors"
	"fmt"
	"sync"
	"time"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/retry"
)

// StageFunc is the function signature for a pipeline stage.
type StageFunc func(ctx context.Context, input any) (any, error)

// ValidateFunc validates the input before a stage runs.
type ValidateFunc func(input any) error

// RollbackFunc undoes the work of a completed stage on failure.
type RollbackFunc func(input any, err error)

// Callback signatures for pipeline events.
type (
	StageEventFunc       func(stageName string, input any)
	StageErrorFunc       func(stageName string, err error)
	PipelineCompleteFunc func(result any)
	PipelineErrorFunc    func(err error)
)

// StageOptions configures optional behaviour for a pipeline stage.
type StageOptions struct {
	Validate ValidateFunc
	Retry    int
	Timeout  time.Duration
	Rollback RollbackFunc
}

// PipelineError describes which stage failed and why. It wraps the underlying
// error via Unwrap for use with errors.Is/As.
type PipelineError struct {
	Stage string
	Input any
	Err   error
}

// ErrPanicked is the error of a stage whose function panicked.
var ErrPanicked = errors.New("pipeline: a stage panicked")

func (e *PipelineError) Error() string {
	return fmt.Sprintf("pipeline failed at stage %q: %v", e.Stage, e.Err)
}

func (e *PipelineError) Unwrap() error { return e.Err }

type stage struct {
	name string
	fn   StageFunc
	opts StageOptions
}

type completedStage struct {
	stg   stage
	input any
}

// handlers holds typed callback slices.
type handlers struct {
	stageStart       []StageEventFunc
	stageComplete    []StageEventFunc
	stageError       []StageErrorFunc
	pipelineComplete []PipelineCompleteFunc
	pipelineError    []PipelineErrorFunc
}

func (h *handlers) clone() handlers {
	return handlers{
		stageStart:       cloneSlice(h.stageStart),
		stageComplete:    cloneSlice(h.stageComplete),
		stageError:       cloneSlice(h.stageError),
		pipelineComplete: cloneSlice(h.pipelineComplete),
		pipelineError:    cloneSlice(h.pipelineError),
	}
}

func cloneSlice[T any](s []T) []T {
	if len(s) == 0 {
		return nil
	}
	c := make([]T, len(s))
	copy(c, s)
	return c
}

// Pipeline is an immutable multi-stage processor.
type Pipeline struct {
	stages []stage
	h      handlers
	mu     sync.RWMutex
}

// New creates an empty Pipeline.
func New() *Pipeline { return &Pipeline{} }

// AddStage returns a new Pipeline with the given stage appended.
func (p *Pipeline) AddStage(name string, fn StageFunc, opts *StageOptions) *Pipeline {
	ns := make([]stage, len(p.stages), len(p.stages)+1)
	copy(ns, p.stages)

	s := stage{name: name, fn: fn}
	if opts != nil {
		s.opts = *opts
	}
	ns = append(ns, s)

	p.mu.RLock()
	nh := p.h.clone()
	p.mu.RUnlock()

	return &Pipeline{stages: ns, h: nh}
}

// OnStageStart registers a callback for when a stage begins.
func (p *Pipeline) OnStageStart(fn StageEventFunc) func() {
	return p.addCB(&p.h.stageStart, fn)
}

// OnStageComplete registers a callback for when a stage completes successfully.
func (p *Pipeline) OnStageComplete(fn StageEventFunc) func() {
	return p.addCB(&p.h.stageComplete, fn)
}

// OnStageError registers a callback for when a stage fails.
func (p *Pipeline) OnStageError(fn StageErrorFunc) func() {
	return p.addCB(&p.h.stageError, fn)
}

// OnPipelineComplete registers a callback for successful pipeline completion.
func (p *Pipeline) OnPipelineComplete(fn PipelineCompleteFunc) func() {
	return p.addCB(&p.h.pipelineComplete, fn)
}

// OnPipelineError registers a callback for pipeline failure.
func (p *Pipeline) OnPipelineError(fn PipelineErrorFunc) func() {
	return p.addCB(&p.h.pipelineError, fn)
}

func (p *Pipeline) addCB(target any, fn any) func() {
	p.mu.Lock()
	var idx int
	switch t := target.(type) {
	case *[]StageEventFunc:
		*t = append(*t, fn.(StageEventFunc))
		idx = len(*t) - 1
	case *[]StageErrorFunc:
		*t = append(*t, fn.(StageErrorFunc))
		idx = len(*t) - 1
	case *[]PipelineCompleteFunc:
		*t = append(*t, fn.(PipelineCompleteFunc))
		idx = len(*t) - 1
	case *[]PipelineErrorFunc:
		*t = append(*t, fn.(PipelineErrorFunc))
		idx = len(*t) - 1
	}
	p.mu.Unlock()

	var once sync.Once
	return func() {
		once.Do(func() {
			p.mu.Lock()
			defer p.mu.Unlock()
			switch t := target.(type) {
			case *[]StageEventFunc:
				removeAt(t, idx)
			case *[]StageErrorFunc:
				removeAt(t, idx)
			case *[]PipelineCompleteFunc:
				removeAt(t, idx)
			case *[]PipelineErrorFunc:
				removeAt(t, idx)
			}
		})
	}
}

func removeAt[T any](s *[]T, idx int) {
	if idx < len(*s) {
		*s = append((*s)[:idx], (*s)[idx+1:]...)
	}
}

func (p *Pipeline) emitStageStart(name string, input any) {
	p.mu.RLock()
	hs := cloneSlice(p.h.stageStart)
	p.mu.RUnlock()
	for _, fn := range hs {
		safeCall(func() { fn(name, input) })
	}
}

func (p *Pipeline) emitStageComplete(name string, input any) {
	p.mu.RLock()
	hs := cloneSlice(p.h.stageComplete)
	p.mu.RUnlock()
	for _, fn := range hs {
		safeCall(func() { fn(name, input) })
	}
}

func (p *Pipeline) emitStageError(name string, err error) {
	p.mu.RLock()
	hs := cloneSlice(p.h.stageError)
	p.mu.RUnlock()
	for _, fn := range hs {
		safeCall(func() { fn(name, err) })
	}
}

func (p *Pipeline) emitPipelineComplete(result any) {
	p.mu.RLock()
	hs := cloneSlice(p.h.pipelineComplete)
	p.mu.RUnlock()
	for _, fn := range hs {
		safeCall(func() { fn(result) })
	}
}

func (p *Pipeline) emitPipelineError(err error) {
	p.mu.RLock()
	hs := cloneSlice(p.h.pipelineError)
	p.mu.RUnlock()
	for _, fn := range hs {
		safeCall(func() { fn(err) })
	}
}

func safeCall(fn func()) {
	defer func() { recover() }()
	fn()
}

// DryRun returns the stage names in order without executing anything.
func (p *Pipeline) DryRun() []string {
	names := make([]string, len(p.stages))
	for i, s := range p.stages {
		names[i] = s.name
	}
	return names
}

// Run executes all stages sequentially. On failure it rolls back completed
// stages in reverse order.
func (p *Pipeline) Run(ctx context.Context, input any) (any, error) {
	var done []completedStage

	cur := input
	for _, s := range p.stages {
		if err := ctx.Err(); err != nil {
			pErr := &PipelineError{Stage: s.name, Input: cur, Err: err}
			p.emitStageError(s.name, err)
			p.emitPipelineError(pErr)
			rollback(done, pErr)
			return nil, pErr
		}

		p.emitStageStart(s.name, cur)

		if s.opts.Validate != nil {
			if err := s.opts.Validate(cur); err != nil {
				valErr := fmt.Errorf("validation failed: %w", err)
				pErr := &PipelineError{Stage: s.name, Input: cur, Err: valErr}
				p.emitStageError(s.name, valErr)
				p.emitPipelineError(pErr)
				rollback(done, pErr)
				return nil, pErr
			}
		}

		stageInput := cur
		// Below zero counts as no retry (until 29 Nov 2026 retry's own default of 3 attempts applied).
		retries := s.opts.Retry
		if retries < 0 {
			retries = 0
		}
		out, err := retry.Retry(func() (out any, err error) {
			// A stage that panics fails like one that returns an error (until 29 Nov 2026 the
			// panic went up to the caller of Run and nothing was rolled back).
			defer func() {
				if p := recover(); p != nil {
					out, err = nil, fmt.Errorf("%w: %v", ErrPanicked, p)
				}
			}()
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
			MaxAttempts: retries + 1,
			DelayMs:     0,
			Backoff:     "fixed",
		})

		if err != nil {
			pErr := &PipelineError{Stage: s.name, Input: stageInput, Err: err}
			p.emitStageError(s.name, err)
			p.emitPipelineError(pErr)
			rollback(done, pErr)
			return nil, pErr
		}

		p.emitStageComplete(s.name, stageInput)
		done = append(done, completedStage{stg: s, input: stageInput})
		cur = out
	}

	p.emitPipelineComplete(cur)
	return cur, nil
}

func rollback(done []completedStage, pErr *PipelineError) {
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
