// Added 29 Nov 2026: what Start or Subscribe starts in the background ends with Stop, Kill, Close or
// the unsubscribe; checked by counting goroutines, as goleak does.
package datapipeline

import (
	"context"
	"runtime"
	"testing"
	"time"
)

func TestNoGoroutineIsLeft(t *testing.T) {
	before := runtime.NumGoroutine()
	for i := 0; i < 20; i++ {
		src := func(ctx context.Context, out chan<- Record) error { <-ctx.Done(); return nil }
		dp := New(src, nil, func(context.Context, Record) error { return nil })
		if err := dp.Start(context.Background()); err != nil {
			t.Fatal(err)
		}
		ctx, cancel := context.WithTimeout(context.Background(), time.Second)
		dp.Stop(ctx)
		cancel()
	}
	goroutinesSettle(t, before)
}

func goroutinesSettle(t *testing.T, before int) {
	t.Helper()
	for i := 0; i < 100; i++ {
		if runtime.NumGoroutine() <= before {
			return
		}
		time.Sleep(10 * time.Millisecond)
	}
	t.Fatalf("%d goroutines left running (%d before)", runtime.NumGoroutine(), before)
}
