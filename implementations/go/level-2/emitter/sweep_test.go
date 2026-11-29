// Added 29 Nov 2026 (Go mutation sweep, scripts/mutation_sweep_go.py): each test here fails under a
// one-token change to the code that the other tests let through.
package emitter

import "testing"

func TestSweepOnceLeavesTheOtherHandlers(t *testing.T) {
	e := NewEmitter()
	n := 0
	e.On("x", func(any) { n++ })
	e.Once("x", func(any) {})
	e.Emit("x", nil)
	e.Emit("x", nil)
	if n != 2 {
		t.Fatalf("the On handler runs on both emits, ran %d times", n)
	}
}

var sweepRuns []string

func sweepA(any) { sweepRuns = append(sweepRuns, "a") }
func sweepB(any) { sweepRuns = append(sweepRuns, "b") }

func TestSweepOffOneHandlerKeepsTheOther(t *testing.T) {
	sweepRuns = nil
	e := NewEmitter()
	e.On("x", sweepA)
	e.On("x", sweepB)
	e.Off("x", sweepA)
	e.Emit("x", nil)
	if len(sweepRuns) != 1 || sweepRuns[0] != "b" {
		t.Fatalf("after Off(a) only b runs, got %v", sweepRuns)
	}
}
