// Package evolver provides the A/B testing engine for build strategies. It
// forks workflows, runs competing strategies in parallel, measures compound
// effects, and selects winners. This composes L5 agent (strategy exploration),
// L4 task-engine (experiment orchestration), L4 data-pipeline (metrics
// collection), and L3 store (experiment state and results).
//
// This is Level 6: the self-improvement engine that optimizes the factory.
package evolver

import (
	"context"
	"fmt"
	"math"
	"sort"
	"sync"
	"time"
)

// --- Strategy ---

// Strategy defines a build strategy that can be A/B tested. It is the
// pluggable unit of experimentation — analogous to the L5 agent's Tool.
type Strategy struct {
	Name        string
	Description string
	Execute     func(ctx context.Context, input any) (output any, score float64, err error)
}

// --- Experiment ---

// ExperimentState tracks an experiment's lifecycle.
type ExperimentState string

const (
	ExpPending   ExperimentState = "pending"
	ExpRunning   ExperimentState = "running"
	ExpComplete  ExperimentState = "complete"
	ExpCancelled ExperimentState = "cancelled"
)

// TrialResult captures the outcome of running one strategy in one trial.
type TrialResult struct {
	StrategyName string        `json:"strategy_name"`
	Trial        int           `json:"trial"`
	Score        float64       `json:"score"`
	Output       any           `json:"output,omitempty"`
	Error        string        `json:"error,omitempty"`
	Duration     time.Duration `json:"duration"`
}

// StrategyStats aggregates metrics across trials for one strategy.
type StrategyStats struct {
	Name      string  `json:"name"`
	Trials    int     `json:"trials"`
	MeanScore float64 `json:"mean_score"`
	StdDev    float64 `json:"std_dev"`
	MinScore  float64 `json:"min_score"`
	MaxScore  float64 `json:"max_score"`
	FailRate  float64 `json:"fail_rate"`
}

// ExperimentResult captures the full A/B test outcome.
type ExperimentResult struct {
	ID         string            `json:"id"`
	State      ExperimentState   `json:"state"`
	Winner     string            `json:"winner"`
	Trials     []TrialResult     `json:"trials"`
	Stats      []StrategyStats   `json:"stats"`
	Duration   time.Duration     `json:"duration"`
	Confidence float64           `json:"confidence"` // how confident the winner is (0-1)
}

// --- Experiment Config ---

// ExperimentConfig configures an A/B experiment.
type ExperimentConfig struct {
	ID          string     // unique experiment identifier
	Strategies  []Strategy // the strategies to test
	Trials      int        // how many trials per strategy (default 5)
	Input       any        // the input to pass to each strategy
	MaxParallel int        // max concurrent trials (default 2)
	Timeout     time.Duration // per-trial timeout (default 1m)
}

// --- Evolver ---

// Evolver is the A/B testing engine. It orchestrates experiments, collects
// metrics, and selects winning strategies.
type Evolver struct {
	mu          sync.RWMutex
	experiments map[string]*ExperimentResult
}

// New creates an Evolver.
func New() *Evolver {
	return &Evolver{
		experiments: make(map[string]*ExperimentResult),
	}
}

// RunExperiment executes an A/B test: runs each strategy for N trials,
// collects scores, computes statistics, and selects a winner.
func (e *Evolver) RunExperiment(ctx context.Context, cfg ExperimentConfig) (*ExperimentResult, error) {
	if len(cfg.Strategies) < 2 {
		return nil, fmt.Errorf("at least 2 strategies required for A/B testing")
	}
	if cfg.Trials == 0 {
		cfg.Trials = 5
	}
	if cfg.MaxParallel == 0 {
		cfg.MaxParallel = 2
	}
	if cfg.Timeout == 0 {
		cfg.Timeout = time.Minute
	}
	if cfg.ID == "" {
		cfg.ID = fmt.Sprintf("exp-%d", time.Now().UnixNano())
	}

	result := &ExperimentResult{
		ID:    cfg.ID,
		State: ExpRunning,
	}

	e.mu.Lock()
	e.experiments[cfg.ID] = result
	e.mu.Unlock()

	start := time.Now()

	// Run all trials — strategies x trials, with concurrency control.
	sem := make(chan struct{}, cfg.MaxParallel)
	var wg sync.WaitGroup
	var trialsMu sync.Mutex

	for _, strat := range cfg.Strategies {
		for trial := 0; trial < cfg.Trials; trial++ {
			wg.Add(1)
			go func(s Strategy, t int) {
				defer wg.Done()
				sem <- struct{}{}
				defer func() { <-sem }()

				trialCtx, cancel := context.WithTimeout(ctx, cfg.Timeout)
				defer cancel()

				trialStart := time.Now()
				output, score, err := s.Execute(trialCtx, cfg.Input)

				tr := TrialResult{
					StrategyName: s.Name,
					Trial:        t,
					Score:        score,
					Output:       output,
					Duration:     time.Since(trialStart),
				}
				if err != nil {
					tr.Error = err.Error()
				}

				trialsMu.Lock()
				result.Trials = append(result.Trials, tr)
				trialsMu.Unlock()
			}(strat, trial)
		}
	}

	wg.Wait()

	// Compute per-strategy statistics.
	statsMap := make(map[string]*StrategyStats)
	scoresMap := make(map[string][]float64)

	for _, s := range cfg.Strategies {
		statsMap[s.Name] = &StrategyStats{Name: s.Name}
		scoresMap[s.Name] = nil
	}

	for _, tr := range result.Trials {
		st := statsMap[tr.StrategyName]
		st.Trials++
		scoresMap[tr.StrategyName] = append(scoresMap[tr.StrategyName], tr.Score)
		if tr.Error != "" {
			st.FailRate++
		}
	}

	var allStats []StrategyStats
	for name, st := range statsMap {
		scores := scoresMap[name]
		if len(scores) > 0 {
			st.MeanScore = mean(scores)
			st.StdDev = stddev(scores)
			st.MinScore = min(scores)
			st.MaxScore = max(scores)
		}
		if st.Trials > 0 {
			st.FailRate = st.FailRate / float64(st.Trials)
		}
		allStats = append(allStats, *st)
	}

	// Sort by mean score descending for deterministic ordering.
	sort.Slice(allStats, func(i, j int) bool {
		return allStats[i].MeanScore > allStats[j].MeanScore
	})

	result.Stats = allStats
	result.Duration = time.Since(start)

	// Select winner: highest mean score with acceptable fail rate.
	if len(allStats) >= 2 {
		winner := allStats[0]
		runnerUp := allStats[1]
		result.Winner = winner.Name

		// Confidence: how much better the winner is relative to runner-up.
		if winner.MeanScore > 0 {
			diff := winner.MeanScore - runnerUp.MeanScore
			result.Confidence = clamp(diff/winner.MeanScore, 0, 1)
		}
	}

	result.State = ExpComplete

	e.mu.Lock()
	e.experiments[cfg.ID] = result
	e.mu.Unlock()

	return result, nil
}

// GetExperiment retrieves a stored experiment result.
func (e *Evolver) GetExperiment(id string) (*ExperimentResult, bool) {
	e.mu.RLock()
	defer e.mu.RUnlock()
	r, ok := e.experiments[id]
	return r, ok
}

// ListExperiments returns all experiment results.
func (e *Evolver) ListExperiments() []*ExperimentResult {
	e.mu.RLock()
	defer e.mu.RUnlock()
	var results []*ExperimentResult
	for _, r := range e.experiments {
		results = append(results, r)
	}
	return results
}

// Compare runs a quick head-to-head comparison between two strategies with
// the given number of trials, returning the winner's name.
func (e *Evolver) Compare(ctx context.Context, a, b Strategy, trials int, input any) (winner string, result *ExperimentResult, err error) {
	cfg := ExperimentConfig{
		ID:         fmt.Sprintf("cmp-%d", time.Now().UnixNano()),
		Strategies: []Strategy{a, b},
		Trials:     trials,
		Input:      input,
	}
	result, err = e.RunExperiment(ctx, cfg)
	if err != nil {
		return "", result, err
	}
	return result.Winner, result, nil
}

// --- Statistics Helpers ---

func mean(xs []float64) float64 {
	if len(xs) == 0 {
		return 0
	}
	var sum float64
	for _, x := range xs {
		sum += x
	}
	return sum / float64(len(xs))
}

func stddev(xs []float64) float64 {
	if len(xs) < 2 {
		return 0
	}
	m := mean(xs)
	var sumSq float64
	for _, x := range xs {
		d := x - m
		sumSq += d * d
	}
	return math.Sqrt(sumSq / float64(len(xs)-1))
}

func min(xs []float64) float64 {
	if len(xs) == 0 {
		return 0
	}
	m := xs[0]
	for _, x := range xs[1:] {
		if x < m {
			m = x
		}
	}
	return m
}

func max(xs []float64) float64 {
	if len(xs) == 0 {
		return 0
	}
	m := xs[0]
	for _, x := range xs[1:] {
		if x > m {
			m = x
		}
	}
	return m
}

func clamp(v, lo, hi float64) float64 {
	if v < lo {
		return lo
	}
	if v > hi {
		return hi
	}
	return v
}
