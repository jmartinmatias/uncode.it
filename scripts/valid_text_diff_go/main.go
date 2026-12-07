// Go level 0 valid-text on the cases of scripts/valid_text_diff.py: texts read from JSON text
// (Go's reader has repaired them before this code sees them) and byte texts given in hex.
// One line for each: valid, the code points of the repair, its UTF-8 bytes. The values are built
// here from five numbers (see proofs/lean/diff/ValidTextDiff.lean), with "\xff" for the text that
// is not valid; one line for each: too deep, ValidValue.
package main

import (
	"encoding/hex"
	"encoding/json"
	"os"
	"strconv"
	"strings"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/validtext"
)

func row(s string) string {
	r := validtext.Repaired(s)
	points := []string{}
	for _, c := range r {
		points = append(points, strconv.Itoa(int(c)))
	}
	raw := []string{}
	for _, b := range []byte(r) {
		raw = append(raw, strconv.Itoa(int(b)))
	}
	ok := "0"
	if validtext.Valid(s) {
		ok = "1"
	}
	return ok + " | " + strings.Join(points, " ") + " | " + strings.Join(raw, " ")
}

func built(c []int) any {
	const bad = "\xff"
	var v any
	switch c[3] {
	case 0:
		v = "a"
	case 1:
		v = bad
	case 2:
		v = 1.5
	case 3:
		v = []any{}
	default:
		v = map[string]any{"k" + bad: nil}
	}
	for i := c[1]; i > 0; i-- {
		if c[2] == 1 || (c[2] == 2 && (i-1)%2 == 1) {
			v = map[string]any{"k": v}
		} else {
			v = []any{v}
		}
	}
	switch c[4] {
	case 0:
		return v
	case 1:
		return []any{bad, v}
	case 2:
		return []any{v, bad}
	}
	return []any{"a", v}
}

func bit(b bool) string {
	if b {
		return "1"
	}
	return "0"
}

func main() {
	var in struct {
		Texts  []string `json:"texts"`
		Bytes  []string `json:"bytes"`
		Values [][]int  `json:"values"`
	}
	if err := json.NewDecoder(os.Stdin).Decode(&in); err != nil {
		panic(err)
	}
	out := map[string][]string{"texts": {}, "bytes": {}, "values": {}}
	for _, c := range in.Values {
		v := built(c)
		out["values"] = append(out["values"], bit(validtext.TooDeep(v, c[0]))+" "+bit(validtext.ValidValueWithin(v, c[0])))
	}
	for _, t := range in.Texts {
		out["texts"] = append(out["texts"], row(t))
	}
	for _, h := range in.Bytes {
		b, err := hex.DecodeString(h)
		if err != nil {
			panic(err)
		}
		out["bytes"] = append(out["bytes"], row(string(b)))
	}
	if err := json.NewEncoder(os.Stdout).Encode(out); err != nil {
		panic(err)
	}
}
