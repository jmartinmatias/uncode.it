// Added 25 Dec 2026: this service had a login and a token check of its own, which none of the
// auth-system's fixes had reached. It now uses the auth-system.
package webservice

import (
	"crypto/hmac"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

func guarded(secret string) *WebService {
	return New(Config{Secret: secret,
		Auth: AuthConfig{Users: map[string]UserInfo{"alice": {Secret: "pass123", Roles: []string{"admin"}}}, Permissions: map[string][]string{"admin": {"*"}}},
		Routes: []RouteConfig{
			{Method: "GET", Pattern: "/payroll", RequireAuth: true, Permission: "payroll:read", Handler: func(w http.ResponseWriter, r *http.Request) { fmt.Fprint(w, "payroll") }},
			{Method: "POST", Pattern: "/upload", Handler: func(w http.ResponseWriter, r *http.Request) {
				if _, err := io.ReadAll(r.Body); err != nil {
					http.Error(w, "too large", http.StatusRequestEntityTooLarge)
				}
			}},
		}})
}

func ask(ws *WebService, method, path, token, body string) int {
	r := httptest.NewRequest(method, path, strings.NewReader(body))
	if token != "" {
		r.Header.Set("Authorization", "Bearer "+token)
	}
	w := httptest.NewRecorder()
	if path == "/auth/login" {
		ws.handleLogin(w, r)
	} else {
		ws.handleRoutes(w, r)
	}
	return w.Code
}

// tokenBy is a token anyone who knows (or guesses) the secret can make.
func tokenBy(secret string, claims map[string]any) string {
	body, _ := json.Marshal(claims)
	input := base64.RawURLEncoding.EncodeToString([]byte(`{"alg":"HS256","typ":"JWT"}`)) + "." + base64.RawURLEncoding.EncodeToString(body)
	mac := hmac.New(sha256.New, []byte(secret))
	mac.Write([]byte(input))
	return input + "." + base64.RawURLEncoding.EncodeToString(mac.Sum(nil))
}

func TestATokenSignedWithTheOldDefaultSecretIsRefused(t *testing.T) {
	forged := tokenBy("default-secret", map[string]any{"sub": "mallory", "roles": []string{"admin"}, "exp": time.Now().Add(time.Hour).Unix()})
	if code := ask(guarded(""), "GET", "/payroll", forged, ""); code != http.StatusUnauthorized {
		t.Fatalf("a service given no secret must not take a token signed with a text anyone can read: got %d", code)
	}
}

func TestATokenIssuedElsewhereMustSayWhenItExpires(t *testing.T) {
	ws := guarded("s")
	claims := map[string]any{"sub": "bot", "roles": []string{"admin"}}
	if code := ask(ws, "GET", "/payroll", tokenBy("s", claims), ""); code != http.StatusUnauthorized {
		t.Fatalf("a token with no expiry never ends: got %d", code)
	}
	claims["exp"] = time.Now().Add(time.Hour).Unix()
	if code := ask(ws, "GET", "/payroll", tokenBy("s", claims), ""); code != http.StatusOK {
		t.Fatalf("a token with the right secret and an expiry is taken: got %d", code)
	}
}

func TestWrongPasswordsLockAUserOut(t *testing.T) {
	ws := guarded("s")
	for i := 0; i < 5; i++ {
		if code := ask(ws, "POST", "/auth/login", "", `{"user_id":"alice","secret":"no"}`); code != http.StatusUnauthorized {
			t.Fatalf("wrong password %d: got %d", i, code)
		}
	}
	if code := ask(ws, "POST", "/auth/login", "", `{"user_id":"alice","secret":"pass123"}`); code != http.StatusTooManyRequests {
		t.Fatalf("after five wrong passwords even the right one waits: got %d", code)
	}
}

func TestARevokedSessionIsRefused(t *testing.T) {
	ws := guarded("s")
	session, err := ws.Authenticate("alice", "pass123")
	if err != nil {
		t.Fatal(err)
	}
	if code := ask(ws, "GET", "/payroll", session.Token, ""); code != http.StatusOK {
		t.Fatalf("before: got %d", code)
	}
	ws.Revoke(session.ID)
	if code := ask(ws, "GET", "/payroll", session.Token, ""); code != http.StatusUnauthorized {
		t.Fatalf("after Revoke: got %d", code)
	}
}

func TestARouteReadsAtMostTenMegabytes(t *testing.T) {
	if code := ask(guarded("s"), "POST", "/upload", "", strings.Repeat("a", 11<<20)); code != http.StatusRequestEntityTooLarge {
		t.Fatalf("an 11 MB body was read whole: got %d", code)
	}
}
