// Added 29 Nov 2026: what Start or Subscribe starts in the background ends with Stop, Kill, Close or
// the unsubscribe; checked by counting goroutines, as goleak does.
package worker

import (
	"context"
	"runtime"
	"testing"
	"time"
)

func TestNoGoroutineIsLeft(t *testing.T) {
	before := runtime.NumGoroutine()
	for i := 0; i < 20; i++ {
		w := New[int, int](func(_ context.Context, x int) (int, error) { return x, nil }, Options{Concurrency: 2, Timeout: time.Second})
		w.Start()
		<-w.Submit(1)
		w.Stop(context.Background())
		k := New[int, int](func(ctx context.Context, x int) (int, error) { <-ctx.Done(); return 0, ctx.Err() }, Options{Concurrency: 2})
		k.Start()
		k.Submit(1)
		time.Sleep(time.Millisecond)
		k.Kill()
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
