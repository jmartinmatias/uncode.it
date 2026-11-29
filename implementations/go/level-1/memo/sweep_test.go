// Added 29 Nov 2026 (Go mutation sweep, scripts/mutation_sweep_go.py): each test here fails under a
// one-token change to the code that the other tests let through.
package memo

import (
	"fmt"
	"testing"
)

func TestSweepMemoKeyEvictsTheOldest(t *testing.T) {
	calls := 0
	m := MemoKey(func(n int) int { calls++; return n * 2 }, func(n int) string { return fmt.Sprint(n) }, 1)
	m.Call(1)
	m.Call(2) // 1 is pushed out
	m.Call(1)
	if calls != 3 || len(m.Cache()) != 1 {
		t.Fatalf("size 1: 3 calls and 1 entry, got %d calls and %d entries", calls, len(m.Cache()))
	}
}
