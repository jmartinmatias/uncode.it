// Go level 0 valid-text on the cases of scripts/valid_text_diff.py: texts read from JSON text
// (Go's reader has repaired them before this code sees them) and byte texts given in hex.
// One line for each: valid, the code points of the repair, its UTF-8 bytes.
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

func main() {
	var in struct {
		Texts []string `json:"texts"`
		Bytes []string `json:"bytes"`
	}
	if err := json.NewDecoder(os.Stdin).Decode(&in); err != nil {
		panic(err)
	}
	out := map[string][]string{"texts": {}, "bytes": {}}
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
