// Check a gate log again, with the Go bricks. One line of JSON out. See verify/README.md.
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"strconv"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper"
)

func main() {
	if len(os.Args) != 3 {
		fmt.Println("usage: verify <log.json> <rules.json>")
		os.Exit(2)
	}
	out := map[string]any{"checker": "go", "ok": false, "records": 0, "head": "", "reason": ""}
	// A log may be in several files (7 Dec 2026): the file given is the newest, its records are
	// under "rolled", its first record says how many records the older files hold, and the older
	// files stand beside it as <log>.1, <log>.2 and so on. The keeper's Audit reads them all and
	// computes every carry record again from the file before it.
	var stored struct {
		Log    []json.RawMessage `json:"log"`
		Rolled []struct {
			Entry struct {
				Detail struct {
					Kind    string      `json:"kind"`
					File    json.Number `json:"file"`
					Records json.Number `json:"records"`
				} `json:"detail"`
			} `json:"entry"`
		} `json:"rolled"`
		Head string `json:"head"`
	}
	if data, err := os.ReadFile(os.Args[1]); err == nil && json.Unmarshal(data, &stored) == nil {
		out["records"], out["head"] = len(stored.Log), stored.Head
		if stored.Log == nil && len(stored.Rolled) > 0 {
			carry := stored.Rolled[0].Entry.Detail
			out["records"] = len(stored.Rolled)
			if carry.Kind == "carry" {
				before, _ := strconv.Atoi(string(carry.Records)) // a count written 8.0 is no count: the keeper refuses the log
				file, _ := strconv.Atoi(string(carry.File))
				out["records"], out["files"] = len(stored.Rolled)+before, file+1
			}
		}
	}
	rules, err := keeper.ReadRules(os.Args[2])
	if err != nil {
		out["reason"] = "could not check: " + err.Error()
	} else {
		v := keeper.Audit(os.Args[1], rules)
		out["ok"], out["reason"] = v.Ok, v.Reason
		if !v.Ok {
			out["at"] = v.At
		}
	}
	line, _ := json.Marshal(out)
	fmt.Println(string(line))
	if out["ok"] != true {
		os.Exit(1)
	}
}
