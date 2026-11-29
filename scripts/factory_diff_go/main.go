// The Go factory on the cases of scripts/factory_diff.py.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strconv"
	"strings"
	"sync"

	fa "github.com/jmartinmatias/uncode.it/implementations/go/level-6/factory"
)

type kase struct {
	Retries   int        `json:"retries"`
	Threshold int        `json:"threshold"`
	Levels    [][]int    `json:"levels"`
	Tries     [][]string `json:"tries"`
	Ops       []string   `json:"ops"`
}

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	ctx := context.Background()
	out := []string{}
	for _, c := range cases {
		n := len(c.Tries)
		var mu sync.Mutex
		calls := make([]int, n)
		levelOf := map[int]int{}
		levels := map[int][]string{}
		for i, g := range c.Levels {
			for _, p := range g {
				levelOf[p] = i
				levels[i] = append(levels[i], fmt.Sprintf("p%d", p))
			}
		}
		builder := fa.BuilderFunc(func(ctx context.Context, t fa.BuildTarget) (string, error) {
			p, _ := strconv.Atoi(t.Primitive[1:])
			mu.Lock()
			k := calls[p]
			calls[p]++
			mu.Unlock()
			if k < len(c.Tries[p]) && c.Tries[p][k] == "e" {
				return "", errors.New("build failed")
			}
			if k < len(c.Tries[p]) {
				return c.Tries[p][k], nil
			}
			return "0", nil
		})
		evaluator := fa.EvaluatorFunc(func(ctx context.Context, t fa.BuildTarget, code string) (float64, string, error) {
			s, _ := strconv.Atoi(code)
			return float64(s) / 100, "", nil
		})
		retries := c.Retries
		if retries == 0 {
			retries = -1 // MaxRetries 0 is the default (3); below 0 is no retry
		}
		f := fa.New(fa.Config{Builder: builder, Evaluator: evaluator, MaxRetries: retries, PassScore: float64(c.Threshold) / 100})
		for _, op := range c.Ops {
			if op == "all" {
				_, _ = f.BuildAll(ctx, "x", levels)
			} else {
				p, _ := strconv.Atoi(op[1:])
				_, _ = f.Build(ctx, "x", levelOf[p], fmt.Sprintf("p%d", p))
			}
		}
		var said []string
		for p := 0; p < n; p++ {
			r, ok := f.Result("x", levelOf[p], fmt.Sprintf("p%d", p))
			state, attempts := "pending", 0
			if ok {
				attempts = r.Attempts
				if r.State == fa.BuildLocked {
					state = "locked"
				} else {
					state = "failed"
				}
			}
			said = append(said, fmt.Sprintf("%s:%d:%d", state, attempts, calls[p]))
		}
		out = append(out, strings.Join(said, " "))
	}
	json.NewEncoder(os.Stdout).Encode(out)
}
