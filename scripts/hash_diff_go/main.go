// Go level 0 hash on the tagged values of scripts/hash_diff.py.
package main

import (
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"math"
	"os"
	"strconv"
	"unicode/utf16"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash"
)

func text(raw json.RawMessage) string {
	var cps []int
	if err := json.Unmarshal(raw, &cps); err != nil {
		panic(err)
	}
	// The code points are read as JSON reads "\\u" escapes: a surrogate pair is one character and a
	// lone surrogate becomes U+FFFD, as Go's own JSON decoding does.
	units := []uint16{}
	for _, c := range cps {
		units = utf16.AppendRune(units, rune(c))
		if c >= 0xd800 && c <= 0xdfff {
			units[len(units)-1] = uint16(c)
		}
	}
	return string(utf16.Decode(units))
}

func native(raw json.RawMessage) any {
	var t []json.RawMessage
	if err := json.Unmarshal(raw, &t); err != nil {
		panic(err)
	}
	var tag string
	_ = json.Unmarshal(t[0], &tag)
	switch tag {
	case "n":
		return nil
	case "b":
		var b bool
		_ = json.Unmarshal(t[1], &b)
		return b
	case "f":
		var s string
		_ = json.Unmarshal(t[1], &s)
		bs, _ := hex.DecodeString(s)
		return math.Float64frombits(binary.BigEndian.Uint64(bs))
	case "i":
		var s string
		_ = json.Unmarshal(t[1], &s)
		n, err := strconv.ParseInt(s, 10, 64)
		if err != nil {
			panic(err)
		}
		return n
	case "s":
		return text(t[1])
	case "l":
		var items []json.RawMessage
		_ = json.Unmarshal(t[1], &items)
		out := []any{}
		for _, x := range items {
			out = append(out, native(x))
		}
		return out
	}
	var pairs [][]json.RawMessage
	_ = json.Unmarshal(t[1], &pairs)
	m := map[string]any{}
	for _, p := range pairs {
		m[text(p[0])] = native(p[1])
	}
	return m
}

func main() {
	var cases []json.RawMessage
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	out := []string{}
	for _, c := range cases {
		h, err := hash.Hash(native(c))
		if err != nil {
			h = "error"
		}
		out = append(out, h)
	}
	if err := json.NewEncoder(os.Stdout).Encode(out); err != nil {
		panic(err)
	}
}
