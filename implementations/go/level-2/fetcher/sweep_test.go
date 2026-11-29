// Added 29 Nov 2026 (Go mutation sweep, scripts/mutation_sweep_go.py): each test here fails under a
// one-token change to the code that the other tests let through.
package fetcher

import (
	"net/http"
	"net/http/httptest"
	"testing"
)

func TestSweepBodyOfExactlyTheLimitIsKept(t *testing.T) {
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { _, _ = w.Write([]byte("12345")) }))
	defer srv.Close()
	if _, err := Fetch(srv.URL, Options{MaxBodySize: 5}); err != nil {
		t.Fatalf("5 bytes with a limit of 5: kept, got %v", err)
	}
	if _, err := Fetch(srv.URL, Options{MaxBodySize: 4}); err == nil {
		t.Fatal("5 bytes with a limit of 4: refused")
	}
}
