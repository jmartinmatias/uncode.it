// The Go pipeline on the cases of scripts/pipeline_diff.py.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strconv"
	"strings"

	pl "github.com/jmartinmatias/uncode.it/implementations/go/level-3/pipeline"
)

type kase struct {
	Input  int      `json:"input"`
	Stages []string `json:"stages"`
}

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	out := []string{}
	for _, c := range cases {
		marks := []string{}
		p := pl.New()
		for i, w := range c.Stages {
			parts := strings.Split(w, ",")
			fails, _ := strconv.Atoi(parts[0])
			add, _ := strconv.Atoi(parts[1])
			retry, _ := strconv.Atoi(parts[2])
			i, count := i, 0
			opts := &pl.StageOptions{Retry: retry}
			if parts[3] == "v" {
				opts.Validate = func(any) error { return nil }
			} else {
				opts.Validate = func(any) error { return errors.New("invalid") }
			}
			if parts[4] == "r" {
				opts.Rollback = func(any, error) { marks = append(marks, fmt.Sprintf("u%d", i)) }
			}
			p = p.AddStage(fmt.Sprintf("s%d", i), func(ctx context.Context, x any) (any, error) {
				marks = append(marks, fmt.Sprintf("t%d", i))
				count++
				if count <= fails {
					return nil, errors.New("not yet")
				}
				return x.(int) + add, nil
			}, opts)
		}
		p.OnStageStart(func(name string, _ any) { marks = append(marks, "s"+name[1:]) })
		p.OnStageComplete(func(name string, _ any) { marks = append(marks, "d"+name[1:]) })
		v, err := p.Run(context.Background(), c.Input)
		said := fmt.Sprintf("ok%d", v)
		var pe *pl.PipelineError
		if errors.As(err, &pe) {
			said = fmt.Sprintf("err%s@%d", pe.Stage[1:], pe.Input)
		} else if err != nil {
			said = "err?"
		}
		out = append(out, said+"/"+strings.Join(marks, ","))
	}
	json.NewEncoder(os.Stdout).Encode(out)
}
