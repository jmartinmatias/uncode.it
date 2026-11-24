// Check a gate log again, with the Go bricks. One line of JSON out. See verify/README.md.
package main

import (
	"encoding/json"
	"fmt"
	"os"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper"
)

func main() {
	if len(os.Args) != 3 {
		fmt.Println("usage: verify <log.json> <rules.json>")
		os.Exit(2)
	}
	out := map[string]any{"checker": "go", "ok": false, "records": 0, "head": "", "reason": ""}
	var stored struct {
		Log  []json.RawMessage `json:"log"`
		Head string            `json:"head"`
	}
	if data, err := os.ReadFile(os.Args[1]); err == nil && json.Unmarshal(data, &stored) == nil {
		out["records"], out["head"] = len(stored.Log), stored.Head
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
