// The Go state machine and kept machine on the cases of scripts/machine_diff.py (the table is written out there).
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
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

// rolled runs the kept machine on logs that roll over (a case with a limit). Before every second
// event another writer adds a finished request (three records), and the machine is made again
// from the files, as after a restart. Every third event is sent under a key, and sent twice. A
// row ends with "|ok/<roll-overs>" when the log checks out and the carry record of the newest
// file counts the steps of the machine rightly and names a last step that is done in the file it
// names, with no step in a file after that one but the newest; "|BAD/..." otherwise.
func rolled(work string, cases [][]string, limits []int) [][]string {
	rules := gate.Rules{"free": {}}
	must := func(err error) {
		if err != nil {
			panic(err)
		}
	}
	out := [][]string{}
	for i, c := range cases {
		path := filepath.Join(work, fmt.Sprintf("go-roll-%d.json", i))
		must(keeper.Init(path, limits[i]))
		answers := []string{}
		steps := 0
		for j, e := range c {
			if j%2 == 1 {
				id, err := keeper.Request(path, rules, "agent:b", "note", "free", nil)
				must(err)
				_, err = keeper.Act(path, rules, id, func(gate.RequestInfo) (any, error) { return nil, nil })
				must(err)
			}
			k, err := keptmachine.New(path, rules, "agent:a", "m", keptConfig(), "free")
			must(err)
			key := ""
			if j%3 == 0 {
				key = fmt.Sprintf("e%d", j)
			}
			_, accepted, _, err := k.Send(e, nil, key)
			must(err)
			if key != "" { // the same event again under its key: not sent twice
				_, _, _, err = k.Send(e, nil, key)
				must(err)
			}
			state, err := k.State()
			must(err)
			context, err := k.Context()
			must(err)
			events, err := k.Events()
			must(err)
			v, _ := context["n"].(float64)
			yes := "y"
			if !accepted {
				yes = "n"
			}
			steps = len(events)
			answers = append(answers, fmt.Sprintf("%s:%s:%d:%d", yes, state, int(v), steps))
		}
		good := "BAD"
		if keeper.Audit(path, rules).Ok && carryHolds(path, rules, steps) {
			good = "ok"
		}
		files := 1
		if parts, err := keeper.Parts(path); err == nil {
			files = len(parts)
		}
		out = append(out, append(answers, fmt.Sprintf("|%s/%d", good, files-1)))
	}
	return out
}

// carryHolds: see rolled.
func carryHolds(path string, rules gate.Rules, steps int) bool {
	parts, err := keeper.Parts(path)
	if err != nil {
		return false
	}
	done := func(log []chain.Link) map[string]bool {
		ids := map[string]bool{}
		rows, _ := gate.Requests(rules, log)
		for _, q := range rows {
			if d, isMap := q.Data.(map[string]any); isMap && q.Who == "agent:a" && q.Status == gate.Done && d["machine"] == "m" {
				ids[q.ID] = true
			}
		}
		return ids
	}
	newest := parts[len(parts)-1]
	var m map[string]any
	if carry := gate.Carried(newest); carry != nil {
		machines, _ := carry["machines"].(map[string]any)
		by, _ := machines["agent:a"].(map[string]any)
		m, _ = by["m"].(map[string]any)
	}
	from := 0
	if m != nil {
		count, _ := m["steps"].(float64)
		file, _ := m["file"].(float64)
		last, _ := m["last"].(string)
		if int(file) < 1 || int(file) > len(parts)-1 || int(count)+len(done(newest)) != steps || !done(parts[int(file)-1])[last] {
			return false
		}
		from = int(file)
	} else if len(done(newest)) != steps {
		return false
	}
	for _, log := range parts[from : len(parts)-1] {
		if len(done(log)) > 0 {
			return false
		}
	}
	return true
}

func main() {
	var in struct {
		Work   string     `json:"work"`
		Cases  [][]string `json:"cases"`
		Limits []int      `json:"limits"`
	}
	if err := json.NewDecoder(os.Stdin).Decode(&in); err != nil {
		panic(err)
	}
	if in.Limits != nil {
		json.NewEncoder(os.Stdout).Encode(rolled(in.Work, in.Cases, in.Limits))
		return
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
