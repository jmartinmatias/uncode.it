// Added 29 Nov 2026 (BUGS row in this commit): an unsubscribe function removed the callback at the
// position it was added at, so after an earlier one was removed it removed another callback, or none.
package pipeline

import (
	"context"
	"testing"
)

func TestUnsubscribeRemovesItsOwnCallbackWhateverWasRemovedBefore(t *testing.T) {
	p := New().AddStage("s", func(ctx context.Context, in any) (any, error) { return in, nil }, nil)
	var a, b, c int
	ua := p.OnPipelineComplete(func(any) { a++ })
	ub := p.OnPipelineComplete(func(any) { b++ })
	p.OnPipelineComplete(func(any) { c++ })
	ua()
	ub() // was: position 1 now held c, so c was removed and b stayed
	if _, err := p.Run(context.Background(), 1); err != nil {
		t.Fatal(err)
	}
	if a != 0 || b != 0 || c != 1 {
		t.Fatalf("a and b removed, c kept: got a=%d b=%d c=%d", a, b, c)
	}
}

func TestUnsubscribeStageErrorCallback(t *testing.T) {
	p := New().AddStage("s", func(ctx context.Context, in any) (any, error) { return nil, context.Canceled }, nil)
	n := 0
	p.OnStageError(func(string, error) { n++ })()
	_, _ = p.Run(context.Background(), 1)
	if n != 0 {
		t.Fatalf("an unsubscribed stage-error callback is not called, was called %d times", n)
	}
}
