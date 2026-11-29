// The Go record brick on the cases of scripts/record_diff.py.
package main

import (
	"encoding/json"
	"os"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-2/record"
)

type tcase struct {
	Entries []any         `json:"entries"`
	Tamper  []any         `json:"tamper"`
	Queries [][]any       `json:"queries"`
	Add     record.Record `json:"add"`
}

func main() {
	var cases []tcase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	out := []map[string]any{}
	for _, c := range cases {
		log, err := chain.Build(c.Entries)
		if err != nil {
			panic(err)
		}
		if c.Tamper != nil {
			cp := append([]chain.Link{}, log...)
			cp[int(c.Tamper[0].(float64))].Entry = c.Tamper[1]
			log = cp
		}
		ck := record.Verify(log)
		by := []any{}
		for _, q := range c.Queries {
			rs := []any{}
			for _, r := range record.By(log, q[0].(string), q[1]) {
				rs = append(rs, r.Value())
			}
			by = append(by, rs)
		}
		var added any
		if whole, err := chain.Build(c.Entries); err != nil {
			panic(err)
		} else if next, err := record.Add(whole, c.Add); err != nil {
			added = err.Error()
		} else {
			added = chain.Head(next)
		}
		out = append(out, map[string]any{
			"add":     added,
			"check":   map[string]any{"ok": ck.Ok, "at": ck.At, "reason": ck.Reason},
			"receipt": record.ReceiptOf(log).Value(),
			"by":      by,
		})
	}
	if err := json.NewEncoder(os.Stdout).Encode(out); err != nil {
		panic(err)
	}
}
