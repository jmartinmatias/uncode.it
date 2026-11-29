// The Go store on the cases of scripts/store_diff.py.
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"strconv"

	store "github.com/jmartinmatias/uncode.it/implementations/go/level-3/store"
)

type kase struct {
	Cap  int      `json:"cap"`
	Init int      `json:"init"`
	Ops  []string `json:"ops"`
}

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	rows := make([][]string, len(cases))
	for i, c := range cases {
		s := store.New(c.Init, store.WithMaxHistory[int](c.Cap))
		told := 0
		s.Subscribe(func(int) { told++ })
		for _, op := range c.Ops {
			switch {
			case op[0] == 's':
				v, _ := strconv.Atoi(op[1:])
				s.Set(v)
			case op == "u":
				s.Undo()
			default:
				s.Redo()
			}
			rows[i] = append(rows[i], fmt.Sprintf("%d/%d", s.Get(), told))
		}
	}
	json.NewEncoder(os.Stdout).Encode(rows)
}
