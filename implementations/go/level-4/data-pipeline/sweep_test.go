// Added 29 Nov 2026 (Go mutation sweep, scripts/mutation_sweep_go.py): each test here fails under a
// one-token change to the code that the other tests let through.
package datapipeline

import (
	"context"
	"sync/atomic"
	"testing"
	"time"
)

func TestSweepUnsubscribeRemovesOnlyItsListener(t *testing.T) {
	src := func(ctx context.Context, out chan<- Record) error {
		out <- Record{ID: "r1", Data: 1}
		return nil
	}
	dp := New(src, nil, func(context.Context, Record) error { return nil })
	var a, b int64
	dp.On("record:processed", func(any) { atomic.AddInt64(&a, 1) })
	unsubB := dp.On("record:processed", func(any) { atomic.AddInt64(&b, 1) })
	unsubB()
	if err := dp.Start(context.Background()); err != nil {
		t.Fatal(err)
	}
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	_ = dp.Stop(ctx)
	if atomic.LoadInt64(&a) != 1 || atomic.LoadInt64(&b) != 0 {
		t.Fatalf("a heard the record, b did not: a=%d b=%d", a, b)
	}
}
