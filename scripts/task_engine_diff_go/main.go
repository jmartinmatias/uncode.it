// The Go task engine on the cases of scripts/task_engine_diff.py.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strings"

	te "github.com/jmartinmatias/uncode.it/implementations/go/level-4/task-engine"
)

type kase struct {
	Retries int `json:"retries"`
	Steps   []struct {
		Deps  []int `json:"deps"`
		Fails int   `json:"fails"`
	} `json:"steps"`
}

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	out := []string{}
	for _, c := range cases {
		tries := []string{}
		succeeded := map[int]bool{}
		e := te.New(te.WithConcurrency(1), te.WithRetries(c.Retries))
		steps := []te.Step{}
		for i, s := range c.Steps {
			i, fails, count := i, s.Fails, 0
			deps := []string{}
			for _, d := range s.Deps {
				deps = append(deps, fmt.Sprintf("s%d", d))
			}
			steps = append(steps, te.Step{Name: fmt.Sprintf("s%d", i), DependsOn: deps,
				Fn: func(ctx context.Context, in map[string]any) (any, error) {
					tries = append(tries, fmt.Sprintf("t%d", i))
					count++
					if count <= fails {
						return nil, errors.New("not yet")
					}
					succeeded[i] = true
					return i, nil
				}})
		}
		if err := e.Define("w", steps); err != nil {
			out = append(out, "refused")
			continue
		}
		_, err := e.Run(context.Background(), "w", map[string]any{})
		ends := ""
		for i := range c.Steps {
			switch {
			case succeeded[i]:
				ends += "d"
			case contains(tries, fmt.Sprintf("t%d", i)):
				ends += "f"
			default:
				ends += "-"
			}
		}
		res := "ok"
		if err != nil {
			res = "failed"
		}
		out = append(out, strings.Join(tries, ",")+"|"+ends+"|"+res)
	}
	json.NewEncoder(os.Stdout).Encode(out)
}

func contains(xs []string, x string) bool {
	for _, y := range xs {
		if y == x {
			return true
		}
	}
	return false
}
