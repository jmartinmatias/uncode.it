// Go level 1 signature verify on the cases of scripts/signature_diff.py.
package main

import (
	"encoding/json"
	"os"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/signature"
)

func main() {
	var cases []struct {
		Value any    `json:"value"`
		Sig   string `json:"sig"`
		Pub   string `json:"pub"`
	}
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	out := []bool{}
	for _, c := range cases {
		out = append(out, signature.Verify(c.Value, c.Sig, c.Pub))
	}
	if err := json.NewEncoder(os.Stdout).Encode(out); err != nil {
		panic(err)
	}
}
