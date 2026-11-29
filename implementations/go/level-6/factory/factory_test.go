package factory

import (
	"context"
	"fmt"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

// --- Test Builders ---

// successBuilder always returns valid Go code.
func successBuilder() Builder {
	return BuilderFunc(func(ctx context.Context, target BuildTarget) (string, error) {
		return fmt.Sprintf("package %s\n\nfunc Hello() string { return %q }\n",
			target.Primitive, target.String()), nil
	})
}

// failBuilder always fails.
func failBuilder() Builder {
	return BuilderFunc(func(ctx context.Context, target BuildTarget) (string, error) {
		return "", fmt.Errorf("build failed for %s", target.String())
	})
}

// flakeyBuilder fails on the first call, succeeds on subsequent calls.
func flakeyBuilder() Builder {
	var calls int64
	return BuilderFunc(func(ctx context.Context, target BuildTarget) (string, error) {
		n := atomic.AddInt64(&calls, 1)
		if n == 1 {
			return "", fmt.Errorf("transient failure")
		}
		return fmt.Sprintf("package %s\n\nfunc Hello() string { return \"ok\" }\n",
			target.Primitive), nil
	})
}

// --- Test Evaluators ---

// passEvaluator always gives a passing score.
func passEvaluator(score float64) Evaluator {
	return EvaluatorFunc(func(ctx context.Context, target BuildTarget, code string) (float64, string, error) {
		return score, "looks good", nil
	})
}

// failEvaluator always gives a failing score.
func failEvaluator() Evaluator {
	return EvaluatorFunc(func(ctx context.Context, target BuildTarget, code string) (float64, string, error) {
		return 0.1, "poor quality", nil
	})
}

// --- Tests ---

func TestBuildTarget_String(t *testing.T) {
	target := BuildTarget{Lang: "go", Level: 3, Primitive: "pipeline"}
	got := target.String()
	want := "go/level-3/pipeline"
	if got != want {
		t.Errorf("got %q, want %q", got, want)
	}
}

func TestNew_Defaults(t *testing.T) {
	f := New(Config{
		Builder:   successBuilder(),
		Evaluator: passEvaluator(0.9),
	})
	// Changed 29 Nov 2026: the default is the spec's lockThreshold, 0.8 (it was 0.7).
	if f.config.PassScore != 0.8 {
		t.Errorf("default PassScore = %f, want 0.8", f.config.PassScore)
	}
	if f.config.MaxRetries != 3 {
		t.Errorf("default MaxRetries = %d, want 3", f.config.MaxRetries)
	}
	if f.config.MaxParallel != 4 {
		t.Errorf("default MaxParallel = %d, want 4", f.config.MaxParallel)
	}
	if f.state != FactoryIdle {
		t.Errorf("initial state = %q, want %q", f.state, FactoryIdle)
	}
}

func TestBuild_Success(t *testing.T) {
	f := New(Config{
		Builder:   successBuilder(),
		Evaluator: passEvaluator(0.9),
	})

	ctx := context.Background()
	result, err := f.Build(ctx, "go", 0, "value")
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if result.State != BuildLocked {
		t.Errorf("state = %q, want %q", result.State, BuildLocked)
	}
	if result.Score != 0.9 {
		t.Errorf("score = %f, want 0.9", result.Score)
	}
	if result.Output == "" {
		t.Error("expected non-empty output")
	}
	if result.Attempts != 1 {
		t.Errorf("attempts = %d, want 1", result.Attempts)
	}
}

func TestBuild_FailAllRetries(t *testing.T) {
	f := New(Config{
		Builder:    failBuilder(),
		Evaluator:  passEvaluator(0.9),
		MaxRetries: 2,
	})

	ctx := context.Background()
	result, err := f.Build(ctx, "go", 0, "value")
	if err == nil {
		t.Fatal("expected error")
	}
	if result.State != BuildFailed {
		t.Errorf("state = %q, want %q", result.State, BuildFailed)
	}
	// Changed 29 Nov 2026: MaxRetries counts the tries after the first, so 2 retries are 3 tries.
	if result.Attempts != 3 {
		t.Errorf("attempts = %d, want 3", result.Attempts)
	}
}

func TestBuild_RetryOnLowScore(t *testing.T) {
	f := New(Config{
		Builder:    successBuilder(),
		Evaluator:  failEvaluator(),
		MaxRetries: 2,
		PassScore:  0.8,
	})

	ctx := context.Background()
	result, err := f.Build(ctx, "go", 0, "value")
	if err == nil {
		t.Fatal("expected error for low score")
	}
	if result.State != BuildFailed {
		t.Errorf("state = %q, want %q", result.State, BuildFailed)
	}
	// Changed 29 Nov 2026: MaxRetries counts the tries after the first, so 2 retries are 3 tries.
	if result.Attempts != 3 {
		t.Errorf("attempts = %d, want 3", result.Attempts)
	}
}

func TestBuild_FlakeyBuilder_RecoversOnRetry(t *testing.T) {
	f := New(Config{
		Builder:    flakeyBuilder(),
		Evaluator:  passEvaluator(0.85),
		MaxRetries: 3,
	})

	ctx := context.Background()
	result, err := f.Build(ctx, "go", 0, "value")
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if result.State != BuildLocked {
		t.Errorf("state = %q, want %q", result.State, BuildLocked)
	}
	if result.Attempts < 2 {
		t.Errorf("expected at least 2 attempts, got %d", result.Attempts)
	}
}

func TestBuildLevel_Parallel(t *testing.T) {
	var buildCount int64
	builder := BuilderFunc(func(ctx context.Context, target BuildTarget) (string, error) {
		atomic.AddInt64(&buildCount, 1)
		time.Sleep(10 * time.Millisecond) // simulate work
		return fmt.Sprintf("package %s\n", target.Primitive), nil
	})

	f := New(Config{
		Builder:     builder,
		Evaluator:   passEvaluator(0.9),
		MaxParallel: 3,
	})

	ctx := context.Background()
	results, err := f.BuildLevel(ctx, "go", 0, []string{"value", "function", "error"})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if len(results) != 3 {
		t.Errorf("got %d results, want 3", len(results))
	}
	if atomic.LoadInt64(&buildCount) != 3 {
		t.Errorf("build count = %d, want 3", atomic.LoadInt64(&buildCount))
	}

	for _, r := range results {
		if r.State != BuildLocked {
			t.Errorf("target %s: state = %q, want %q", r.Target.String(), r.State, BuildLocked)
		}
	}
}

func TestBuildAll_SequentialLevels(t *testing.T) {
	f := New(Config{
		Builder:   successBuilder(),
		Evaluator: passEvaluator(0.9),
	})

	levels := map[int][]string{
		0: {"value", "function"},
		1: {"pipeline"},
	}

	ctx := context.Background()
	results, err := f.BuildAll(ctx, "go", levels)
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if len(results) != 3 {
		t.Errorf("got %d results, want 3", len(results))
	}
}

func TestStatus(t *testing.T) {
	f := New(Config{
		Builder:   successBuilder(),
		Evaluator: passEvaluator(0.9),
	})

	status := f.Status()
	if status.State != FactoryIdle {
		t.Errorf("state = %q, want %q", status.State, FactoryIdle)
	}

	ctx := context.Background()
	f.Build(ctx, "go", 0, "value")

	status = f.Status()
	if status.Locked != 1 {
		t.Errorf("locked = %d, want 1", status.Locked)
	}
	if status.TotalBuilds < 1 {
		t.Errorf("total builds = %d, want >= 1", status.TotalBuilds)
	}
}

func TestResult_Lookup(t *testing.T) {
	f := New(Config{
		Builder:   successBuilder(),
		Evaluator: passEvaluator(0.9),
	})

	ctx := context.Background()
	f.Build(ctx, "go", 0, "value")

	r, ok := f.Result("go", 0, "value")
	if !ok {
		t.Fatal("expected result to be found")
	}
	if r.State != BuildLocked {
		t.Errorf("state = %q, want %q", r.State, BuildLocked)
	}

	_, ok = f.Result("go", 0, "nonexistent")
	if ok {
		t.Error("expected result not found")
	}
}

func TestEvents(t *testing.T) {
	f := New(Config{
		Builder:   successBuilder(),
		Evaluator: passEvaluator(0.9),
	})

	var mu sync.Mutex
	var events []Event
	unsub := f.On(func(e Event) {
		mu.Lock()
		events = append(events, e)
		mu.Unlock()
	})

	ctx := context.Background()
	f.Build(ctx, "go", 0, "value")

	unsub()

	mu.Lock()
	defer mu.Unlock()
	if len(events) == 0 {
		t.Error("expected at least one event")
	}

	// Verify we got a locked event.
	foundLocked := false
	for _, e := range events {
		if e.Type == "build:locked" {
			foundLocked = true
		}
	}
	if !foundLocked {
		t.Error("expected build:locked event")
	}
}

func TestStop(t *testing.T) {
	f := New(Config{
		Builder:   successBuilder(),
		Evaluator: passEvaluator(0.9),
	})

	f.Stop()
	status := f.Status()
	if status.State != FactoryStopped {
		t.Errorf("state = %q, want %q", status.State, FactoryStopped)
	}
}

func TestBuild_ContextCancellation(t *testing.T) {
	slowBuilder := BuilderFunc(func(ctx context.Context, target BuildTarget) (string, error) {
		select {
		case <-ctx.Done():
			return "", ctx.Err()
		case <-time.After(5 * time.Second):
			return "package foo\n", nil
		}
	})

	f := New(Config{
		Builder:      slowBuilder,
		Evaluator:    passEvaluator(0.9),
		BuildTimeout: 50 * time.Millisecond,
		MaxRetries:   1,
	})

	ctx := context.Background()
	result, err := f.Build(ctx, "go", 0, "value")
	if err == nil {
		t.Fatal("expected error from timeout")
	}
	if result.State != BuildFailed {
		t.Errorf("state = %q, want %q", result.State, BuildFailed)
	}
}

// ─── Found while writing the factory's rules (29 Nov 2026) ───

func countingBuilder(n *int64) Builder {
	return BuilderFunc(func(ctx context.Context, t BuildTarget) (string, error) {
		atomic.AddInt64(n, 1)
		return "code", nil
	})
}

func TestALockedTargetIsNotBuiltAgain(t *testing.T) {
	var n int64
	f := New(Config{Builder: countingBuilder(&n), Evaluator: passEvaluator(0.9)})
	ctx := context.Background()
	f.Build(ctx, "go", 0, "value")
	f.Build(ctx, "go", 0, "value")
	f.BuildAll(ctx, "go", map[int][]string{0: {"value"}})
	if n != 1 {
		t.Fatalf("built %d times", n)
	}
}

func TestLevelsAboveSixAreBuilt(t *testing.T) {
	var n int64
	f := New(Config{Builder: countingBuilder(&n), Evaluator: passEvaluator(0.9)})
	f.BuildAll(context.Background(), "go", map[int][]string{7: {"federation"}, 9: {"philosopher"}})
	if n != 2 {
		t.Fatalf("built %d targets, want 2", n)
	}
}

func TestALevelsResultsComeInItsOrder(t *testing.T) {
	var n int64
	f := New(Config{Builder: countingBuilder(&n), Evaluator: passEvaluator(0.9)})
	prims := []string{"e", "d", "c", "b", "a"}
	for k := 0; k < 10; k++ {
		rs, _ := f.BuildLevel(context.Background(), "go", k, prims)
		for i, r := range rs {
			if r.Target.Primitive != prims[i] {
				t.Fatalf("order %v", rs)
			}
		}
	}
}
