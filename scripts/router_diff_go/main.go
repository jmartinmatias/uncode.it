// The Go router on the cases of scripts/router_diff.py.
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"regexp"
	"sort"
	"strings"

	rt "github.com/jmartinmatias/uncode.it/implementations/go/level-3/router"
)

type kase struct {
	Input    string            `json:"input"`
	Fallback *int              `json:"fallback"`
	Routes   []json.RawMessage `json:"routes"`
}

var digitsRe = regexp.MustCompile(`^[0-9]+$`)

func digits(v string) bool { return digitsRe.MatchString(v) }

func handler(h int) rt.HandlerFunc[string, int] {
	return func(string, rt.Params) (int, error) { return h, nil }
}

func checks(ds []string) map[string]func(string) bool {
	m := map[string]func(string) bool{}
	for _, d := range ds {
		m[d] = digits
	}
	return m
}

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	out := []string{}
	for _, c := range cases {
		r := rt.NewStringRouter[int]()
		for _, raw := range c.Routes {
			var parts []json.RawMessage
			json.Unmarshal(raw, &parts)
			var kind string
			json.Unmarshal(parts[0], &kind)
			if kind == "p" {
				var h int
				var pattern string
				var ds []string
				json.Unmarshal(parts[1], &h)
				json.Unmarshal(parts[2], &pattern)
				json.Unmarshal(parts[3], &ds)
				r = r.PathWith(pattern, handler(h), checks(ds))
				continue
			}
			var prefix string
			var fb *int
			var subs [][]json.RawMessage
			json.Unmarshal(parts[1], &prefix)
			json.Unmarshal(parts[2], &fb)
			json.Unmarshal(parts[3], &subs)
			sub := rt.NewStringRouter[int]()
			for _, s := range subs {
				var h int
				var pattern string
				var ds []string
				json.Unmarshal(s[0], &h)
				json.Unmarshal(s[1], &pattern)
				json.Unmarshal(s[2], &ds)
				sub = sub.PathWith(pattern, handler(h), checks(ds))
			}
			if fb != nil {
				sub = sub.Fallback(handler(*fb))
			}
			r = r.Mount(prefix, sub)
		}
		if c.Fallback != nil {
			r = r.Fallback(handler(*c.Fallback))
		}
		m, ok := r.Match(c.Input)
		if !ok {
			out = append(out, "none")
			continue
		}
		h, _ := m.Handler(c.Input, nil)
		keys := []string{}
		for k := range m.Params {
			keys = append(keys, k)
		}
		sort.Strings(keys)
		kv := []string{}
		for _, k := range keys {
			kv = append(kv, k+"="+m.Params[k])
		}
		out = append(out, fmt.Sprintf("h%d %s", h, strings.Join(kv, ",")))
	}
	json.NewEncoder(os.Stdout).Encode(out)
}
