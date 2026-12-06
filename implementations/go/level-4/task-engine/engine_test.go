package taskengine

import (
	"context"
	"fmt"
	"sync/atomic"
	"testing"
	"time"
)

func TestTaskEngineSimpleWorkflow(t *testing.T) {
	engine := New()

	engine.Define("greet", []Step{
		{
			Name: "build-greeting",
			Fn: func(ctx context.Context, input map[string]any) (any, error) {
				name := input["name"].(string)
				return fmt.Sprintf("Hello, %s!", name), nil
			},
		},
	})

	results, err := engine.Run(context.Background(), "greet", map[string]any{"name": "Alice"})
	if err != nil {
		t.Fatalf("Run: %v", err)
	}

	r := results["build-greeting"]
	if r == nil {
		t.Fatal("expected result for build-greeting")
	}
	if r.Output != "Hello, Alice!" {
		t.Errorf("expected 'Hello, Alice!', got %v", r.Output)
	}
	if r.Status != StatusCompleted {
		t.Errorf("expected completed, got %s", r.Status)
	}
}

func TestTaskEngineDAGDependencies(t *testing.T) {
	engine := New()

	engine.Define("pipeline", []Step{
		{
			Name: "fetch",
			Fn: func(ctx context.Context, input map[string]any) (any, error) {
				return "raw-data", nil
			},
		},
		{
			Name:      "transform",
			DependsOn: []string{"fetch"},
			Fn: func(ctx context.Context, input map[string]any) (any, error) {
				data := input["fetch"].(string)
				return data + "-transformed", nil
			},
		},
		{
			Name:      "load",
			DependsOn: []string{"transform"},
			Fn: func(ctx context.Context, input map[string]any) (any, error) {
				data := input["transform"].(string)
				return data + "-loaded", nil
			},
		},
	})

	results, err := engine.Run(context.Background(), "pipeline", nil)
	if err != nil {
		t.Fatalf("Run: %v", err)
	}

	r := results["load"]
	if r == nil || r.Output != "raw-data-transformed-loaded" {
		t.Errorf("expected 'raw-data-transformed-loaded', got %v", r)
	}
}

func TestTaskEngineParallelSteps(t *testing.T) {
	// Changed 29 Nov 2026: this allowed 150 ms for two 50 ms steps, which one after the other also
	// meet (100 ms), so it could not fail. Now each step waits for the other to be running: one
	// after the other, the first gives up after 5 s and the run fails.
	engine := New(WithConcurrency(4))

	arrived := make(chan struct{}, 2)
	meet := func(name string) func(ctx context.Context, input map[string]any) (any, error) {
		return func(ctx context.Context, input map[string]any) (any, error) {
			arrived <- struct{}{}
			deadline := time.After(5 * time.Second)
			for len(arrived) < 2 {
				select {
				case <-deadline:
					return nil, fmt.Errorf("%s ran alone", name)
				case <-time.After(time.Millisecond):
				}
			}
			return name + "-done", nil
		}
	}
	engine.Define("parallel", []Step{
		{Name: "step-a", Parallel: true, Fn: meet("a")},
		{Name: "step-b", Parallel: true, Fn: meet("b")},
	})

	results, err := engine.Run(context.Background(), "parallel", nil)
	if err != nil {
		t.Fatalf("Run: %v", err)
	}
	if results["step-a"].Output != "a-done" || results["step-b"].Output != "b-done" {
		t.Errorf("expected both steps completed together, got %v %v", results["step-a"], results["step-b"])
	}
}

func TestTaskEngineRetries(t *testing.T) {
	engine := New(WithRetries(2))

	var attempts int64
	engine.Define("retry-test", []Step{
		{
			Name: "flaky",
			Fn: func(ctx context.Context, input map[string]any) (any, error) {
				n := atomic.AddInt64(&attempts, 1)
				if n < 3 {
					return nil, fmt.Errorf("attempt %d failed", n)
				}
				return "success", nil
			},
		},
	})

	results, err := engine.Run(context.Background(), "retry-test", nil)
	if err != nil {
		t.Fatalf("Run: %v", err)
	}

	if results["flaky"].Output != "success" {
		t.Errorf("expected success after retries, got %v", results["flaky"].Output)
	}
	if atomic.LoadInt64(&attempts) != 3 {
		t.Errorf("expected 3 attempts, got %d", attempts)
	}
}

func TestTaskEngineStepFailure(t *testing.T) {
	engine := New()

	engine.Define("fail-test", []Step{
		{
			Name: "failing-step",
			Fn: func(ctx context.Context, input map[string]any) (any, error) {
				return nil, fmt.Errorf("something went wrong")
			},
		},
	})

	_, err := engine.Run(context.Background(), "fail-test", nil)
	if err == nil {
		t.Fatal("expected error")
	}
}

func TestTaskEngineHumanStep(t *testing.T) {
	engine := New()

	engine.Define("approval", []Step{
		{
			Name: "prepare",
			Fn: func(ctx context.Context, input map[string]any) (any, error) {
				return "prepared", nil
			},
		},
		{
			Name:      "approve",
			Type:      StepHuman,
			DependsOn: []string{"prepare"},
		},
		{
			Name:      "execute",
			DependsOn: []string{"approve"},
			Fn: func(ctx context.Context, input map[string]any) (any, error) {
				approval := input["approve"].(map[string]any)
				return fmt.Sprintf("approved by %s", approval["approver"]), nil
			},
		},
	})

	// Run in background since it blocks on human step.
	type runResult struct {
		results map[string]*StepResult
		err     error
	}
	resultCh := make(chan runResult, 1)

	// We need to get the run ID to inject. Start Run in a goroutine.
	go func() {
		results, err := engine.Run(context.Background(), "approval", nil)
		resultCh <- runResult{results, err}
	}()

	// Wait for the workflow to reach the human step.
	time.Sleep(100 * time.Millisecond)

	// Find the run.
	runs := engine.List("")
	if len(runs) == 0 {
		t.Fatal("expected at least one run")
	}

	runID := runs[0].ID

	// Inject human input.
	err := engine.Inject(runID, "approve", map[string]any{"approver": "manager"})
	if err != nil {
		t.Fatalf("Inject: %v", err)
	}

	// Wait for completion.
	select {
	case result := <-resultCh:
		if result.err != nil {
			t.Fatalf("Run: %v", result.err)
		}
		r := result.results["execute"]
		if r == nil {
			t.Fatal("expected execute result")
		}
		if r.Output != "approved by manager" {
			t.Errorf("expected 'approved by manager', got %v", r.Output)
		}
	case <-time.After(5 * time.Second):
		t.Fatal("timeout waiting for workflow completion")
	}
}

func TestTaskEngineCancel(t *testing.T) {
	engine := New()

	engine.Define("long-running", []Step{
		{
			Name: "slow",
			Fn: func(ctx context.Context, input map[string]any) (any, error) {
				select {
				case <-time.After(10 * time.Second):
					return "done", nil
				case <-ctx.Done():
					return nil, ctx.Err()
				}
			},
		},
	})

	resultCh := make(chan error, 1)
	go func() {
		_, err := engine.Run(context.Background(), "long-running", nil)
		resultCh <- err
	}()

	time.Sleep(50 * time.Millisecond)

	runs := engine.List("")
	if len(runs) == 0 {
		t.Fatal("expected at least one run")
	}

	engine.Cancel(runs[0].ID)

	select {
	case err := <-resultCh:
		if err == nil {
			t.Error("expected error after cancel")
		}
	case <-time.After(5 * time.Second):
		t.Fatal("timeout waiting for cancel")
	}
}

func TestTaskEngineEvents(t *testing.T) {
	engine := New()

	engine.Define("events-test", []Step{
		{
			Name: "step1",
			Fn: func(ctx context.Context, input map[string]any) (any, error) {
				return "done", nil
			},
		},
	})

	var stepStarts, stepCompletes, workflowCompletes int64
	engine.On("step:start", func(_ any) { atomic.AddInt64(&stepStarts, 1) })
	engine.On("step:complete", func(_ any) { atomic.AddInt64(&stepCompletes, 1) })
	engine.On("workflow:complete", func(_ any) { atomic.AddInt64(&workflowCompletes, 1) })

	engine.Run(context.Background(), "events-test", nil)

	if atomic.LoadInt64(&stepStarts) != 1 {
		t.Errorf("expected 1 step:start event, got %d", stepStarts)
	}
	if atomic.LoadInt64(&stepCompletes) != 1 {
		t.Errorf("expected 1 step:complete event, got %d", stepCompletes)
	}
	if atomic.LoadInt64(&workflowCompletes) != 1 {
		t.Errorf("expected 1 workflow:complete event, got %d", workflowCompletes)
	}
}

func TestTaskEngineUndefinedWorkflow(t *testing.T) {
	engine := New()
	_, err := engine.Run(context.Background(), "nonexistent", nil)
	if err == nil {
		t.Error("expected error for undefined workflow")
	}
}

func TestTaskEngineDiamondDAG(t *testing.T) {
	engine := New(WithConcurrency(4))

	// Diamond: A -> B, C -> D
	engine.Define("diamond", []Step{
		{
			Name: "A",
			Fn: func(ctx context.Context, input map[string]any) (any, error) {
				return 1, nil
			},
		},
		{
			Name:      "B",
			DependsOn: []string{"A"},
			Fn: func(ctx context.Context, input map[string]any) (any, error) {
				return input["A"].(int) + 10, nil
			},
		},
		{
			Name:      "C",
			DependsOn: []string{"A"},
			Fn: func(ctx context.Context, input map[string]any) (any, error) {
				return input["A"].(int) + 100, nil
			},
		},
		{
			Name:      "D",
			DependsOn: []string{"B", "C"},
			Fn: func(ctx context.Context, input map[string]any) (any, error) {
				b := input["B"].(int)
				c := input["C"].(int)
				return b + c, nil
			},
		},
	})

	results, err := engine.Run(context.Background(), "diamond", nil)
	if err != nil {
		t.Fatalf("Run: %v", err)
	}

	// A=1, B=11, C=101, D=112
	if results["D"].Output != 112 {
		t.Errorf("expected D=112, got %v", results["D"].Output)
	}
}

func TestTaskEnginePauseResume(t *testing.T) {
	engine := New()

	started := make(chan struct{})
	engine.Define("pausable", []Step{
		{
			Name: "step1",
			Fn: func(ctx context.Context, input map[string]any) (any, error) {
				close(started)
				time.Sleep(100 * time.Millisecond)
				return "done", nil
			},
		},
		{
			Name:      "step2",
			DependsOn: []string{"step1"},
			Fn: func(ctx context.Context, input map[string]any) (any, error) {
				return "step2-done", nil
			},
		},
	})

	resultCh := make(chan error, 1)
	go func() {
		_, err := engine.Run(context.Background(), "pausable", nil)
		resultCh <- err
	}()

	// Wait for step1 to start, then pause.
	<-started
	runs := engine.List("")
	if len(runs) > 0 {
		engine.Pause(runs[0].ID)
		time.Sleep(50 * time.Millisecond)

		run, _ := engine.RunID(runs[0].ID)
		if run != nil && run.Status == StatusPaused {
			// Resume.
			engine.Resume(runs[0].ID)
		}
	}

	select {
	case err := <-resultCh:
		if err != nil {
			t.Fatalf("Run: %v", err)
		}
	case <-time.After(5 * time.Second):
		t.Fatal("timeout")
	}
}

func TestTaskEngineList(t *testing.T) {
	engine := New()

	engine.Define("test", []Step{
		{Name: "s1", Fn: func(ctx context.Context, input map[string]any) (any, error) { return nil, nil }},
	})

	engine.Run(context.Background(), "test", nil)
	engine.Run(context.Background(), "test", nil)

	runs := engine.List("")
	if len(runs) != 2 {
		t.Errorf("expected 2 runs, got %d", len(runs))
	}
}

// Found while writing the task engine's rules (29 Nov 2026, BUGS rows 246-253).
func TestFixed29Nov2026(t *testing.T) {
	ok := func(v any) func(context.Context, map[string]any) (any, error) {
		return func(context.Context, map[string]any) (any, error) { return v, nil }
	}
	t.Run("two steps with one name are refused", func(t *testing.T) {
		if err := New().Define("w", []Step{{Name: "a", Fn: ok(1)}, {Name: "a", Fn: ok(2)}}); err == nil {
			t.Error("expected an error")
		}
	})
	t.Run("concurrency 0 does not hang", func(t *testing.T) {
		e := New(WithConcurrency(0))
		e.Define("w", []Step{{Name: "a", Fn: ok(1)}})
		done := make(chan error, 1)
		go func() { _, err := e.Run(context.Background(), "w", nil); done <- err }()
		select {
		case err := <-done:
			if err != nil {
				t.Fatal(err)
			}
		case <-time.After(2 * time.Second):
			t.Fatal("the run hung")
		}
	})
	t.Run("steps run in waves, in the order listed", func(t *testing.T) {
		var order []string
		rec := func(n string) func(context.Context, map[string]any) (any, error) {
			return func(context.Context, map[string]any) (any, error) { order = append(order, n); return n, nil }
		}
		e := New(WithConcurrency(1))
		e.Define("w", []Step{{Name: "a", Fn: rec("a")}, {Name: "b", Fn: rec("b")},
			{Name: "c", Fn: rec("c"), DependsOn: []string{"b"}}, {Name: "d", Fn: rec("d"), DependsOn: []string{"a"}}})
		e.Run(context.Background(), "w", nil)
		if fmt.Sprint(order) != "[a b c d]" {
			t.Errorf("got %v", order)
		}
	})
	t.Run("once a step has failed no other starts", func(t *testing.T) {
		var ran atomic.Int32
		e := New(WithConcurrency(1))
		e.Define("w", []Step{
			{Name: "a", Fn: func(context.Context, map[string]any) (any, error) { return nil, fmt.Errorf("first") }},
			{Name: "b", Fn: func(context.Context, map[string]any) (any, error) { ran.Add(1); return 1, nil }},
		})
		if _, err := e.Run(context.Background(), "w", nil); err == nil || ran.Load() != 0 {
			t.Errorf("got err %v and %d runs of b", err, ran.Load())
		}
	})
}

// 6 Dec 2026: WithRetries(-1) made no try at all, so the step never ran and Run reported no error.
func TestRetriesBelowZeroCountAsNone(t *testing.T) {
	for _, n := range []int{-1, -7} {
		var good, bad atomic.Int32
		e := New(WithRetries(n))
		e.Define("w", []Step{{Name: "a", Fn: func(context.Context, map[string]any) (any, error) { good.Add(1); return "done", nil }}})
		res, err := e.Run(context.Background(), "w", nil)
		if err != nil || good.Load() != 1 || res["a"] == nil || res["a"].Output != "done" {
			t.Errorf("WithRetries(%d): err %v, %d runs, result %+v", n, err, good.Load(), res["a"])
		}
		e.Define("f", []Step{{Name: "a", Fn: func(context.Context, map[string]any) (any, error) { bad.Add(1); return nil, fmt.Errorf("no") }}})
		if _, err := e.Run(context.Background(), "f", nil); err == nil || bad.Load() != 1 {
			t.Errorf("WithRetries(%d): a failing step gave err %v after %d tries", n, err, bad.Load())
		}
	}
}
