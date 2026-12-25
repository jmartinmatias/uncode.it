package authsystem

import (
	"context"
	"net/http"
	"net/http/httptest"
	"testing"
)

// Added 25 Dec 2026: the spec's auth.middleware() was missing in Go.
func TestMiddlewareLetsOnlyAGoodTokenThrough(t *testing.T) {
	auth := newTestAuth()
	session, err := auth.Authenticate(context.Background(), Credentials{Type: "api-key", Token: "key-abc-123"})
	if err != nil {
		t.Fatal(err)
	}
	guarded := auth.Middleware()(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		s, ok := SessionFromContext(r.Context())
		if !ok || s.ID != session.ID {
			t.Errorf("the handler did not get the session: %v", s)
		}
	}))
	ask := func(header string) int {
		r := httptest.NewRequest("GET", "/protected", nil)
		if header != "" {
			r.Header.Set("Authorization", header)
		}
		w := httptest.NewRecorder()
		guarded.ServeHTTP(w, r)
		return w.Code
	}
	for _, header := range []string{"", "Bearer", "Bearer nonsense", "Basic " + session.Token, session.Token} {
		if code := ask(header); code != http.StatusUnauthorized {
			t.Errorf("%q: got %d", header, code)
		}
	}
	if code := ask("Bearer " + session.Token); code != http.StatusOK {
		t.Errorf("a good token: got %d", code)
	}
	auth.Revoke(session.ID)
	if code := ask("Bearer " + session.Token); code != http.StatusUnauthorized {
		t.Errorf("a revoked session's token: got %d", code)
	}
}
