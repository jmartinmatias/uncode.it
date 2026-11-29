// Added 29 Nov 2026 (Go mutation sweep, scripts/mutation_sweep_go.py): each test here fails under a
// one-token change to the code that the other tests let through.
package taskengine

import (
	"context"
	"errors"
	"testing"
)

func TestSweepFailedWorkflowSaysSo(t *testing.T) {
	e := New()
	if err := e.Define("w", []Step{{Name: "s", Fn: func(context.Context, map[string]any) (any, error) { return nil, errors.New("no") }}}); err != nil {
		t.Fatal(err)
	}
	failed, complete := 0, 0
	e.On("workflow:failed", func(any) { failed++ })
	e.On("workflow:complete", func(any) { complete++ })
	_, _ = e.Run(context.Background(), "w", nil)
	if failed != 1 || complete != 0 {
		t.Fatalf("one workflow:failed and no workflow:complete: got %d and %d", failed, complete)
	}
}
