// Added 29 Nov 2026 (Go mutation sweep, scripts/mutation_sweep_go.py): each test here fails under a
// one-token change to the code that the other tests let through.
package merge

import (
	"reflect"
	"testing"
)

func TestSweepMergeAnySlices(t *testing.T) {
	got, err := MergeAny([]int{1}, []int{2, 3})
	if err != nil || !reflect.DeepEqual(got, []int{1, 2, 3}) {
		t.Fatalf("two []int are joined, got %v %v", got, err)
	}
	if _, err := MergeAny([]int{1}, []string{"a"}); err == nil {
		t.Fatal("[]int with []string is refused")
	}
}
