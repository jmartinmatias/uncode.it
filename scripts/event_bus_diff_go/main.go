// The Go event bus on the cases of scripts/event_bus_diff.py.
package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strings"
	"sync"

	eb "github.com/jmartinmatias/uncode.it/implementations/go/level-4/event-bus"
)

type kase struct {
	Retries int      `json:"retries"`
	C       int      `json:"c"`
	Subs    []string `json:"subs"`
	Topics  []string `json:"topics"`
}

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	out := []string{}
	for _, c := range cases {
		fails := func(j, i int) int { return (7*j + 3*i + c.C) % 4 }
		bus := eb.New(eb.WithMaxRetries(c.Retries), eb.WithDeadLetter(true))
		var mu sync.Mutex
		tries := map[[2]int]int{}
		order := make([][]int, len(c.Subs))
		for j, s := range c.Subs {
			j := j
			h := func(e eb.Event) error {
				i := e.Payload.(int)
				mu.Lock()
				defer mu.Unlock()
				k := [2]int{j, i}
				if _, ok := tries[k]; !ok {
					order[j] = append(order[j], i)
				}
				tries[k]++
				if tries[k] <= fails(j, i) {
					return errors.New("not yet")
				}
				return nil
			}
			if strings.HasSuffix(s, "!") {
				bus.SubscribeOnce(strings.TrimSuffix(s, "!"), h)
			} else {
				bus.Subscribe(s, h)
			}
		}
		for i, t := range c.Topics {
			bus.Publish(t, i)
		}
		bus.Flush()
		parts := []string{}
		for j := range c.Subs {
			ds := []string{}
			for _, i := range order[j] {
				n := tries[[2]int{j, i}]
				mark := "x"
				if n > fails(j, i) {
					mark = "d"
				}
				ds = append(ds, fmt.Sprintf("%d:%s%d", i, mark, n))
			}
			parts = append(parts, fmt.Sprintf("%d=%s", j, strings.Join(ds, ",")))
		}
		out = append(out, strings.Join(parts, ";"))
	}
	json.NewEncoder(os.Stdout).Encode(out)
}
