package agent

import (
	"context"
	"fmt"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

// --- Test Tools ---

type echoTool struct{}

func (t *echoTool) Name() string        { return "echo" }
func (t *echoTool) Description() string { return "Echoes input back" }
func (t *echoTool) Execute(ctx context.Context, input map[string]any) (any, error) {
	if v, ok := input["input"]; ok {
		return v, nil
	}
	if v, ok := input["task"]; ok {
		return v, nil
	}
	return "echo", nil
}

type addTool struct{}

func (t *addTool) Name() string        { return "add" }
func (t *addTool) Description() string { return "Adds two numbers" }
func (t *addTool) Execute(ctx context.Context, input map[string]any) (any, error) {
	a, _ := toFloat(input["a"])
	b, _ := toFloat(input["b"])
	return a + b, nil
}

type failTool struct{}

func (t *failTool) Name() string        { return "fail" }
func (t *failTool) Description() string { return "Always fails" }
func (t *failTool) Execute(ctx context.Context, input map[string]any) (any, error) {
	return nil, fmt.Errorf("intentional failure")
}

type slowTool struct {
	delay time.Duration
}

func (t *slowTool) Name() string        { return "slow" }
func (t *slowTool) Description() string { return "Takes time" }
func (t *slowTool) Execute(ctx context.Context, input map[string]any) (any, error) {
	select {
	case <-time.After(t.delay):
		return "done", nil
	case <-ctx.Done():
		return nil, ctx.Err()
	}
}

type panicTool struct{}

func (t *panicTool) Name() string        { return "panic" }
func (t *panicTool) Description() string { return "Panics" }
func (t *panicTool) Execute(ctx context.Context, input map[string]any) (any, error) {
	panic("tool panic!")
}

func toFloat(v any) (float64, bool) {
	switch n := v.(type) {
	case float64:
		return n, true
	case int:
		return float64(n), true
	case int64:
		return float64(n), true
	default:
		return 0, false
	}
}

// --- Test Planner ---

type testPlanner struct {
	steps       []Step
	replanSteps []Step
}

func (p *testPlanner) Plan(ctx context.Context, task string, memory *MemorySnapshot) (*Plan, error) {
	if len(p.steps) > 0 {
		return &Plan{Steps: p.steps}, nil
	}
	return nil, fmt.Errorf("no plan")
}

func (p *testPlanner) Replan(ctx context.Context, task string, failedStep string, err error, memory *MemorySnapshot) (*Plan, error) {
	if len(p.replanSteps) > 0 {
		return &Plan{Steps: p.replanSteps}, nil
	}
	return nil, fmt.Errorf("replan not supported")
}

// --- Tests ---

func TestNewAgent(t *testing.T) {
	a := New(Config{
		Name:    "test-agent",
		Tools:   []Tool{&echoTool{}},
		Planner: &SingleStepPlanner{DefaultTool: "echo"},
	})

	if a == nil {
		t.Fatal("expected non-nil agent")
	}

	status := a.Status()
	if status.State != StateIdle {
		t.Errorf("expected idle, got %s", status.State)
	}
}

func TestRunSimpleTask(t *testing.T) {
	a := New(Config{
		Name:    "test-agent",
		Tools:   []Tool{&echoTool{}},
		Planner: &SingleStepPlanner{DefaultTool: "echo"},
	})

	result, err := a.Run(context.Background(), "hello world")
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if result.Error != nil {
		t.Fatalf("result error: %v", result.Error)
	}
	if result.Output != "hello world" {
		t.Errorf("expected 'hello world', got %v", result.Output)
	}
	if len(result.Steps) != 1 {
		t.Errorf("expected 1 step, got %d", len(result.Steps))
	}
	if result.Cost <= 0 {
		t.Error("expected positive cost")
	}
}

func TestRunMultiStepTask(t *testing.T) {
	a := New(Config{
		Name:  "test-agent",
		Tools: []Tool{&echoTool{}},
		Planner: &testPlanner{
			steps: []Step{
				{ID: "s1", ToolName: "echo", Input: map[string]any{"input": "step1"}},
				{ID: "s2", ToolName: "echo", Input: map[string]any{"input": "step2"}, DependsOn: []string{"s1"}},
				{ID: "s3", ToolName: "echo", Input: map[string]any{"input": "step3"}, DependsOn: []string{"s2"}},
			},
		},
	})

	result, err := a.Run(context.Background(), "multi-step")
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if len(result.Steps) != 3 {
		t.Errorf("expected 3 steps, got %d", len(result.Steps))
	}
	if result.Output != "step3" {
		t.Errorf("expected final output 'step3', got %v", result.Output)
	}
}

func TestParallelSteps(t *testing.T) {
	var mu sync.Mutex
	var executionTimes []time.Time

	trackTool := &ToolFunc{
		ToolName: "track",
		Desc:     "Tracks execution time",
		Fn: func(ctx context.Context, input map[string]any) (any, error) {
			mu.Lock()
			executionTimes = append(executionTimes, time.Now())
			mu.Unlock()
			time.Sleep(10 * time.Millisecond)
			return "done", nil
		},
	}

	a := New(Config{
		Name:  "test-agent",
		Tools: []Tool{trackTool},
		Planner: &testPlanner{
			steps: []Step{
				{ID: "p1", ToolName: "track", Input: map[string]any{}},
				{ID: "p2", ToolName: "track", Input: map[string]any{}},
				{ID: "p3", ToolName: "track", Input: map[string]any{}},
			},
		},
	})

	result, err := a.Run(context.Background(), "parallel")
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if len(result.Steps) != 3 {
		t.Errorf("expected 3 steps, got %d", len(result.Steps))
	}

	// All three should start nearly simultaneously since they have no deps.
	mu.Lock()
	if len(executionTimes) == 3 {
		spread := executionTimes[2].Sub(executionTimes[0])
		if spread > 50*time.Millisecond {
			t.Errorf("parallel steps should start together, spread was %v", spread)
		}
	}
	mu.Unlock()
}

func TestToolNotFound(t *testing.T) {
	a := New(Config{
		Name:  "test-agent",
		Tools: []Tool{&echoTool{}},
		Planner: &testPlanner{
			steps: []Step{
				{ID: "s1", ToolName: "nonexistent", Input: map[string]any{}},
			},
		},
	})

	result, _ := a.Run(context.Background(), "missing tool")
	if result.Error == nil {
		t.Fatal("expected error for missing tool")
	}
	if !strings.Contains(result.Error.Error(), "not found") {
		t.Errorf("expected 'not found' error, got: %v", result.Error)
	}
}

func TestToolFailure(t *testing.T) {
	a := New(Config{
		Name:    "test-agent",
		Tools:   []Tool{&failTool{}},
		Planner: &SingleStepPlanner{DefaultTool: "fail"},
	})

	result, _ := a.Run(context.Background(), "fail task")
	if result.Error == nil {
		t.Fatal("expected error from failing tool")
	}
}

func TestToolPanicRecovery(t *testing.T) {
	a := New(Config{
		Name:    "test-agent",
		Tools:   []Tool{&panicTool{}},
		Planner: &SingleStepPlanner{DefaultTool: "panic"},
	})

	result, _ := a.Run(context.Background(), "panic task")
	if result.Error == nil {
		t.Fatal("expected error from panicking tool")
	}
	if !strings.Contains(result.Error.Error(), "panic") {
		t.Errorf("expected panic error, got: %v", result.Error)
	}
}

func TestSafetyMaxSteps(t *testing.T) {
	var steps []Step
	for i := 0; i < 10; i++ {
		steps = append(steps, Step{
			ID:       fmt.Sprintf("s%d", i),
			ToolName: "echo",
			Input:    map[string]any{},
		})
	}

	a := New(Config{
		Name:    "test-agent",
		Tools:   []Tool{&echoTool{}},
		Planner: &testPlanner{steps: steps},
		Safety: SafetyConfig{
			MaxSteps: 5,
		},
	})

	result, err := a.Run(context.Background(), "too many steps")
	if err == nil {
		t.Fatal("expected error for exceeding max steps")
	}
	if !strings.Contains(result.Error.Error(), "max steps") {
		t.Errorf("expected 'max steps' error, got: %v", result.Error)
	}
}

func TestSafetyMaxDuration(t *testing.T) {
	a := New(Config{
		Name:    "test-agent",
		Tools:   []Tool{&slowTool{delay: 500 * time.Millisecond}},
		Planner: &SingleStepPlanner{DefaultTool: "slow"},
		Safety: SafetyConfig{
			MaxDuration: 50 * time.Millisecond,
		},
	})

	result, _ := a.Run(context.Background(), "slow task")
	if result.Error == nil {
		t.Fatal("expected timeout error")
	}
}

func TestSafetyForbiddenTool(t *testing.T) {
	a := New(Config{
		Name:    "test-agent",
		Tools:   []Tool{&echoTool{}},
		Planner: &SingleStepPlanner{DefaultTool: "echo"},
		Safety: SafetyConfig{
			ForbiddenTools: []string{"echo"},
		},
	})

	result, _ := a.Run(context.Background(), "forbidden")
	if result.Error == nil {
		t.Fatal("expected error for forbidden tool")
	}
	if !strings.Contains(result.Error.Error(), "forbidden") {
		t.Errorf("expected 'forbidden' error, got: %v", result.Error)
	}
}

func TestSafetyAllowlist(t *testing.T) {
	a := New(Config{
		Name:  "test-agent",
		Tools: []Tool{&echoTool{}, &addTool{}},
		Planner: &testPlanner{
			steps: []Step{
				{ID: "s1", ToolName: "add", Input: map[string]any{"a": 1, "b": 2}},
			},
		},
		Safety: SafetyConfig{
			AllowedTools: []string{"echo"}, // add is not allowed
		},
	})

	result, _ := a.Run(context.Background(), "not allowed")
	if result.Error == nil {
		t.Fatal("expected error for tool not in allowlist")
	}
	if !strings.Contains(result.Error.Error(), "allowlist") {
		t.Errorf("expected 'allowlist' error, got: %v", result.Error)
	}
}

func TestMemory(t *testing.T) {
	a := New(Config{
		Name:    "test-agent",
		Tools:   []Tool{&echoTool{}},
		Planner: &SingleStepPlanner{DefaultTool: "echo"},
	})

	// Remember.
	a.Remember("key1", "value1")
	a.Remember("key2", 42)

	// Recall.
	v, ok := a.Recall("key1")
	if !ok || v != "value1" {
		t.Errorf("expected 'value1', got %v", v)
	}

	v, ok = a.Recall("key2")
	if !ok || v != 42 {
		t.Errorf("expected 42, got %v", v)
	}

	// Unknown key.
	_, ok = a.Recall("unknown")
	if ok {
		t.Error("expected false for unknown key")
	}

	// Snapshot.
	snapshot := a.Memory()
	if len(snapshot.Entries) != 2 {
		t.Errorf("expected 2 entries, got %d", len(snapshot.Entries))
	}
	if snapshot.Facts["key1"] != "value1" {
		t.Errorf("expected fact 'key1' = 'value1'")
	}

	// Forget.
	a.Forget("key1")
	_, ok = a.Recall("key1")
	if ok {
		t.Error("expected key1 to be forgotten")
	}
}

func TestMemoryPersistsAcrossRuns(t *testing.T) {
	a := New(Config{
		Name:    "test-agent",
		Tools:   []Tool{&echoTool{}},
		Planner: &SingleStepPlanner{DefaultTool: "echo"},
	})

	a.Remember("context", "initial")

	// Run a task. It should store last_task/last_result.
	a.Run(context.Background(), "first task")

	v, ok := a.Recall("last_task")
	if !ok || v != "first task" {
		t.Errorf("expected 'first task' in memory, got %v", v)
	}

	// Original memory should persist.
	v, ok = a.Recall("context")
	if !ok || v != "initial" {
		t.Errorf("expected 'initial' in memory, got %v", v)
	}
}

func TestEventSystem(t *testing.T) {
	a := New(Config{
		Name:    "test-agent",
		Tools:   []Tool{&echoTool{}},
		Planner: &SingleStepPlanner{DefaultTool: "echo"},
	})

	var planCalled, toolCallCalled, completeCalled int32

	a.On("plan", func(any) { atomic.AddInt32(&planCalled, 1) })
	a.On("tool:call", func(any) { atomic.AddInt32(&toolCallCalled, 1) })
	a.On("complete", func(any) { atomic.AddInt32(&completeCalled, 1) })

	a.Run(context.Background(), "test events")

	if atomic.LoadInt32(&planCalled) != 1 {
		t.Error("plan event not fired")
	}
	if atomic.LoadInt32(&toolCallCalled) != 1 {
		t.Error("tool:call event not fired")
	}
	if atomic.LoadInt32(&completeCalled) != 1 {
		t.Error("complete event not fired")
	}
}

func TestEventUnsubscribe(t *testing.T) {
	a := New(Config{
		Name:    "test-agent",
		Tools:   []Tool{&echoTool{}},
		Planner: &SingleStepPlanner{DefaultTool: "echo"},
	})

	var count int32
	unsub := a.On("plan", func(any) { atomic.AddInt32(&count, 1) })

	a.Run(context.Background(), "task1")
	if atomic.LoadInt32(&count) != 1 {
		t.Error("expected 1 event")
	}

	unsub()
	a.Run(context.Background(), "task2")
	if atomic.LoadInt32(&count) != 1 {
		t.Error("expected still 1 event after unsubscribe")
	}
}

func TestStopAgent(t *testing.T) {
	a := New(Config{
		Name:    "test-agent",
		Tools:   []Tool{&echoTool{}},
		Planner: &SingleStepPlanner{DefaultTool: "echo"},
	})

	a.Stop()

	status := a.Status()
	if status.State != StateStopped {
		t.Errorf("expected stopped, got %s", status.State)
	}

	_, err := a.Run(context.Background(), "should fail")
	if err == nil {
		t.Error("expected error running stopped agent")
	}
}

func TestCostTracking(t *testing.T) {
	a := New(Config{
		Name:  "test-agent",
		Tools: []Tool{&echoTool{}},
		Planner: &testPlanner{
			steps: []Step{
				{ID: "s1", ToolName: "echo", Input: map[string]any{}},
				{ID: "s2", ToolName: "echo", Input: map[string]any{}},
				{ID: "s3", ToolName: "echo", Input: map[string]any{}},
			},
		},
	})

	var reportedCost float64
	a.On("cost", func(data any) {
		if m, ok := data.(map[string]any); ok {
			if c, ok := m["cost"].(float64); ok {
				reportedCost = c
			}
		}
	})

	result, err := a.Run(context.Background(), "cost test")
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if result.Cost <= 0 {
		t.Error("expected positive total cost")
	}
	if reportedCost <= 0 {
		t.Error("expected cost event with positive value")
	}

	status := a.Status()
	if status.TotalCost <= 0 {
		t.Error("expected agent total cost to be tracked")
	}
	if status.TasksRun != 1 {
		t.Errorf("expected 1 task run, got %d", status.TasksRun)
	}
}

func TestSequentialPlanner(t *testing.T) {
	a := New(Config{
		Name:    "test-agent",
		Tools:   []Tool{&echoTool{}},
		Planner: &SequentialPlanner{},
	})

	result, err := a.Run(context.Background(), "echo:hello | echo:world")
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if len(result.Steps) != 2 {
		t.Errorf("expected 2 steps, got %d", len(result.Steps))
	}
	if result.Output != "world" {
		t.Errorf("expected 'world', got %v", result.Output)
	}
}

func TestSelfCorrection(t *testing.T) {
	a := New(Config{
		Name:  "test-agent",
		Tools: []Tool{&failTool{}, &echoTool{}},
		Planner: &testPlanner{
			steps: []Step{
				{ID: "s1", ToolName: "fail", Input: map[string]any{}},
			},
			replanSteps: []Step{
				{ID: "recovery-1", ToolName: "echo", Input: map[string]any{"input": "recovered"}},
			},
		},
	})

	result, _ := a.Run(context.Background(), "self-correct")

	// Should have attempted recovery.
	if len(result.Steps) < 2 {
		t.Errorf("expected at least 2 steps (fail + recovery), got %d", len(result.Steps))
	}

	// Check that recovery step succeeded.
	hasRecovery := false
	for _, s := range result.Steps {
		if s.ToolName == "echo" && s.Error == nil {
			hasRecovery = true
		}
	}
	if !hasRecovery {
		t.Error("expected successful recovery step")
	}
}

func TestToolFuncAdapter(t *testing.T) {
	tool := &ToolFunc{
		ToolName: "custom",
		Desc:     "Custom tool",
		Fn: func(ctx context.Context, input map[string]any) (any, error) {
			return "custom result", nil
		},
	}

	if tool.Name() != "custom" {
		t.Errorf("expected 'custom', got %q", tool.Name())
	}
	if tool.Description() != "Custom tool" {
		t.Errorf("expected 'Custom tool', got %q", tool.Description())
	}

	result, err := tool.Execute(context.Background(), nil)
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if result != "custom result" {
		t.Errorf("expected 'custom result', got %v", result)
	}
}

func TestConcurrentTasks(t *testing.T) {
	a := New(Config{
		Name:    "test-agent",
		Tools:   []Tool{&echoTool{}},
		Planner: &SingleStepPlanner{DefaultTool: "echo"},
	})

	var wg sync.WaitGroup
	var errCount int32
	n := 10

	for i := 0; i < n; i++ {
		wg.Add(1)
		go func(i int) {
			defer wg.Done()
			task := fmt.Sprintf("task-%d", i)
			_, err := a.Run(context.Background(), task)
			if err != nil {
				atomic.AddInt32(&errCount, 1)
			}
		}(i)
	}

	wg.Wait()
	// Some may fail due to state conflicts but no panics.
	status := a.Status()
	if status.TasksRun == 0 {
		t.Error("expected at least some tasks to complete")
	}
}

func TestPlannerError(t *testing.T) {
	a := New(Config{
		Name:    "test-agent",
		Tools:   []Tool{&echoTool{}},
		Planner: &testPlanner{}, // no steps = error
	})

	result, err := a.Run(context.Background(), "bad plan")
	if err == nil {
		t.Fatal("expected error from planner")
	}
	if result.Error == nil {
		t.Error("expected result to contain error")
	}
}

func TestMaxCostLimit(t *testing.T) {
	a := New(Config{
		Name:  "test-agent",
		Tools: []Tool{&echoTool{}},
		Planner: &testPlanner{
			steps: []Step{
				{ID: "s1", ToolName: "echo", Input: map[string]any{}},
			},
		},
		Safety: SafetyConfig{
			MaxCost: 0.001, // very low, will be exceeded by base cost
		},
	})

	// First run should work (cost starts at 0).
	a.Run(context.Background(), "first")

	// Second run should hit cost limit.
	result, _ := a.Run(context.Background(), "second")
	if result.Error == nil {
		t.Error("expected cost limit error on second run")
	}
}

// ─── Found while writing the agent's guardrails as rules (29 Nov 2026) ───

func chain(tools ...string) []Step {
	var steps []Step
	for k, tool := range tools {
		s := Step{ID: fmt.Sprintf("s%d", k), ToolName: tool}
		if k > 0 {
			s.DependsOn = []string{fmt.Sprintf("s%d", k-1)}
		}
		steps = append(steps, s)
	}
	return steps
}

func counting(name string, n *int) Tool {
	return &ToolFunc{ToolName: name, Fn: func(ctx context.Context, in map[string]any) (any, error) {
		*n++
		return "ok", nil
	}}
}

func TestTheCostLimitHoldsWithinATask(t *testing.T) {
	n := 0
	a := New(Config{Name: "a", Tools: []Tool{CostedTool{Tool: counting("paid", &n), Price: 4}},
		Planner: &testPlanner{steps: chain("paid", "paid", "paid")}, Safety: SafetyConfig{MaxCost: 10}})
	r, err := a.Run(context.Background(), "t")
	if err == nil || n != 2 || r.Cost != 8 {
		t.Fatalf("calls %d, cost %v, err %v", n, r.Cost, err)
	}
}

func TestTheStepLimitCountsCallsNotThePlan(t *testing.T) {
	n := 0
	a := New(Config{Name: "a", Tools: []Tool{counting("one", &n)},
		Planner: &testPlanner{steps: chain("one", "one", "one")}, Safety: SafetyConfig{MaxSteps: 2}})
	_, err := a.Run(context.Background(), "t")
	if err == nil || n != 2 {
		t.Fatalf("calls %d, err %v", n, err)
	}
}

func TestAFailedCallIsTriedAgain(t *testing.T) {
	n := 0
	flaky := &ToolFunc{ToolName: "flaky", Fn: func(ctx context.Context, in map[string]any) (any, error) {
		n++
		if n == 1 {
			return nil, fmt.Errorf("once")
		}
		return "ok", nil
	}}
	a := New(Config{Name: "a", Tools: []Tool{flaky}, Planner: &testPlanner{steps: chain("flaky")}, Safety: SafetyConfig{MaxRetries: 1}})
	if _, err := a.Run(context.Background(), "t"); err != nil || n != 2 {
		t.Fatalf("calls %d, err %v", n, err)
	}
}

// 6 Dec 2026: the default number of tries after a failed call was 0 in Go, 1 in TypeScript and 3 in
// Python, and every try is billed. It is 0 in all three; this keeps Go there.
func TestAFailingToolIsCalledOnceUnlessRetriesAreAskedFor(t *testing.T) {
	n := 0
	bad := &ToolFunc{ToolName: "bad", Fn: func(ctx context.Context, in map[string]any) (any, error) {
		n++
		return nil, fmt.Errorf("fail")
	}}
	a := New(Config{Name: "a", Tools: []Tool{bad}, Planner: &testPlanner{steps: chain("bad")}})
	if _, err := a.Run(context.Background(), "t"); err == nil || n != 1 {
		t.Fatalf("default: calls %d, err %v", n, err)
	}
	n = 0
	b := New(Config{Name: "b", Tools: []Tool{bad}, Planner: &testPlanner{steps: chain("bad")}, Safety: SafetyConfig{MaxRetries: 2}})
	if _, err := b.Run(context.Background(), "t"); err == nil || n != 3 {
		t.Fatalf("two retries: calls %d, err %v", n, err)
	}
}
