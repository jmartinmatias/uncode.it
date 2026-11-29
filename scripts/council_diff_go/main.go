// The Go council on the cases of scripts/council_diff.py.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"math"
	"os"
	"strconv"
	"strings"
	"sync/atomic"

	co "github.com/jmartinmatias/uncode.it/implementations/go/level-6/council"
)

type member struct {
	Raw       string `json:"raw"`
	Weight    int    `json:"weight"`
	Threshold int    `json:"threshold"`
}

type kase struct {
	Threshold int      `json:"threshold"`
	Unanimous bool     `json:"unanimous"`
	Members   []member `json:"members"`
}

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	out := []string{}
	for _, c := range cases {
		calls := make([]int64, len(c.Members))
		cn := co.New()
		cn.SetPassThreshold(float64(c.Threshold) / 100)
		cn.SetUnanimous(c.Unanimous)
		den := 0
		for i, m := range c.Members {
			i, m := i, m
			d := co.Dimension(fmt.Sprintf("m%d", i))
			cn.Register(d, func(ctx context.Context, code, spec string) (float64, string, error) {
				atomic.AddInt64(&calls[i], 1)
				if m.Raw == "e" {
					return 0, "", errors.New("evaluator down")
				}
				if m.Raw == "n" {
					return math.NaN(), "", nil
				}
				v, _ := strconv.Atoi(m.Raw)
				return float64(v) / 100, "", nil
			})
			cn.SetWeight(d, float64(m.Weight))
			cn.SetThreshold(d, float64(m.Threshold)/100)
			den += m.Weight
		}
		ev, _ := cn.Evaluate(context.Background(), "code", "spec")
		var failing []string
		for i, s := range ev.Scores {
			if !s.Pass {
				failing = append(failing, strconv.Itoa(i))
			}
		}
		line := fmt.Sprintf("%t %d %d | %s", ev.Pass, int(math.Round(ev.FinalScore*float64(den)*100)), den, strings.Join(failing, ","))
		for _, n := range calls {
			if n != 1 {
				line += fmt.Sprintf(" !calls=%v", calls)
				break
			}
		}
		out = append(out, line)
	}
	json.NewEncoder(os.Stdout).Encode(out)
}
