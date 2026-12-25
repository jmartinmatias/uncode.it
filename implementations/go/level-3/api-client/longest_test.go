package apiclient

import (
	"context"
	"math"
	"net/http"
	"net/http/httptest"
	"testing"
)

// A limit beyond what a duration can hold used to wrap round to a negative one.
func TestLongestLimitIsKept(t *testing.T) {
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) { w.WriteHeader(http.StatusOK) }))
	defer server.Close()
	if _, err := New(server.URL, WithTimeout(math.MaxInt64)).Get(context.Background(), "/"); err != nil {
		t.Fatal(err)
	}
}
