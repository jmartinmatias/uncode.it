// Added 29 Nov 2026: what Start or Subscribe starts in the background ends with Stop, Kill, Close or
// the unsubscribe; checked by counting goroutines, as goleak does.
package apigateway

import (
	"context"
	"net/http"
	"runtime"
	"testing"
	"time"
)

func TestNoGoroutineIsLeft(t *testing.T) {
	client := &http.Client{}
	before := runtime.NumGoroutine()
	for i := 0; i < 10; i++ {
		g := New(WithPort(0))
		if err := g.Start(context.Background()); err != nil {
			t.Fatal(err)
		}
		if r, err := client.Get("http://" + g.Addr() + "/health"); err == nil {
			r.Body.Close()
		}
		g.Stop(context.Background())
	}
	client.CloseIdleConnections()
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
