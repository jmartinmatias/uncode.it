// Package council provides the 5-dimension evaluation engine. Each evaluator
// is a function that scores code on one dimension, mirroring the L5 agent
// pattern where each council member is an agent with a specialized lens.
//
// The five dimensions are:
//   - Correctness: does the code do what the spec says?
//   - Idiomatic:   does it follow language conventions and idioms?
//   - Composable:  is it built from lower-level primitives?
//   - Testable:    does it include meaningful tests?
//   - Elegant:     is it minimal, clear, and well-structured?
//
// Results are aggregated via a configurable weighting scheme, producing a
// final score and synthesized feedback.
package council

import (
	"context"
	"fmt"
	"strings"
	"sync"
	"time"
)

// --- Dimension ---

// Dimension identifies an evaluation axis.
type Dimension string

const (
	DimCorrectness Dimension = "correctness"
	DimIdiomatic   Dimension = "idiomatic"
	DimComposable  Dimension = "composable"
	DimTestable    Dimension = "testable"
	DimElegant     Dimension = "elegant"
)

// AllDimensions returns the canonical ordering.
func AllDimensions() []Dimension {
	return []Dimension{DimCorrectness, DimIdiomatic, DimComposable, DimTestable, DimElegant}
}

// --- Score ---

// Score captures the result of a single dimension evaluation.
type Score struct {
	Dimension Dimension `json:"dimension"`
	Value     float64   `json:"value"`    // 0.0 to 1.0
	Feedback  string    `json:"feedback"` // explanation
	Duration  time.Duration `json:"duration"`
}

// --- Evaluation ---

// Evaluation is the aggregate result from the full council.
type Evaluation struct {
	Scores       []Score           `json:"scores"`
	Weights      map[Dimension]float64 `json:"weights"`
	FinalScore   float64           `json:"final_score"`
	Feedback     string            `json:"feedback"`
	Duration     time.Duration     `json:"duration"`
}

// --- Evaluator Function ---

// EvalFunc scores code on a single dimension. It receives the code, the spec
// (or empty string), and returns a score in [0,1] plus feedback text.
type EvalFunc func(ctx context.Context, code, spec string) (score float64, feedback string, err error)

// --- Council ---

// Council is the 5-dimension evaluation engine.
type Council struct {
	mu         sync.RWMutex
	evaluators map[Dimension]EvalFunc
	weights    map[Dimension]float64
}

// New creates a Council with default equal weights and no evaluators.
// Evaluators must be registered via Register before calling Evaluate.
func New() *Council {
	weights := make(map[Dimension]float64)
	for _, d := range AllDimensions() {
		weights[d] = 1.0
	}
	return &Council{
		evaluators: make(map[Dimension]EvalFunc),
		weights:    weights,
	}
}

// Register adds an evaluator function for a dimension. Replaces any existing.
func (c *Council) Register(dim Dimension, fn EvalFunc) {
	c.mu.Lock()
	defer c.mu.Unlock()
	c.evaluators[dim] = fn
}

// SetWeight sets the weight for a dimension. Weights are relative — they are
// normalized during score aggregation.
func (c *Council) SetWeight(dim Dimension, weight float64) {
	c.mu.Lock()
	defer c.mu.Unlock()
	c.weights[dim] = weight
}

// Evaluate runs all registered evaluators in parallel (L4 task-engine pattern),
// aggregates scores with weights (L4 event-bus pattern for score aggregation),
// and synthesizes feedback (L3 pipeline: evaluate -> synthesize -> result).
func (c *Council) Evaluate(ctx context.Context, code, spec string) (*Evaluation, error) {
	c.mu.RLock()
	evals := make(map[Dimension]EvalFunc, len(c.evaluators))
	weights := make(map[Dimension]float64, len(c.weights))
	for d, fn := range c.evaluators {
		evals[d] = fn
	}
	for d, w := range c.weights {
		weights[d] = w
	}
	c.mu.RUnlock()

	if len(evals) == 0 {
		return nil, fmt.Errorf("no evaluators registered")
	}

	start := time.Now()

	// Run all evaluators in parallel — goroutines for concurrency.
	type result struct {
		dim   Dimension
		score Score
		err   error
	}

	ch := make(chan result, len(evals))
	var wg sync.WaitGroup

	for dim, fn := range evals {
		wg.Add(1)
		go func(d Dimension, f EvalFunc) {
			defer wg.Done()
			evalStart := time.Now()
			val, feedback, err := f(ctx, code, spec)
			ch <- result{
				dim: d,
				score: Score{
					Dimension: d,
					Value:     clamp(val, 0, 1),
					Feedback:  feedback,
					Duration:  time.Since(evalStart),
				},
				err: err,
			}
		}(dim, fn)
	}

	wg.Wait()
	close(ch)

	// Collect scores.
	var scores []Score
	var errs []string
	for r := range ch {
		if r.err != nil {
			errs = append(errs, fmt.Sprintf("%s: %v", r.dim, r.err))
			// Record zero score for failed evaluations.
			scores = append(scores, Score{
				Dimension: r.dim,
				Value:     0,
				Feedback:  fmt.Sprintf("evaluation error: %v", r.err),
				Duration:  r.score.Duration,
			})
			continue
		}
		scores = append(scores, r.score)
	}

	// Weighted average.
	var totalWeight float64
	var weightedSum float64
	for _, s := range scores {
		w := weights[s.Dimension]
		if w == 0 {
			w = 1.0
		}
		weightedSum += s.Value * w
		totalWeight += w
	}

	finalScore := 0.0
	if totalWeight > 0 {
		finalScore = weightedSum / totalWeight
	}

	// Synthesize feedback.
	feedback := synthesizeFeedback(scores, finalScore)

	eval := &Evaluation{
		Scores:     scores,
		Weights:    weights,
		FinalScore: finalScore,
		Feedback:   feedback,
		Duration:   time.Since(start),
	}

	if len(errs) > 0 {
		return eval, fmt.Errorf("evaluation errors: %s", strings.Join(errs, "; "))
	}

	return eval, nil
}

// EvaluateWith runs evaluation using only the specified dimensions.
func (c *Council) EvaluateWith(ctx context.Context, code, spec string, dims []Dimension) (*Evaluation, error) {
	sub := New()
	c.mu.RLock()
	for _, d := range dims {
		if fn, ok := c.evaluators[d]; ok {
			sub.evaluators[d] = fn
		}
		if w, ok := c.weights[d]; ok {
			sub.weights[d] = w
		}
	}
	c.mu.RUnlock()
	return sub.Evaluate(ctx, code, spec)
}

// synthesizeFeedback produces human-readable feedback from dimension scores.
func synthesizeFeedback(scores []Score, finalScore float64) string {
	var sb strings.Builder
	sb.WriteString(fmt.Sprintf("Overall score: %.2f/1.00\n", finalScore))

	var strengths, weaknesses []string
	for _, s := range scores {
		line := fmt.Sprintf("  %s: %.2f", s.Dimension, s.Value)
		if s.Feedback != "" {
			line += " - " + s.Feedback
		}
		sb.WriteString(line + "\n")

		if s.Value >= 0.8 {
			strengths = append(strengths, string(s.Dimension))
		} else if s.Value < 0.5 {
			weaknesses = append(weaknesses, string(s.Dimension))
		}
	}

	if len(strengths) > 0 {
		sb.WriteString("Strengths: " + strings.Join(strengths, ", ") + "\n")
	}
	if len(weaknesses) > 0 {
		sb.WriteString("Needs improvement: " + strings.Join(weaknesses, ", ") + "\n")
	}

	return sb.String()
}

func clamp(v, min, max float64) float64 {
	if v < min {
		return min
	}
	if v > max {
		return max
	}
	return v
}

// --- Built-in Evaluator Factories ---

// CorrectnessEvaluator returns an EvalFunc that checks for basic correctness
// signals: non-empty code, presence of package declaration, and function
// definitions.
func CorrectnessEvaluator() EvalFunc {
	return func(ctx context.Context, code, spec string) (float64, string, error) {
		if code == "" {
			return 0, "no code provided", nil
		}
		score := 0.3 // base score for non-empty code
		if strings.Contains(code, "package ") {
			score += 0.2
		}
		if strings.Contains(code, "func ") {
			score += 0.2
		}
		if strings.Contains(code, "return") {
			score += 0.15
		}
		if strings.Contains(code, "error") {
			score += 0.15
		}
		return clamp(score, 0, 1), "static correctness check", nil
	}
}

// IdiomaticEvaluator returns an EvalFunc that checks Go idioms.
func IdiomaticEvaluator() EvalFunc {
	return func(ctx context.Context, code, spec string) (float64, string, error) {
		if code == "" {
			return 0, "no code provided", nil
		}
		score := 0.3
		if strings.Contains(code, "context.Context") {
			score += 0.15
		}
		if strings.Contains(code, "error") {
			score += 0.15
		}
		if strings.Contains(code, "func (") { // methods
			score += 0.1
		}
		if strings.Contains(code, "interface") {
			score += 0.15
		}
		if strings.Contains(code, "// ") { // comments
			score += 0.15
		}
		return clamp(score, 0, 1), "Go idiom check", nil
	}
}

// ComposableEvaluator returns an EvalFunc that checks composition signals.
func ComposableEvaluator() EvalFunc {
	return func(ctx context.Context, code, spec string) (float64, string, error) {
		if code == "" {
			return 0, "no code provided", nil
		}
		score := 0.3
		if strings.Contains(code, "interface") {
			score += 0.2
		}
		if strings.Contains(code, "struct") {
			score += 0.15
		}
		if strings.Contains(code, "New(") || strings.Contains(code, "New(") {
			score += 0.15
		}
		if strings.Contains(code, "func ") && strings.Count(code, "func ") > 2 {
			score += 0.2
		}
		return clamp(score, 0, 1), "composability check", nil
	}
}

// TestableEvaluator returns an EvalFunc that checks for testing signals.
func TestableEvaluator() EvalFunc {
	return func(ctx context.Context, code, spec string) (float64, string, error) {
		if code == "" {
			return 0, "no code provided", nil
		}
		score := 0.2
		if strings.Contains(code, "interface") {
			score += 0.2 // interfaces enable mocking
		}
		if strings.Contains(code, "func ") {
			score += 0.2 // testable units
		}
		if strings.Contains(code, "error") {
			score += 0.2 // error paths testable
		}
		if !strings.Contains(code, "os.Exit") && !strings.Contains(code, "log.Fatal") {
			score += 0.2 // no hard exits
		}
		return clamp(score, 0, 1), "testability check", nil
	}
}

// EleganceEvaluator returns an EvalFunc that checks for code elegance.
func EleganceEvaluator() EvalFunc {
	return func(ctx context.Context, code, spec string) (float64, string, error) {
		if code == "" {
			return 0, "no code provided", nil
		}
		lines := strings.Count(code, "\n") + 1
		score := 0.3

		// Reward conciseness (not too long).
		if lines < 500 {
			score += 0.2
		}
		// Reward documentation.
		if strings.Contains(code, "// ") {
			score += 0.2
		}
		// Reward consistent structure.
		if strings.Contains(code, "package ") {
			score += 0.15
		}
		// Penalize deeply nested code (crude heuristic).
		if strings.Count(code, "\t\t\t\t") < 5 {
			score += 0.15
		}
		return clamp(score, 0, 1), "elegance check", nil
	}
}

// WithDefaults returns a council with all five built-in evaluators registered.
func WithDefaults() *Council {
	c := New()
	c.Register(DimCorrectness, CorrectnessEvaluator())
	c.Register(DimIdiomatic, IdiomaticEvaluator())
	c.Register(DimComposable, ComposableEvaluator())
	c.Register(DimTestable, TestableEvaluator())
	c.Register(DimElegant, EleganceEvaluator())
	return c
}
