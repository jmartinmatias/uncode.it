package evolver

import (
	"context"
	"fmt"
	"math"
	"sync/atomic"
	"testing"
)

// --- Test Strategies ---

func goodStrategy() Strategy {
	return Strategy{
		Name:        "good",
		Description: "consistently high scorer",
		Execute: func(ctx context.Context, input any) (any, float64, error) {
			return "good output", 0.9, nil
		},
	}
}

func badStrategy() Strategy {
	return Strategy{
		Name:        "bad",
		Description: "consistently low scorer",
		Execute: func(ctx context.Context, input any) (any, float64, error) {
			return "bad output", 0.3, nil
		},
	}
}

func flakeyStrategy() Strategy {
	// Changed 29 Nov 2026: the trials run in parallel, so the count is atomic (it raced).
	var calls int64
	return Strategy{
		Name:        "flakey",
		Description: "sometimes fails",
		Execute: func(ctx context.Context, input any) (any, float64, error) {
			if atomic.AddInt64(&calls, 1)%2 == 0 {
				return nil, 0, fmt.Errorf("flake!")
			}
			return "flakey output", 0.7, nil
		},
	}
}

func mediumStrategy() Strategy {
	return Strategy{
		Name:        "medium",
		Description: "medium scorer",
		Execute: func(ctx context.Context, input any) (any, float64, error) {
			return "medium output", 0.6, nil
		},
	}
}

// --- Tests ---

func TestNew(t *testing.T) {
	e := New()
	if e == nil {
		t.Fatal("expected non-nil evolver")
	}
	if len(e.experiments) != 0 {
		t.Errorf("expected empty experiments, got %d", len(e.experiments))
	}
}

func TestRunExperiment_TooFewStrategies(t *testing.T) {
	e := New()
	ctx := context.Background()
	_, err := e.RunExperiment(ctx, ExperimentConfig{
		Strategies: []Strategy{goodStrategy()},
		Trials:     3,
	})
	if err == nil {
		t.Error("expected error for < 2 strategies")
	}
}

func TestRunExperiment_GoodVsBad(t *testing.T) {
	e := New()
	ctx := context.Background()

	result, err := e.RunExperiment(ctx, ExperimentConfig{
		ID:         "test-1",
		Strategies: []Strategy{goodStrategy(), badStrategy()},
		Trials:     5,
		Input:      "test input",
	})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}

	if result.State != ExpComplete {
		t.Errorf("state = %q, want %q", result.State, ExpComplete)
	}
	if result.Winner != "good" {
		t.Errorf("winner = %q, want %q", result.Winner, "good")
	}
	if len(result.Trials) != 10 { // 2 strategies * 5 trials
		t.Errorf("got %d trials, want 10", len(result.Trials))
	}
	if len(result.Stats) != 2 {
		t.Errorf("got %d stats, want 2", len(result.Stats))
	}

	// Verify stats ordering (best first).
	if result.Stats[0].Name != "good" {
		t.Errorf("best strategy = %q, want %q", result.Stats[0].Name, "good")
	}
	if result.Stats[0].MeanScore < 0.85 {
		t.Errorf("good mean = %f, want >= 0.85", result.Stats[0].MeanScore)
	}

	// Confidence should be > 0 since good is clearly better.
	if result.Confidence <= 0 {
		t.Errorf("confidence = %f, want > 0", result.Confidence)
	}
}

func TestRunExperiment_WithFlakey(t *testing.T) {
	e := New()
	ctx := context.Background()

	result, err := e.RunExperiment(ctx, ExperimentConfig{
		ID:         "test-flakey",
		Strategies: []Strategy{goodStrategy(), flakeyStrategy()},
		Trials:     4,
		Input:      "test",
	})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}

	if result.Winner != "good" {
		t.Errorf("winner = %q, want %q", result.Winner, "good")
	}

	// Flakey strategy should have non-zero fail rate.
	for _, st := range result.Stats {
		if st.Name == "flakey" && st.FailRate == 0 {
			t.Error("expected non-zero fail rate for flakey strategy")
		}
	}
}

func TestRunExperiment_DefaultsApplied(t *testing.T) {
	e := New()
	ctx := context.Background()

	result, err := e.RunExperiment(ctx, ExperimentConfig{
		Strategies: []Strategy{goodStrategy(), badStrategy()},
		// No ID, Trials, MaxParallel, or Timeout set.
	})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}

	if result.ID == "" {
		t.Error("expected auto-generated ID")
	}
	// Default trials = 5, so 2 strategies * 5 = 10.
	if len(result.Trials) != 10 {
		t.Errorf("got %d trials, want 10 (default 5 per strategy)", len(result.Trials))
	}
}

func TestGetExperiment(t *testing.T) {
	e := New()
	ctx := context.Background()

	e.RunExperiment(ctx, ExperimentConfig{
		ID:         "lookup-test",
		Strategies: []Strategy{goodStrategy(), badStrategy()},
		Trials:     2,
	})

	r, ok := e.GetExperiment("lookup-test")
	if !ok {
		t.Fatal("expected experiment to be found")
	}
	if r.Winner != "good" {
		t.Errorf("winner = %q, want %q", r.Winner, "good")
	}

	_, ok = e.GetExperiment("nonexistent")
	if ok {
		t.Error("expected experiment not found")
	}
}

func TestListExperiments(t *testing.T) {
	e := New()
	ctx := context.Background()

	e.RunExperiment(ctx, ExperimentConfig{
		ID:         "exp-1",
		Strategies: []Strategy{goodStrategy(), badStrategy()},
		Trials:     2,
	})
	e.RunExperiment(ctx, ExperimentConfig{
		ID:         "exp-2",
		Strategies: []Strategy{goodStrategy(), mediumStrategy()},
		Trials:     2,
	})

	list := e.ListExperiments()
	if len(list) != 2 {
		t.Errorf("got %d experiments, want 2", len(list))
	}
}

func TestCompare(t *testing.T) {
	e := New()
	ctx := context.Background()

	winner, result, err := e.Compare(ctx, goodStrategy(), badStrategy(), 5, nil)
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if winner != "good" {
		t.Errorf("winner = %q, want %q", winner, "good")
	}
	if result == nil {
		t.Fatal("expected non-nil result")
	}
}

// --- Statistics Tests ---

func TestMean(t *testing.T) {
	tests := []struct {
		input []float64
		want  float64
	}{
		{[]float64{1, 2, 3, 4, 5}, 3},
		{[]float64{0.5, 0.5}, 0.5},
		{[]float64{}, 0},
		{[]float64{1}, 1},
	}
	for _, tt := range tests {
		got := mean(tt.input)
		if got != tt.want {
			t.Errorf("mean(%v) = %f, want %f", tt.input, got, tt.want)
		}
	}
}

func TestStddev(t *testing.T) {
	// All same values: stddev should be 0.
	got := stddev([]float64{5, 5, 5, 5})
	if got != 0 {
		t.Errorf("stddev of constant = %f, want 0", got)
	}

	// Known case: [2, 4, 4, 4, 5, 5, 7, 9] -> sample stddev ~2.138
	got = stddev([]float64{2, 4, 4, 4, 5, 5, 7, 9})
	if math.Abs(got-2.138) > 0.01 {
		t.Errorf("stddev = %f, want ~2.138", got)
	}

	// Single element: stddev = 0.
	got = stddev([]float64{42})
	if got != 0 {
		t.Errorf("stddev of single = %f, want 0", got)
	}
}

func TestMinMax(t *testing.T) {
	xs := []float64{3, 1, 4, 1, 5, 9, 2, 6}
	if m := min(xs); m != 1 {
		t.Errorf("min = %f, want 1", m)
	}
	if m := max(xs); m != 9 {
		t.Errorf("max = %f, want 9", m)
	}

	if m := min(nil); m != 0 {
		t.Errorf("min(nil) = %f, want 0", m)
	}
	if m := max(nil); m != 0 {
		t.Errorf("max(nil) = %f, want 0", m)
	}
}

func TestClamp(t *testing.T) {
	tests := []struct {
		v, lo, hi, want float64
	}{
		{0.5, 0, 1, 0.5},
		{-1, 0, 1, 0},
		{2, 0, 1, 1},
		{0, 0, 1, 0},
		{1, 0, 1, 1},
	}
	for _, tt := range tests {
		got := clamp(tt.v, tt.lo, tt.hi)
		if got != tt.want {
			t.Errorf("clamp(%f, %f, %f) = %f, want %f", tt.v, tt.lo, tt.hi, got, tt.want)
		}
	}
}

func TestThreeWayExperiment(t *testing.T) {
	e := New()
	ctx := context.Background()

	result, err := e.RunExperiment(ctx, ExperimentConfig{
		ID:         "three-way",
		Strategies: []Strategy{goodStrategy(), mediumStrategy(), badStrategy()},
		Trials:     3,
	})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}

	if result.Winner != "good" {
		t.Errorf("winner = %q, want %q", result.Winner, "good")
	}
	if len(result.Stats) != 3 {
		t.Errorf("got %d stats, want 3", len(result.Stats))
	}
	// Verify ordering: good > medium > bad.
	if result.Stats[0].Name != "good" {
		t.Errorf("rank 1 = %q, want good", result.Stats[0].Name)
	}
	if result.Stats[1].Name != "medium" {
		t.Errorf("rank 2 = %q, want medium", result.Stats[1].Name)
	}
	if result.Stats[2].Name != "bad" {
		t.Errorf("rank 3 = %q, want bad", result.Stats[2].Name)
	}
}

// ─── Found while writing the evolver's rules (29 Nov 2026) ───

func ab(score float64) []ABBuild { return []ABBuild{{Primitive: "p", OK: true, Score: &score}} }

func TestTheVariantMustBeatTheControlByMoreThanTheThreshold(t *testing.T) {
	e := New()
	if w := e.Record("h", nil, ab(0.7), ab(0.8)).Winner; w != "tie" {
		t.Fatalf("0.1 exactly: %s", w)
	}
	if w := e.Record("h", nil, ab(0.5), ab(0.8)).Winner; w != "variant" {
		t.Fatalf("%s", w)
	}
	if r := e.Record("h", nil, ab(0.8), ab(0.5)).Regressions; len(r) != 1 || r[0] != "p" {
		t.Fatalf("regressions %v", r)
	}
}

func TestApplyNeedsTheLastExperimentToBeAWin(t *testing.T) {
	e := New()
	e.Record("h", "S", ab(0.2), ab(0.9))
	if s, ok := e.Apply("h"); !ok || s != "S" {
		t.Fatalf("apply %v %v", s, ok)
	}
	e.Record("h", "S", ab(0.5), ab(0.5))
	if _, ok := e.Apply("h"); ok {
		t.Fatal("applied after a tie")
	}
}

func TestAnalyzeIsBestFirst(t *testing.T) {
	e := New()
	e.Record("low", nil, ab(0.5), ab(0.4))
	e.Record("high", nil, ab(0.1), ab(0.9))
	recs := e.Analyze()
	if len(recs) != 2 || recs[0].Name != "high" {
		t.Fatalf("order %v", recs)
	}
}
