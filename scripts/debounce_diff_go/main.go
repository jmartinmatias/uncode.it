// The Go debounce on the cases of scripts/debounce_diff.py, on the real clock (see scripts/diff_clock_go).
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"strings"
	"sync"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/debounce"
	clock "github.com/jmartinmatias/uncode.it/scripts/diff_clock_go"
)

type kase struct {
	D       int      `json:"d"`
	Leading bool     `json:"leading"`
	Events  [][3]any `json:"events"`
}

func one(p *clock.Play, c kase) string {
	var mu sync.Mutex
	var fired []string
	f := debounce.Debounce(func(args ...any) {
		mu.Lock()
		defer mu.Unlock()
		fired = append(fired, fmt.Sprintf("%v@%d", args[0], p.Tick()))
	}, p.Ms(2*c.D-1), debounce.Options{Leading: c.Leading})
	last := 0
	for _, e := range c.Events {
		last = int(e[1].(float64))
		p.At(2 * last)
		switch e[0] {
		case "c":
			f.Call(e[2])
		case "x":
			f.Cancel()
		default:
			f.Flush()
		}
	}
	p.At(2*(last+c.D) + 1) // every timer has run out
	mu.Lock()
	defer mu.Unlock()
	if len(fired) == 0 {
		return "-"
	}
	return strings.Join(fired, " ")
}

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	if err := json.NewEncoder(os.Stdout).Encode(clock.All(cases, one)); err != nil {
		panic(err)
	}
}
