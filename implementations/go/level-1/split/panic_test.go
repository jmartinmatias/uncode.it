package split

import (
	"errors"
	"testing"
)

// SPEC: "When a function fails, its failure comes out and there are no partial results."
// Without the recover this test does not fail: it ends the whole test program.
func TestAPanicInSplitConcurrentIsAFailure(t *testing.T) {
	own := errors.New("own")
	good := func(x int) (int, error) { return x, nil }
	bad := func(int) (int, error) { panic(own) }
	if out, err := SplitConcurrent(good, bad, good)(1); out != nil || !errors.Is(err, own) {
		t.Errorf("got %v, %v", out, err)
	}
}
