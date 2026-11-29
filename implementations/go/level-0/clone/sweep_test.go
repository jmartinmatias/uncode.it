// Added 29 Nov 2026 (Go mutation sweep, scripts/mutation_sweep_go.py): each test here fails under a
// one-token change to the code that the other tests let through.
package clone

import (
	"testing"
	"time"
)

func TestSweepTimePointerIsCopied(t *testing.T) {
	at := time.Date(2026, 11, 29, 10, 0, 0, 0, time.UTC)
	c := Clone(&at).(*time.Time)
	if c == &at || !c.Equal(at) {
		t.Fatalf("want a new pointer to the same time, got %v (same pointer %v)", c, c == &at)
	}
}

func TestSweepOtherPointerIsCopied(t *testing.T) {
	type box struct{ N int }
	b := &box{N: 7}
	c := Clone(b).(*box)
	if c == b || c.N != 7 {
		t.Fatalf("want a new pointer to an equal box, got %v (same pointer %v)", c, c == b)
	}
}
