// The Go cache on the cases of scripts/cache_diff.py, on a clock the test sets (Options.Now).
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"strconv"
	"strings"
	"time"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/cache"
)

type kase struct {
	Cap int      `json:"cap"`
	Ops []string `json:"ops"`
}

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	start := time.Date(2026, 11, 29, 0, 0, 0, 0, time.UTC)
	clock := 0
	rows := make([][]string, len(cases))
	for i, c := range cases {
		ca := cache.New[int, int](cache.Options[int, int]{MaxSize: c.Cap, Now: func() time.Time { return start.Add(time.Duration(clock) * time.Millisecond) }})
		for _, op := range c.Ops {
			said := "-"
			if op == "c" {
				ca.Clear()
			} else {
				body, now, hasNow := strings.Cut(op[1:], "@")
				if hasNow {
					clock, _ = strconv.Atoi(now)
				}
				switch op[0] {
				case 's':
					k, rest, _ := strings.Cut(body, "=")
					v, ttl, hasTTL := strings.Cut(rest, "+")
					kn, _ := strconv.Atoi(k)
					vn, _ := strconv.Atoi(v)
					if hasTTL {
						tn, _ := strconv.Atoi(ttl)
						ca.Set(kn, vn, tn)
					} else {
						ca.Set(kn, vn)
					}
				case 'g':
					kn, _ := strconv.Atoi(body)
					if v, ok := ca.Get(kn); ok {
						said = fmt.Sprintf("v%d", v)
					} else {
						said = "miss"
					}
				case 'h':
					kn, _ := strconv.Atoi(body)
					said = map[bool]string{true: "yes", false: "no"}[ca.Has(kn)]
				case 'd':
					kn, _ := strconv.Atoi(body)
					said = map[bool]string{true: "yes", false: "no"}[ca.Delete(kn)]
				}
			}
			keys := ca.Keys() // most recent first
			parts := make([]string, len(keys))
			for j, k := range keys {
				parts[len(keys)-1-j] = strconv.Itoa(k)
			}
			line := strings.Join(parts, ",")
			if line == "" {
				line = "-"
			}
			rows[i] = append(rows[i], said+"/"+line)
		}
	}
	json.NewEncoder(os.Stdout).Encode(rows)
}
