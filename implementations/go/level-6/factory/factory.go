// Package factory provides the dark factory runtime — the self-building system
// that reads specs, generates implementations, evaluates them via council, and
// locks them. It composes L5 agent patterns (autonomous task execution with
// planning and tools) and L4 task-engine/event-bus patterns (DAG-based level
// progression, build events and notifications).
//
// This is Level 6: the ouroboros. The factory composes ALL lower levels to
// produce ALL lower levels.
package factory

import (
	"context"
	"fmt"
	"sort"
	"sync"
	"sync/atomic"
	"time"
)

// --- Build Target ---

// BuildTarget identifies a specific implementation to produce.
type BuildTarget struct {
	Lang      string // e.g. "go", "rust", "python"
	Level     int    // 0-6
	Primitive string // e.g. "value", "pipeline", "agent"
}

// String returns a human-readable target identifier.
func (t BuildTarget) String() string {
	return fmt.Sprintf("%s/level-%d/%s", t.Lang, t.Level, t.Primitive)
}

// --- Build Result ---

// BuildState represents the lifecycle of a single build.
type BuildState string

const (
	BuildPending BuildState = "pending"
	BuildRunning BuildState = "running"
	BuildPassed  BuildState = "passed"
	BuildFailed  BuildState = "failed"
	BuildLocked  BuildState = "locked"
)

// BuildResult captures the outcome of building a single target.
type BuildResult struct {
	Target   BuildTarget   `json:"target"`
	State    BuildState    `json:"state"`
	Output   string        `json:"output,omitempty"`
	Error    string        `json:"error,omitempty"`
	Score    float64       `json:"score"`
	Duration time.Duration `json:"duration"`
	Attempts int           `json:"attempts"`
}

// --- Event Bus ---

// Event represents a factory lifecycle event.
type Event struct {
	Type    string    `json:"type"`
	Target  string    `json:"target"`
	Message string    `json:"message"`
	Time    time.Time `json:"time"`
}

type eventBus struct {
	mu   sync.RWMutex
	subs []func(Event)
	// Each subscription has an id, and its unsubscribe function removes the one with that id.
	// Until 29 Nov 2026 it removed the one at the position it was added at: once an earlier one was
	// removed, that was another subscription, or none (BUGS row 415).
	ids  []int
	next int
}

func newEventBus() *eventBus {
	return &eventBus{}
}

func (b *eventBus) emit(e Event) {
	e.Time = time.Now()
	b.mu.RLock()
	fns := make([]func(Event), len(b.subs))
	copy(fns, b.subs)
	b.mu.RUnlock()
	for _, fn := range fns {
		func() {
			defer func() { recover() }()
			fn(e)
		}()
	}
}

func (b *eventBus) subscribe(fn func(Event)) func() {
	b.mu.Lock()
	id := b.next
	b.next++
	b.subs = append(b.subs, fn)
	b.ids = append(b.ids, id)
	b.mu.Unlock()
	return func() {
		b.mu.Lock()
		defer b.mu.Unlock()
		for i, x := range b.ids {
			if x == id {
				b.subs = append(b.subs[:i], b.subs[i+1:]...)
				b.ids = append(b.ids[:i], b.ids[i+1:]...)
				return
			}
		}
	}
}

// --- Builder Interface ---

// Builder generates code for a given target. This is the pluggable strategy
// that the factory delegates actual code generation to — mirroring the L5
// agent's Tool interface.
type Builder interface {
	Build(ctx context.Context, target BuildTarget) (code string, err error)
}

// BuilderFunc adapts a plain function to the Builder interface.
type BuilderFunc func(ctx context.Context, target BuildTarget) (string, error)

func (f BuilderFunc) Build(ctx context.Context, target BuildTarget) (string, error) {
	return f(ctx, target)
}

// --- Evaluator Interface ---

// Evaluator scores generated code. The factory runs the council as evaluator.
type Evaluator interface {
	Evaluate(ctx context.Context, target BuildTarget, code string) (score float64, feedback string, err error)
}

// EvaluatorFunc adapts a plain function to the Evaluator interface.
type EvaluatorFunc func(ctx context.Context, target BuildTarget, code string) (float64, string, error)

func (f EvaluatorFunc) Evaluate(ctx context.Context, target BuildTarget, code string) (float64, string, error) {
	return f(ctx, target, code)
}

// --- Factory Configuration ---

// Config configures the factory runtime.
type Config struct {
	Builder      Builder
	Evaluator    Evaluator
	PassScore    float64       // score that locks a target (default 0.8, the spec's lockThreshold; 0.7 until 29 Nov 2026)
	MaxRetries   int           // tries after the first: a build tries MaxRetries + 1 times (default 3; below 0: no retry)
	MaxParallel  int           // max concurrent builds (default 4)
	BuildTimeout time.Duration // per-build timeout (default 2m)
}

// --- Factory State ---

// FactoryState represents the overall factory lifecycle.
type FactoryState string

const (
	FactoryIdle    FactoryState = "idle"
	FactoryRunning FactoryState = "running"
	FactoryStopped FactoryState = "stopped"
)

// FactoryStatus reports the factory's current status.
type FactoryStatus struct {
	State       FactoryState `json:"state"`
	Pending     int          `json:"pending"`
	Running     int          `json:"running"`
	Passed      int          `json:"passed"`
	Failed      int          `json:"failed"`
	Locked      int          `json:"locked"`
	TotalBuilds int64        `json:"total_builds"`
}

// --- Factory ---

// Factory is the dark factory runtime. It orchestrates parallel builds,
// evaluates results via council, retries failures, and locks successes.
type Factory struct {
	mu     sync.RWMutex
	config Config
	state  FactoryState
	events *eventBus

	// Build tracking
	resultsMu sync.RWMutex
	results   map[string]*BuildResult // target string -> result

	// Stats
	totalBuilds int64

	// Lifecycle
	cancel context.CancelFunc
}

// New creates a Factory with the given configuration.
func New(cfg Config) *Factory {
	if cfg.PassScore == 0 {
		cfg.PassScore = 0.8
	}
	if cfg.MaxRetries == 0 {
		cfg.MaxRetries = 3
	} else if cfg.MaxRetries < 0 {
		cfg.MaxRetries = 0
	}
	if cfg.MaxParallel == 0 {
		cfg.MaxParallel = 4
	}
	if cfg.BuildTimeout == 0 {
		cfg.BuildTimeout = 2 * time.Minute
	}

	return &Factory{
		config:  cfg,
		state:   FactoryIdle,
		events:  newEventBus(),
		results: make(map[string]*BuildResult),
	}
}

// Build generates and evaluates a single target. This is the core loop:
// build -> evaluate -> retry or lock.
func (f *Factory) Build(ctx context.Context, lang string, level int, primitive string) (*BuildResult, error) {
	target := BuildTarget{Lang: lang, Level: level, Primitive: primitive}
	return f.buildTarget(ctx, target)
}

// buildTarget builds one target: the rules proved in Lean (Level6.lean, `factory_*`). A locked
// target is not built again; a build tries at most MaxRetries + 1 times and locks at the first try
// whose score reaches PassScore; it fails only when every try was used. Until 29 Nov 2026 a locked
// target was built again on every call and MaxRetries counted the tries.
func (f *Factory) buildTarget(ctx context.Context, target BuildTarget) (*BuildResult, error) {
	f.resultsMu.Lock()
	if prev, ok := f.results[target.String()]; ok && prev.State == BuildLocked {
		f.resultsMu.Unlock()
		return prev, nil
	}
	f.resultsMu.Unlock()
	tries := f.config.MaxRetries + 1
	result := &BuildResult{
		Target: target,
		State:  BuildPending,
	}

	f.resultsMu.Lock()
	f.results[target.String()] = result
	f.resultsMu.Unlock()

	f.events.emit(Event{Type: "build:start", Target: target.String(), Message: "build started"})

	start := time.Now()
	var lastErr error

	for attempt := 1; attempt <= tries; attempt++ {
		result.Attempts = attempt
		result.State = BuildRunning

		atomic.AddInt64(&f.totalBuilds, 1)

		// Apply per-build timeout.
		buildCtx, buildCancel := context.WithTimeout(ctx, f.config.BuildTimeout)

		// Build phase: invoke the builder (L5 agent pattern).
		f.events.emit(Event{
			Type:    "build:attempt",
			Target:  target.String(),
			Message: fmt.Sprintf("attempt %d/%d", attempt, tries),
		})

		code, err := f.config.Builder.Build(buildCtx, target)
		buildCancel()

		if err != nil {
			lastErr = err
			f.events.emit(Event{
				Type:    "build:error",
				Target:  target.String(),
				Message: fmt.Sprintf("build failed: %v", err),
			})
			continue
		}

		// Evaluate phase: invoke the evaluator (council pattern).
		score, feedback, evalErr := f.config.Evaluator.Evaluate(ctx, target, code)
		if evalErr != nil {
			lastErr = evalErr
			f.events.emit(Event{
				Type:    "eval:error",
				Target:  target.String(),
				Message: fmt.Sprintf("evaluation failed: %v", evalErr),
			})
			continue
		}

		result.Score = score
		result.Output = code

		if score >= f.config.PassScore {
			// Lock: evaluation passed.
			result.State = BuildLocked
			result.Duration = time.Since(start)
			f.events.emit(Event{
				Type:    "build:locked",
				Target:  target.String(),
				Message: fmt.Sprintf("locked with score %.2f", score),
			})
			return result, nil
		}

		// Below threshold — retry with feedback context.
		lastErr = fmt.Errorf("score %.2f below threshold %.2f: %s", score, f.config.PassScore, feedback)
		f.events.emit(Event{
			Type:    "eval:retry",
			Target:  target.String(),
			Message: fmt.Sprintf("score %.2f < %.2f, retrying: %s", score, f.config.PassScore, feedback),
		})
	}

	// Exhausted retries.
	result.State = BuildFailed
	result.Duration = time.Since(start)
	if lastErr != nil {
		result.Error = lastErr.Error()
	}

	f.events.emit(Event{
		Type:    "build:failed",
		Target:  target.String(),
		Message: fmt.Sprintf("failed after %d attempts", tries),
	})

	return result, lastErr
}

// BuildLevel builds all primitives for a given language and level in parallel.
// The primitives slice lists the primitive names for that level.
func (f *Factory) BuildLevel(ctx context.Context, lang string, level int, primitives []string) ([]*BuildResult, error) {
	f.mu.Lock()
	f.state = FactoryRunning
	ctx, cancel := context.WithCancel(ctx)
	f.cancel = cancel
	f.mu.Unlock()

	defer func() {
		f.mu.Lock()
		f.state = FactoryIdle
		f.cancel = nil
		f.mu.Unlock()
	}()

	f.events.emit(Event{
		Type:    "level:start",
		Target:  fmt.Sprintf("%s/level-%d", lang, level),
		Message: fmt.Sprintf("building %d primitives", len(primitives)),
	})

	// Parallel builds with semaphore for concurrency control.
	sem := make(chan struct{}, f.config.MaxParallel)
	var wg sync.WaitGroup

	resultsCh := make(chan *BuildResult, len(primitives))
	errsCh := make(chan error, len(primitives))

	for _, prim := range primitives {
		wg.Add(1)
		go func(primitive string) {
			defer wg.Done()
			sem <- struct{}{}        // acquire
			defer func() { <-sem }() // release

			target := BuildTarget{Lang: lang, Level: level, Primitive: primitive}
			result, err := f.buildTarget(ctx, target)
			if result != nil {
				resultsCh <- result
			}
			if err != nil {
				errsCh <- fmt.Errorf("%s: %w", target.String(), err)
			}
		}(prim)
	}

	wg.Wait()
	close(resultsCh)
	close(errsCh)

	// In the order of the primitives (until 29 Nov 2026, the order the builds ended in).
	byName := map[string]*BuildResult{}
	for r := range resultsCh {
		byName[r.Target.Primitive] = r
	}
	var results []*BuildResult
	for _, prim := range primitives {
		if r, ok := byName[prim]; ok {
			results = append(results, r)
		}
	}

	var errs []error
	for e := range errsCh {
		errs = append(errs, e)
	}

	f.events.emit(Event{
		Type:    "level:done",
		Target:  fmt.Sprintf("%s/level-%d", lang, level),
		Message: fmt.Sprintf("completed: %d results, %d errors", len(results), len(errs)),
	})

	if len(errs) > 0 {
		return results, fmt.Errorf("%d builds failed", len(errs))
	}
	return results, nil
}

// BuildAll builds all levels (0 through maxLevel) sequentially, each level's
// primitives in parallel. This is the DAG-based level progression from L4
// task-engine: levels are sequential nodes, primitives within each level are
// parallel.
func (f *Factory) BuildAll(ctx context.Context, lang string, levels map[int][]string) ([]*BuildResult, error) {
	f.events.emit(Event{
		Type:    "factory:start",
		Target:  lang,
		Message: fmt.Sprintf("building %d levels", len(levels)),
	})

	var allResults []*BuildResult

	// Process levels in order; a level that is not all locked stops the levels above it. Until 29
	// Nov 2026 only levels 0 to 6 were built, whatever was asked.
	order := make([]int, 0, len(levels))
	for level := range levels {
		order = append(order, level)
	}
	sort.Ints(order)
	for _, level := range order {
		primitives := levels[level]

		results, err := f.BuildLevel(ctx, lang, level, primitives)
		allResults = append(allResults, results...)
		if err != nil {
			f.events.emit(Event{
				Type:    "factory:error",
				Target:  fmt.Sprintf("%s/level-%d", lang, level),
				Message: fmt.Sprintf("level %d failed: %v", level, err),
			})
			return allResults, fmt.Errorf("level %d: %w", level, err)
		}
	}

	f.events.emit(Event{
		Type:    "factory:done",
		Target:  lang,
		Message: fmt.Sprintf("all levels complete: %d results", len(allResults)),
	})

	return allResults, nil
}

// Status returns the factory's current status.
func (f *Factory) Status() FactoryStatus {
	f.mu.RLock()
	state := f.state
	f.mu.RUnlock()

	f.resultsMu.RLock()
	var pending, running, passed, failed, locked int
	for _, r := range f.results {
		switch r.State {
		case BuildPending:
			pending++
		case BuildRunning:
			running++
		case BuildPassed:
			passed++
		case BuildFailed:
			failed++
		case BuildLocked:
			locked++
		}
	}
	f.resultsMu.RUnlock()

	return FactoryStatus{
		State:       state,
		Pending:     pending,
		Running:     running,
		Passed:      passed,
		Failed:      failed,
		Locked:      locked,
		TotalBuilds: atomic.LoadInt64(&f.totalBuilds),
	}
}

// On subscribes to factory events. Returns an unsubscribe function.
func (f *Factory) On(fn func(Event)) func() {
	return f.events.subscribe(fn)
}

// Stop cancels any running builds.
func (f *Factory) Stop() {
	f.mu.Lock()
	defer f.mu.Unlock()
	if f.cancel != nil {
		f.cancel()
	}
	f.state = FactoryStopped
}

// Result returns the build result for a target, if any.
func (f *Factory) Result(lang string, level int, primitive string) (*BuildResult, bool) {
	key := BuildTarget{Lang: lang, Level: level, Primitive: primitive}.String()
	f.resultsMu.RLock()
	defer f.resultsMu.RUnlock()
	r, ok := f.results[key]
	return r, ok
}
