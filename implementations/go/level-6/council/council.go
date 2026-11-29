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
	"math"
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
	Dimension Dimension     `json:"dimension"`
	Value     float64       `json:"value"`    // 0.0 to 1.0
	Feedback  string        `json:"feedback"` // explanation
	Duration  time.Duration `json:"duration"`
	// Pass is true when the score reaches the dimension's threshold (added 29 Nov 2026).
	Pass bool `json:"pass"`
}

// --- Evaluation ---

// Evaluation is the aggregate result from the full council.
type Evaluation struct {
	Scores     []Score               `json:"scores"`
	Weights    map[Dimension]float64 `json:"weights"`
	FinalScore float64               `json:"final_score"`
	// Pass: the final score reaches the pass threshold, or by unanimity every dimension passes
	// (added 29 Nov 2026; there was no verdict).
	Pass     bool          `json:"pass"`
	Feedback string        `json:"feedback"`
	Duration time.Duration `json:"duration"`
}

// --- Evaluator Function ---

// EvalFunc scores code on a single dimension. It receives the code, the spec
// (or empty string), and returns a score in [0,1] plus feedback text.
type EvalFunc func(ctx context.Context, code, spec string) (score float64, feedback string, err error)

// --- Council ---

// Council is the 5-dimension evaluation engine.
type Council struct {
	mu                           sync.RWMutex
	evaluators                   map[Dimension]EvalFunc
	weights                      map[Dimension]float64
	order                        []Dimension // registration order: the order of the scores
	thresholds                   map[Dimension]float64
	lensThreshold, passThreshold float64
	unanimous                    bool
}

// Scores are compared with this slack, so a score that is its threshold up to float rounding passes.
const eps = 1e-9

// SetThreshold sets the pass threshold of one dimension (default: the lens threshold, 0.6).
func (c *Council) SetThreshold(dim Dimension, t float64) {
	c.mu.Lock()
	defer c.mu.Unlock()
	c.thresholds[dim] = t
}

// SetLensThreshold sets the pass threshold of every dimension without its own (default 0.6).
func (c *Council) SetLensThreshold(t float64) {
	c.mu.Lock()
	defer c.mu.Unlock()
	c.lensThreshold = t
}

// SetPassThreshold sets the final score the council passes at (default 0.7).
func (c *Council) SetPassThreshold(t float64) {
	c.mu.Lock()
	defer c.mu.Unlock()
	c.passThreshold = t
}

// SetUnanimous makes the council pass only when every dimension passes, whatever the final score.
func (c *Council) SetUnanimous(u bool) {
	c.mu.Lock()
	defer c.mu.Unlock()
	c.unanimous = u
}

// New creates a Council with default equal weights and no evaluators.
// Evaluators must be registered via Register before calling Evaluate.
func New() *Council {
	weights := make(map[Dimension]float64)
	for _, d := range AllDimensions() {
		weights[d] = 1.0
	}
	return &Council{
		evaluators:    make(map[Dimension]EvalFunc),
		weights:       weights,
		thresholds:    make(map[Dimension]float64),
		lensThreshold: 0.6,
		passThreshold: 0.7,
	}
}

// Register adds an evaluator function for a dimension. Replaces any existing.
func (c *Council) Register(dim Dimension, fn EvalFunc) {
	c.mu.Lock()
	defer c.mu.Unlock()
	if _, ok := c.evaluators[dim]; !ok {
		c.order = append(c.order, dim)
	}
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
// Evaluate runs every registered evaluator once, in parallel, and gives their scores in
// registration order: the rules proved in Lean (Level6.lean, `council_*`). A score is held between
// 0 and 1 (NaN is 0), an evaluator that fails or panics scores 0, a weight of 0 counts for nothing,
// a score that reaches its threshold passes. Until 29 Nov 2026 the scores came in a random order, a
// weight of 0 counted as 1, a panicking evaluator took the process down, NaN went through the clamp,
// and there was no pass or fail.
func (c *Council) Evaluate(ctx context.Context, code, spec string) (*Evaluation, error) {
	c.mu.RLock()
	order := append([]Dimension(nil), c.order...)
	evals := make(map[Dimension]EvalFunc, len(c.evaluators))
	weights := make(map[Dimension]float64, len(c.weights))
	thresholds := make(map[Dimension]float64, len(c.thresholds))
	for d, fn := range c.evaluators {
		evals[d] = fn
	}
	for d, w := range c.weights {
		weights[d] = w
	}
	for d, th := range c.thresholds {
		thresholds[d] = th
	}
	lensThreshold, passThreshold, unanimous := c.lensThreshold, c.passThreshold, c.unanimous
	c.mu.RUnlock()

	if len(evals) == 0 {
		return nil, fmt.Errorf("no evaluators registered")
	}

	start := time.Now()
	scores := make([]Score, len(order))
	errs := make([]error, len(order))
	var wg sync.WaitGroup
	for i, dim := range order {
		wg.Add(1)
		go func(i int, d Dimension, f EvalFunc) {
			defer wg.Done()
			evalStart := time.Now()
			var val float64
			var feedback string
			var err error
			func() {
				defer func() {
					if r := recover(); r != nil {
						err = fmt.Errorf("evaluator panicked: %v", r)
					}
				}()
				val, feedback, err = f(ctx, code, spec)
			}()
			if err != nil {
				val, feedback = 0, fmt.Sprintf("evaluation error: %v", err)
			}
			scores[i] = Score{Dimension: d, Value: clamp(val, 0, 1), Feedback: feedback, Duration: time.Since(evalStart)}
			errs[i] = err
		}(i, dim, evals[dim])
	}
	wg.Wait()

	var totalWeight, weightedSum float64
	allPass := true
	var msgs []string
	for i := range scores {
		s := &scores[i]
		th, ok := thresholds[s.Dimension]
		if !ok {
			th = lensThreshold
		}
		s.Pass = s.Value >= th-eps
		allPass = allPass && s.Pass
		w, ok := weights[s.Dimension]
		if !ok {
			w = 1.0
		}
		w = math.Max(0, w)
		weightedSum += s.Value * w
		totalWeight += w
		if errs[i] != nil {
			msgs = append(msgs, fmt.Sprintf("%s: %v", s.Dimension, errs[i]))
		}
	}

	finalScore := 0.0
	if totalWeight > 0 {
		finalScore = weightedSum / totalWeight
	}
	pass := finalScore >= passThreshold-eps
	if unanimous {
		pass = allPass
	}

	eval := &Evaluation{
		Scores:     scores,
		Weights:    weights,
		FinalScore: finalScore,
		Pass:       pass,
		Feedback:   synthesizeFeedback(scores, finalScore),
		Duration:   time.Since(start),
	}
	if len(msgs) > 0 {
		return eval, fmt.Errorf("evaluation errors: %s", strings.Join(msgs, "; "))
	}
	return eval, nil
}

// EvaluateWith runs evaluation using only the specified dimensions.
func (c *Council) EvaluateWith(ctx context.Context, code, spec string, dims []Dimension) (*Evaluation, error) {
	sub := New()
	c.mu.RLock()
	sub.lensThreshold, sub.passThreshold, sub.unanimous = c.lensThreshold, c.passThreshold, c.unanimous
	for _, d := range dims {
		if fn, ok := c.evaluators[d]; ok {
			sub.evaluators[d] = fn
			sub.order = append(sub.order, d)
		}
		if th, ok := c.thresholds[d]; ok {
			sub.thresholds[d] = th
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

		// Needs improvement: exactly the dimensions that failed their threshold (until 29 Nov 2026,
		// those under 0.5 whatever the threshold).
		if !s.Pass {
			weaknesses = append(weaknesses, string(s.Dimension))
		} else if s.Value >= 0.8 {
			strengths = append(strengths, string(s.Dimension))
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
	if math.IsNaN(v) {
		return min
	}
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
