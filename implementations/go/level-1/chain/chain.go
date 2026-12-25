// Package chain is a log you can only add to. Each link stores its entry, the seal of the link
// before it, and its own seal: the level 0 hash of those two. Change any past entry and its seal
// no longer matches (specs/level-1/chain/SPEC.md; proofs in proofs/lean/Uncode/Level1.lean).
package chain

import (
	"strings"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash"
)

// Link is one entry with the seal before it and its own seal.
type Link struct {
	Entry any
	Prev  string
	Seal  string
}

// Genesis is the Prev of the first link: 64 zeros.
var Genesis = strings.Repeat("0", 64)

// SealOf is the hash of the previous seal and the entry.
func SealOf(prev string, entry any) (string, error) {
	return hash.Hash([]any{prev, entry})
}

// Empty is the chain with no links.
func Empty() []Link { return []Link{} }

// Head is the seal of the last link, or Genesis for the empty chain. Keep it somewhere else:
// it is the only thing that shows a chain was cut short.
func Head(chain []Link) string {
	if len(chain) == 0 {
		return Genesis
	}
	return chain[len(chain)-1].Seal
}

// Append returns a new chain with one more link. The chain passed in is not changed.
func Append(chain []Link, entry any) ([]Link, error) {
	prev := Head(chain)
	seal, err := SealOf(prev, entry)
	if err != nil {
		return nil, err
	}
	out := make([]Link, len(chain), len(chain)+1)
	copy(out, chain)
	return append(out, Link{Entry: entry, Prev: prev, Seal: seal}), nil
}

// Build appends the entries one at a time, starting from the empty chain.
func Build(entries []any) ([]Link, error) {
	chain := Empty()
	for _, e := range entries {
		next, err := Append(chain, e)
		if err != nil {
			return nil, err
		}
		chain = next
	}
	return chain, nil
}

// Entries lists what was logged, oldest first.
func Entries(chain []Link) []any {
	out := make([]any, len(chain))
	for i, l := range chain {
		out[i] = l.Entry
	}
	return out
}

// FirstBroken is the position of the first link that does not check out, or -1 when every link does.
// known, when given, is how many links at the start the caller has checked already; they are not hashed
// again.
func FirstBroken(chain []Link, known ...int) int {
	prev, from := Genesis, 0
	if len(known) > 0 && known[0] > 0 {
		from = known[0]
		prev = chain[from-1].Seal
	}
	for i := from; i < len(chain); i++ {
		l := chain[i]
		seal, err := SealOf(l.Prev, l.Entry)
		if err != nil || l.Prev != prev || l.Seal != seal {
			return i
		}
		prev = l.Seal
	}
	return -1
}

// Verify is true when every link checks out.
func Verify(chain []Link) bool { return FirstBroken(chain) == -1 }
