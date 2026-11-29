// Added 29 Nov 2026 (Go mutation sweep, scripts/mutation_sweep_go.py): each test here fails under a
// one-token change to the code that the other tests let through.
package stream

import (
	"reflect"
	"testing"
)

func TestSweepMergeTakesTurns(t *testing.T) {
	got := Of(1, 3, 5).Merge(Of(2, 4)).ToArray()
	if !reflect.DeepEqual(got, []int{1, 2, 3, 4, 5}) {
		t.Fatalf("element by element, then the rest: got %v", got)
	}
}
