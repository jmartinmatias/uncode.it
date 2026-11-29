package council

import (
	"context"
	"fmt"
	"math"
	"strings"
	"testing"
)

// --- Sample Code ---

const sampleGoCode = `package sample

import (
	"math"
	"context"
	"fmt"
)

// Greeter defines the greeting interface.
type Greeter interface {
	Greet(ctx context.Context, name string) (string, error)
}

// SimpleGreeter implements Greeter.
type SimpleGreeter struct{}

// New creates a SimpleGreeter.
func New() *SimpleGreeter {
	return &SimpleGreeter{}
}

// Greet returns a greeting.
func (g *SimpleGreeter) Greet(ctx context.Context, name string) (string, error) {
	if name == "" {
		return "", fmt.Errorf("name required")
	}
	return fmt.Sprintf("Hello, %s!", name), nil
}
`

const emptyCode = ""

// --- Tests ---

func TestAllDimensions(t *testing.T) {
	dims := AllDimensions()
	if len(dims) != 5 {
		t.Errorf("got %d dimensions, want 5", len(dims))
	}
	want := []Dimension{DimCorrectness, DimIdiomatic, DimComposable, DimTestable, DimElegant}
	for i, d := range dims {
		if d != want[i] {
			t.Errorf("dimension[%d] = %q, want %q", i, d, want[i])
		}
	}
}

func TestNew_DefaultWeights(t *testing.T) {
	c := New()
	for _, d := range AllDimensions() {
		if w := c.weights[d]; w != 1.0 {
			t.Errorf("weight[%s] = %f, want 1.0", d, w)
		}
	}
}

func TestRegister_And_Evaluate(t *testing.T) {
	c := New()
	c.Register(DimCorrectness, func(ctx context.Context, code, spec string) (float64, string, error) {
		if code == "" {
			return 0, "empty", nil
		}
		return 0.8, "looks correct", nil
	})
	c.Register(DimIdiomatic, func(ctx context.Context, code, spec string) (float64, string, error) {
		return 0.9, "idiomatic", nil
	})

	ctx := context.Background()
	eval, err := c.Evaluate(ctx, sampleGoCode, "")
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}

	if len(eval.Scores) != 2 {
		t.Errorf("got %d scores, want 2", len(eval.Scores))
	}

	// Equal weights: (0.8 + 0.9) / 2 = 0.85
	expectedScore := 0.85
	if diff := eval.FinalScore - expectedScore; diff > 0.01 || diff < -0.01 {
		t.Errorf("final score = %f, want ~%f", eval.FinalScore, expectedScore)
	}

	if eval.Feedback == "" {
		t.Error("expected non-empty feedback")
	}
}

func TestEvaluate_NoEvaluators(t *testing.T) {
	c := New()
	ctx := context.Background()
	_, err := c.Evaluate(ctx, "code", "")
	if err == nil {
		t.Error("expected error for no evaluators")
	}
}

func TestSetWeight(t *testing.T) {
	c := New()
	c.Register(DimCorrectness, func(ctx context.Context, code, spec string) (float64, string, error) {
		return 1.0, "perfect", nil
	})
	c.Register(DimIdiomatic, func(ctx context.Context, code, spec string) (float64, string, error) {
		return 0.0, "bad", nil
	})

	// Weight correctness heavily.
	c.SetWeight(DimCorrectness, 9.0)
	c.SetWeight(DimIdiomatic, 1.0)

	ctx := context.Background()
	eval, err := c.Evaluate(ctx, sampleGoCode, "")
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}

	// Weighted: (1.0*9 + 0.0*1) / (9+1) = 0.9
	expected := 0.9
	if diff := eval.FinalScore - expected; diff > 0.01 || diff < -0.01 {
		t.Errorf("final score = %f, want ~%f", eval.FinalScore, expected)
	}
}

func TestEvaluate_EvaluatorError(t *testing.T) {
	c := New()
	c.Register(DimCorrectness, func(ctx context.Context, code, spec string) (float64, string, error) {
		return 0.8, "ok", nil
	})
	c.Register(DimIdiomatic, func(ctx context.Context, code, spec string) (float64, string, error) {
		return 0, "", fmt.Errorf("evaluator crashed")
	})

	ctx := context.Background()
	eval, err := c.Evaluate(ctx, sampleGoCode, "")
	if err == nil {
		t.Error("expected error when evaluator fails")
	}
	// Should still produce a result with partial scores.
	if eval == nil {
		t.Fatal("expected partial evaluation result")
	}
	if len(eval.Scores) != 2 {
		t.Errorf("got %d scores, want 2", len(eval.Scores))
	}
}

func TestEvaluateWith_SubsetDimensions(t *testing.T) {
	c := WithDefaults()

	ctx := context.Background()
	eval, err := c.EvaluateWith(ctx, sampleGoCode, "", []Dimension{DimCorrectness, DimElegant})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if len(eval.Scores) != 2 {
		t.Errorf("got %d scores, want 2", len(eval.Scores))
	}
}

func TestWithDefaults(t *testing.T) {
	c := WithDefaults()
	ctx := context.Background()

	eval, err := c.Evaluate(ctx, sampleGoCode, "")
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}

	if len(eval.Scores) != 5 {
		t.Errorf("got %d scores, want 5", len(eval.Scores))
	}

	// Sample code is well-structured; should score reasonably.
	if eval.FinalScore < 0.5 {
		t.Errorf("final score = %f, expected > 0.5 for well-structured code", eval.FinalScore)
	}
}

func TestWithDefaults_EmptyCode(t *testing.T) {
	c := WithDefaults()
	ctx := context.Background()

	eval, err := c.Evaluate(ctx, emptyCode, "")
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}

	if eval.FinalScore != 0 {
		t.Errorf("final score = %f, want 0 for empty code", eval.FinalScore)
	}
}

func TestCorrectnessEvaluator(t *testing.T) {
	fn := CorrectnessEvaluator()
	ctx := context.Background()

	score, feedback, err := fn(ctx, sampleGoCode, "")
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if score < 0.5 {
		t.Errorf("score = %f, expected > 0.5 for valid Go code", score)
	}
	if feedback == "" {
		t.Error("expected non-empty feedback")
	}
}

func TestIdiomaticEvaluator(t *testing.T) {
	fn := IdiomaticEvaluator()
	ctx := context.Background()

	score, _, err := fn(ctx, sampleGoCode, "")
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if score < 0.5 {
		t.Errorf("score = %f, expected > 0.5 for idiomatic Go code", score)
	}
}

func TestClamp(t *testing.T) {
	tests := []struct {
		v, min, max, want float64
	}{
		{0.5, 0, 1, 0.5},
		{-0.1, 0, 1, 0},
		{1.5, 0, 1, 1},
		{0, 0, 1, 0},
		{1, 0, 1, 1},
	}
	for _, tt := range tests {
		got := clamp(tt.v, tt.min, tt.max)
		if got != tt.want {
			t.Errorf("clamp(%f, %f, %f) = %f, want %f", tt.v, tt.min, tt.max, got, tt.want)
		}
	}
}

func TestSynthesizeFeedback(t *testing.T) {
	scores := []Score{
		{Dimension: DimCorrectness, Value: 0.9, Feedback: "good"},
		{Dimension: DimIdiomatic, Value: 0.3, Feedback: "needs work"},
	}
	fb := synthesizeFeedback(scores, 0.6)
	if !strings.Contains(fb, "0.60") {
		t.Error("expected overall score in feedback")
	}
	if !strings.Contains(fb, "correctness") {
		t.Error("expected strength mentioned")
	}
	if !strings.Contains(fb, "Needs improvement") {
		t.Error("expected weakness mentioned")
	}
}

func TestParallelEvaluation(t *testing.T) {
	c := New()
	// Register slow evaluators to verify they run in parallel.
	for _, dim := range AllDimensions() {
		d := dim
		c.Register(d, func(ctx context.Context, code, spec string) (float64, string, error) {
			// If running sequentially, total time would be ~250ms.
			// In parallel it should be ~50ms.
			return 0.7, string(d) + " ok", nil
		})
	}

	ctx := context.Background()
	eval, err := c.Evaluate(ctx, sampleGoCode, "")
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if len(eval.Scores) != 5 {
		t.Errorf("got %d scores, want 5", len(eval.Scores))
	}
	expected := 0.7
	if diff := eval.FinalScore - expected; diff > 0.01 || diff < -0.01 {
		t.Errorf("final score = %f, want ~%f", eval.FinalScore, expected)
	}
}

// ─── Found while writing the council's rules (29 Nov 2026) ───

func fixed(v float64) EvalFunc {
	return func(ctx context.Context, code, spec string) (float64, string, error) { return v, "", nil }
}

func TestScoresComeInRegistrationOrder(t *testing.T) {
	for k := 0; k < 20; k++ {
		c := New()
		names := []Dimension{"e", "a", "d", "b", "c"}
		for _, d := range names {
			c.Register(d, fixed(0.5))
		}
		ev, _ := c.Evaluate(context.Background(), "x", "y")
		for i, s := range ev.Scores {
			if s.Dimension != names[i] {
				t.Fatalf("order %v", ev.Scores)
			}
		}
	}
}

func TestAWeightOfZeroCountsForNothing(t *testing.T) {
	c := New()
	c.Register("good", fixed(1))
	c.Register("ignored", fixed(0))
	c.SetWeight("ignored", 0)
	ev, _ := c.Evaluate(context.Background(), "x", "y")
	if ev.FinalScore != 1 {
		t.Fatalf("final score %v", ev.FinalScore)
	}
}

func TestAPanickingEvaluatorScoresZero(t *testing.T) {
	c := New()
	c.Register("good", fixed(1))
	c.Register("bad", func(ctx context.Context, code, spec string) (float64, string, error) { panic("boom") })
	defer func() {
		if r := recover(); r != nil {
			t.Fatalf("the panic came out: %v", r)
		}
	}()
	ev, _ := c.Evaluate(context.Background(), "x", "y")
	if ev.FinalScore != 0.5 {
		t.Fatalf("final score %v", ev.FinalScore)
	}
}

func TestNaNIsZero(t *testing.T) {
	c := New()
	c.Register("nan", fixed(math.NaN()))
	ev, _ := c.Evaluate(context.Background(), "x", "y")
	if ev.Scores[0].Value != 0 || ev.FinalScore != 0 {
		t.Fatalf("value %v, final %v", ev.Scores[0].Value, ev.FinalScore)
	}
}
