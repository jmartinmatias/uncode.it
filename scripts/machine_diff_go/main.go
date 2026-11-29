// The Go state machine and kept machine on the cases of scripts/machine_diff.py (the table is written out there).
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
	statemachine "github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper"
	keptmachine "github.com/jmartinmatias/uncode.it/implementations/go/level-5/kept-machine"
)

type ctx struct{ N int }

func plainConfig() statemachine.Config[string, string, ctx] {
	put := func(f func(int) int) func(*ctx) { return func(c *ctx) { c.N = f(c.N) % 1000 } }
	type tr = statemachine.Transition[string, string, ctx]
	return statemachine.Config[string, string, ctx]{
		Initial: "idle",
		Context: ctx{N: 1},
		States: map[string]statemachine.StateConfig[string, string, ctx]{
			"idle": {Entry: put(func(n int) int { return n + 2 }), Exit: put(func(n int) int { return n * 2 }), On: map[string]tr{
				"START": {Target: "busy", Guard: func(c ctx) bool { return c.N%3 != 0 }, Action: put(func(n int) int { return n + 3 })},
				"PING":  {Target: "idle", Action: put(func(n int) int { return n + 1 })}}},
			"busy": {Entry: put(func(n int) int { return n + 5 }), Exit: put(func(n int) int { return n * 3 }), On: map[string]tr{
				"STEP":   {Target: "busy", Guard: func(c ctx) bool { return c.N < 500 }, Action: put(func(n int) int { return n + 7 })},
				"FINISH": {Target: "done", Guard: func(c ctx) bool { return c.N%2 == 0 }, Action: put(func(n int) int { return n + 1 })},
				"CANCEL": {Target: "idle"}}},
			"done": {Entry: put(func(n int) int { return n + 11 })},
		},
	}
}

// keptConfig is the same table over the kept machine's context, a map whose numbers are float64.
func keptConfig() keptmachine.Config {
	n := func(c keptmachine.Context) int { v, _ := c["n"].(float64); return int(v) }
	put := func(f func(int) int) func(*keptmachine.Context) {
		return func(c *keptmachine.Context) { (*c)["n"] = float64(f(n(*c)) % 1000) }
	}
	type tr = statemachine.Transition[string, string, keptmachine.Context]
	return keptmachine.Config{
		Initial: "idle",
		Context: keptmachine.Context{"n": 1.0},
		States: map[string]statemachine.StateConfig[string, string, keptmachine.Context]{
			"idle": {Entry: put(func(n int) int { return n + 2 }), Exit: put(func(n int) int { return n * 2 }), On: map[string]tr{
				"START": {Target: "busy", Guard: func(c keptmachine.Context) bool { return n(c)%3 != 0 }, Action: put(func(n int) int { return n + 3 })},
				"PING":  {Target: "idle", Action: put(func(n int) int { return n + 1 })}}},
			"busy": {Entry: put(func(n int) int { return n + 5 }), Exit: put(func(n int) int { return n * 3 }), On: map[string]tr{
				"STEP":   {Target: "busy", Guard: func(c keptmachine.Context) bool { return n(c) < 500 }, Action: put(func(n int) int { return n + 7 })},
				"FINISH": {Target: "done", Guard: func(c keptmachine.Context) bool { return n(c)%2 == 0 }, Action: put(func(n int) int { return n + 1 })},
				"CANCEL": {Target: "idle"}}},
			"done": {Entry: put(func(n int) int { return n + 11 })},
		},
	}
}

func main() {
	var in struct {
		Work  string     `json:"work"`
		Cases [][]string `json:"cases"`
	}
	if err := json.NewDecoder(os.Stdin).Decode(&in); err != nil {
		panic(err)
	}
	out := struct {
		Plain [][]string `json:"plain"`
		Kept  [][]string `json:"kept"`
	}{}
	rules := gate.Rules{"free": {}}
	for i, c := range in.Cases {
		m := statemachine.New(plainConfig())
		answers := []string{}
		for _, e := range c {
			_, err := m.Send(e)
			yes := "y"
			if err != nil {
				yes = "n"
			}
			answers = append(answers, fmt.Sprintf("%s:%s:%d", yes, m.State(), m.Context().N))
		}
		out.Plain = append(out.Plain, answers)
		path := filepath.Join(in.Work, fmt.Sprintf("go-%d.json", i))
		if err := keeper.Init(path); err != nil {
			panic(err)
		}
		answers = []string{}
		for _, e := range c {
			k, err := keptmachine.New(path, rules, "agent:a", "m", keptConfig(), "free") // read again, as after a restart
			if err != nil {
				panic(err)
			}
			_, accepted, _, err := k.Send(e, nil, "")
			if err != nil {
				panic(err)
			}
			state, _ := k.State()
			context, _ := k.Context()
			v, _ := context["n"].(float64)
			yes := "y"
			if !accepted {
				yes = "n"
			}
			events, _ := k.Events()
			answers = append(answers, fmt.Sprintf("%s:%s:%d:%d", yes, state, int(v), len(events)))
		}
		out.Kept = append(out.Kept, answers)
	}
	json.NewEncoder(os.Stdout).Encode(out)
}
