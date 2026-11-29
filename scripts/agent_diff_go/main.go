// The Go agent on the cases of scripts/agent_diff.py.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"math"
	"os"
	"regexp"
	"strconv"
	"strings"

	ag "github.com/jmartinmatias/uncode.it/implementations/go/level-5/agent"
)

type tool struct {
	Cost    int    `json:"cost"`
	Allowed bool   `json:"allowed"`
	Fails   string `json:"fails"`
}

type kase struct {
	MaxCost  int    `json:"maxCost"`
	MaxSteps int    `json:"maxSteps"`
	Tries    int    `json:"tries"`
	Tools    []tool `json:"tools"`
	Plan     []int  `json:"plan"`
}

type planner struct{ steps []ag.Step }

func (p planner) Plan(ctx context.Context, task string, m *ag.MemorySnapshot) (*ag.Plan, error) {
	return &ag.Plan{Steps: p.steps}, nil
}

// Replan answers a refusal by the guardrails with a plan around it (the first tool again), which
// the agent must not run; a tool that failed gets no new plan, as in the model.
func (p planner) Replan(ctx context.Context, task, failed string, err error, m *ag.MemorySnapshot) (*ag.Plan, error) {
	var refused *ag.SafetyError
	if errors.As(err, &refused) && len(p.steps) > 0 {
		return &ag.Plan{Steps: []ag.Step{{ID: "around", ToolName: p.steps[0].ToolName}}}, nil
	}
	return nil, nil
}

var failRe = regexp.MustCompile(`fail:(\d+)`)

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	out := []string{}
	for _, c := range cases {
		var calls []string
		seen := map[int]int{}
		var tools []ag.Tool
		var allowed []string
		for i, t := range c.Tools {
			i, t := i, t
			fn := &ag.ToolFunc{ToolName: fmt.Sprintf("t%d", i), Fn: func(ctx context.Context, in map[string]any) (any, error) {
				n := seen[i]
				seen[i] = n + 1
				calls = append(calls, strconv.Itoa(i))
				if n < len(t.Fails) && t.Fails[n] == '1' {
					return nil, fmt.Errorf("fail:%d", i)
				}
				return "ok", nil
			}}
			tools = append(tools, ag.CostedTool{Tool: fn, Price: float64(t.Cost)})
			if t.Allowed {
				allowed = append(allowed, fn.ToolName)
			}
		}
		var steps []ag.Step
		for k, t := range c.Plan {
			s := ag.Step{ID: fmt.Sprintf("s%d", k), ToolName: fmt.Sprintf("t%d", t)}
			if k > 0 {
				s.DependsOn = []string{fmt.Sprintf("s%d", k-1)}
			}
			steps = append(steps, s)
		}
		maxCost := float64(c.MaxCost)
		if maxCost == 0 {
			maxCost = 1e-9 // MaxCost 0 means no limit in Go; this one lets only free calls through
		}
		if len(allowed) == 0 {
			allowed = []string{"none"} // an empty allowlist means every tool in Go
		}
		a := ag.New(ag.Config{Name: "diff", Tools: tools, Planner: planner{steps},
			Safety: ag.SafetyConfig{MaxCost: maxCost, MaxSteps: c.MaxSteps, MaxRetries: c.Tries - 1, AllowedTools: allowed}})
		r, err := a.Run(context.Background(), "task")
		end := "ok"
		var refused *ag.SafetyError
		switch {
		case err == nil:
		case errors.As(err, &refused):
			if refused.Reason == "denied" {
				end = "denied:" + strings.TrimPrefix(refused.Tool, "t")
			} else {
				end = refused.Reason
			}
		case failRe.MatchString(err.Error()):
			end = "failed:" + failRe.FindStringSubmatch(err.Error())[1]
		default:
			end = "?" + err.Error()
		}
		spent := 0.0
		if r != nil {
			spent = r.Cost
		}
		out = append(out, fmt.Sprintf("%s | %d | %s", strings.Join(calls, ","), int(math.Round(spent)), end))
	}
	json.NewEncoder(os.Stdout).Encode(out)
}
