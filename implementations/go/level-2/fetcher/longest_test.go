package fetcher

import (
	"math"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"
)

// A limit beyond what a duration can hold used to wrap round to a negative one.
func TestLongestLimitIsKept(t *testing.T) {
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		time.Sleep(10 * time.Millisecond)
		_, _ = w.Write([]byte("ok"))
	}))
	defer server.Close()
	r, err := WithTimeout(math.MaxInt64, func() (*FetchResult, error) {
		return Fetch(server.URL, Options{TimeoutMs: math.MaxInt64})
	})
	if err != nil || string(r.Body) != "ok" {
		t.Fatalf("%v, %v", r, err)
	}
}
