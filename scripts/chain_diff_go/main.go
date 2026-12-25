// The Go chain on the cases of scripts/chain_diff.py, each a line `values ; entries ; edits ; harm`: the
// values as tokens, an edit as in proofs/lean/diff/ChainDiff.lean, which says what each letter does. The harm is
// a link with a part missing or a chain that is no list: Go's types hold neither, so it is not read here.
package main

import (
	"encoding/hex"
	"encoding/json"
	"fmt"
	"math"
	"os"
	"strconv"
	"strings"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
)

func must[T any](x T, err error) T {
	if err != nil {
		panic(err)
	}
	return x
}

// read takes one value off the front of the tokens.
func read(ts *[]string) any {
	tag, rest := (*ts)[0][0], (*ts)[0][1:]
	*ts = (*ts)[1:]
	switch tag {
	case 'n':
		return nil
	case 't':
		return true
	case 'f':
		return false
	case 'F':
		return func() {}
	case 'i':
		return must(strconv.ParseInt(rest, 10, 64))
	case 'd':
		return math.Float64frombits(must(strconv.ParseUint(rest, 16, 64)))
	case 's':
		return string(must(hex.DecodeString(rest)))
	}
	n := must(strconv.Atoi(rest))
	switch tag {
	case 'l':
		out := []any{}
		for range n {
			out = append(out, read(ts))
		}
		return out
	case 'o':
		out := map[string]any{}
		for range n {
			key := read(ts).(string)
			out[key] = read(ts)
		}
		return out
	}
	v := read(ts)
	for range n {
		v = []any{v}
	}
	return v
}

// other is another text in the place of the seal old: the seal of link j or, counting on past the last link,
// five texts more (`other` in ChainDiff.lean).
func other(c []chain.Link, old string, j int) string {
	cut := old[:max(0, len(old)-1)]
	switch j - len(c) {
	case 0:
		return chain.Genesis
	case 1:
		return ""
	case 2:
		return strings.ToUpper(old)
	case 3:
		return cut
	case 4:
		return cut + "x"
	}
	return c[j].Seal
}

func change(c []chain.Link, v []any, kind byte, i, j int) ([]chain.Link, error) {
	if kind == 'a' {
		return chain.Append(c, v[j])
	}
	if i >= len(c) {
		return c, nil
	}
	out := append([]chain.Link{}, c...)
	var err error
	switch kind {
	case 'e':
		out[i].Entry = v[j]
	case 'f':
		out[i].Entry = v[j]
		out[i].Seal, err = chain.SealOf(c[i].Prev, v[j])
	case 'r':
		out = c[:i]
		for _, e := range append([]any{v[j]}, chain.Entries(c[i+1:])...) {
			if out, err = chain.Append(out, e); err != nil {
				return nil, err
			}
		}
	case 'p':
		out[i].Prev = other(c, c[i].Prev, j)
		out[i].Seal, err = chain.SealOf(out[i].Prev, c[i].Entry)
	case 'q':
		out[i].Prev = other(c, c[i].Prev, j)
	case 's':
		out[i].Seal = other(c, c[i].Seal, j)
	case 'x':
		out = append(out[:i], c[min(i+j, len(c)):]...)
	case 'w':
		out[i], out[j] = c[j], c[i]
	default:
		out = append(append(out[:i], c[j]), c[i:]...)
	}
	return out, err
}

func short(s string) string { return s[:min(8, len(s))] }

func commas(xs []string) string {
	if len(xs) == 0 {
		return "-"
	}
	return strings.Join(xs, ",")
}

func shown(mark string, c []chain.Link) string {
	verdict, rebuilt := "broken", "none"
	if chain.Verify(c) {
		verdict = "valid"
	}
	if b, err := chain.Build(chain.Entries(c)); err == nil {
		rebuilt = chain.Head(b)
	}
	var prints, seals []string
	for _, e := range chain.Entries(c) {
		h, err := hash.Hash(e)
		if err != nil {
			h = "none"
		}
		prints = append(prints, short(h))
	}
	for _, l := range c {
		seals = append(seals, short(l.Prev)+"/"+short(l.Seal))
	}
	return fmt.Sprintf("%s%d %s %s %s %s %s", mark, chain.FirstBroken(c), verdict, chain.Head(c), rebuilt, commas(prints), commas(seals))
}

func one(line string) string {
	parts := strings.Split(line, ";")
	var v, xs []any
	for _, t := range strings.Split(parts[0], ",") {
		ts := strings.Fields(t)
		v = append(v, read(&ts))
	}
	for _, x := range strings.Fields(parts[1]) {
		xs = append(xs, v[must(strconv.Atoi(x))])
	}
	chains, marks := [][]chain.Link{must(chain.Build(xs))}, []string{""}
	for _, e := range strings.Fields(parts[2]) {
		var at, i, j int
		must(fmt.Sscanf(e[1:], "%d:%d:%d", &at, &i, &j))
		next, err := change(chains[at], v, e[0], i, j)
		mark := ""
		if err != nil {
			next, mark = chains[at], "!"
		}
		chains, marks = append(chains, next), append(marks, mark)
	}
	var out []string
	for k, c := range chains {
		out = append(out, shown(marks[k], c))
	}
	return strings.Join(out, " | ")
}

func main() {
	var lines, out []string
	if err := json.NewDecoder(os.Stdin).Decode(&lines); err != nil {
		panic(err)
	}
	for _, line := range lines {
		out = append(out, one(line))
	}
	if err := json.NewEncoder(os.Stdout).Encode(out); err != nil {
		panic(err)
	}
}
