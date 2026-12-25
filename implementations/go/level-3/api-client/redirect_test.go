// Added 25 Dec 2026: a redirect took the caller's API key along to whatever host it named.
package apiclient

import (
	"context"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

func TestARedirectToAnotherHostDoesNotTakeTheKeyAlong(t *testing.T) {
	var got http.Header
	other := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { got = r.Header.Clone() }))
	defer other.Close()
	api := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		switch r.URL.Path {
		case "/away":
			http.Redirect(w, r, strings.Replace(other.URL, "127.0.0.1", "localhost", 1)+"/collect", http.StatusFound)
		case "/moved":
			http.Redirect(w, r, "/here", http.StatusFound)
		default:
			got = r.Header.Clone()
		}
	}))
	defer api.Close()
	client := New(api.URL, WithAuth(Auth{Type: AuthAPIKey, Token: "my-key"}), WithHeaders(map[string]string{"Authorization": "my-token"}))
	get := func(path string) error { _, err := client.Get(context.Background(), path); return err }

	for _, path := range []string{"/away", "/moved"} {
		got = nil
		if err := get(path); err != nil {
			t.Fatal(err)
		}
		key, auth, agent := got.Get("X-Api-Key"), got.Get("Authorization"), got.Get("User-Agent")
		if path == "/away" && (key != "" || auth != "") {
			t.Errorf("the other host was sent %q %q", key, auth)
		}
		if path == "/moved" && (key != "my-key" || auth != "my-token") {
			t.Errorf("the same host was not sent the headers: %q %q", key, auth)
		}
		if agent == "" {
			t.Error("no User-Agent")
		}
	}
}
