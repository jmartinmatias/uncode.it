package authsystem

import (
	"bytes"
	"context"
	"crypto/rand"
	"encoding/base64"
	"errors"
	"fmt"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

func newTestAuth() *AuthSystem {
	return New(
		WithSecret("test-secret-key-32bytes-long!!!!"),
		WithSessionTTL(time.Hour),
		WithPermissions(map[string][]string{
			"admin":  {"read", "write", "delete"},
			"editor": {"read", "write"},
			"viewer": {"read"},
		}),
		WithAPIKeys(map[string]APIKeyInfo{
			"key-abc-123": {UserID: "user1", Roles: []string{"admin"}},
			"key-xyz-789": {UserID: "user2", Roles: []string{"viewer"}},
		}),
		WithUsers(map[string]UserInfo{
			"alice": {Secret: "password123", Roles: []string{"admin"}},
			"bob":   {Secret: "secret456", Roles: []string{"editor"}},
		}),
	)
}

func TestAuthenticateAPIKey(t *testing.T) {
	auth := newTestAuth()
	ctx := context.Background()

	session, err := auth.Authenticate(ctx, Credentials{
		Type:  "api-key",
		Token: "key-abc-123",
	})
	if err != nil {
		t.Fatalf("Authenticate: %v", err)
	}
	if session.UserID != "user1" {
		t.Errorf("expected user1, got %s", session.UserID)
	}
	if len(session.Roles) != 1 || session.Roles[0] != "admin" {
		t.Errorf("expected [admin], got %v", session.Roles)
	}
	if session.Token == "" {
		t.Error("expected non-empty token")
	}
}

func TestAuthenticateBasic(t *testing.T) {
	auth := newTestAuth()
	ctx := context.Background()

	session, err := auth.Authenticate(ctx, Credentials{
		Type:   "basic",
		UserID: "alice",
		Secret: "password123",
	})
	if err != nil {
		t.Fatalf("Authenticate: %v", err)
	}
	if session.UserID != "alice" {
		t.Errorf("expected alice, got %s", session.UserID)
	}
}

func TestAuthenticateInvalidCredentials(t *testing.T) {
	auth := newTestAuth()
	ctx := context.Background()

	_, err := auth.Authenticate(ctx, Credentials{
		Type:  "api-key",
		Token: "invalid-key",
	})
	if err == nil {
		t.Fatal("expected error for invalid API key")
	}

	_, err = auth.Authenticate(ctx, Credentials{
		Type:   "basic",
		UserID: "alice",
		Secret: "wrong-password",
	})
	if err == nil {
		t.Fatal("expected error for wrong password")
	}
}

func TestAuthenticateJWT(t *testing.T) {
	auth := newTestAuth()
	ctx := context.Background()

	// First, authenticate to get a JWT token.
	session, err := auth.Authenticate(ctx, Credentials{
		Type:  "api-key",
		Token: "key-abc-123",
	})
	if err != nil {
		t.Fatalf("Authenticate: %v", err)
	}

	// Now use the JWT token to authenticate.
	session2, err := auth.Authenticate(ctx, Credentials{
		Type:  "jwt",
		Token: session.Token,
	})
	if err != nil {
		t.Fatalf("Authenticate with JWT: %v", err)
	}
	if session2.UserID != "user1" {
		t.Errorf("expected user1, got %s", session2.UserID)
	}
}

func TestAuthorize(t *testing.T) {
	auth := newTestAuth()
	ctx := context.Background()

	// Admin can do everything.
	session, _ := auth.Authenticate(ctx, Credentials{
		Type:  "api-key",
		Token: "key-abc-123",
	})
	if err := auth.Authorize(session, "delete"); err != nil {
		t.Errorf("admin should be able to delete: %v", err)
	}

	// Viewer can only read.
	viewerSession, _ := auth.Authenticate(ctx, Credentials{
		Type:  "api-key",
		Token: "key-xyz-789",
	})
	if err := auth.Authorize(viewerSession, "read"); err != nil {
		t.Errorf("viewer should be able to read: %v", err)
	}
	if err := auth.Authorize(viewerSession, "write"); err == nil {
		t.Error("viewer should not be able to write")
	}
	if err := auth.Authorize(viewerSession, "delete"); err == nil {
		t.Error("viewer should not be able to delete")
	}
}

func TestAuthorizeNilSession(t *testing.T) {
	auth := newTestAuth()
	if err := auth.Authorize(nil, "read"); err != ErrNoSession {
		t.Errorf("expected ErrNoSession, got %v", err)
	}
}

func TestRevoke(t *testing.T) {
	auth := newTestAuth()
	ctx := context.Background()

	session, _ := auth.Authenticate(ctx, Credentials{
		Type:  "api-key",
		Token: "key-abc-123",
	})

	auth.Revoke(session.ID)

	if err := auth.Authorize(session, "read"); err != ErrSessionRevoked {
		t.Errorf("expected ErrSessionRevoked, got %v", err)
	}
}

func TestRefresh(t *testing.T) {
	auth := newTestAuth()
	ctx := context.Background()

	session, _ := auth.Authenticate(ctx, Credentials{
		Type:   "basic",
		UserID: "bob",
		Secret: "secret456",
	})

	newSession, err := auth.Refresh(ctx, session)
	if err != nil {
		t.Fatalf("Refresh: %v", err)
	}
	if newSession.UserID != session.UserID {
		t.Errorf("expected same user, got %s", newSession.UserID)
	}
	if newSession.ID == session.ID {
		t.Error("expected new session ID")
	}
	if newSession.Token == session.Token {
		t.Error("expected new token")
	}

	// Old session should be revoked.
	auth.mu.RLock()
	_, revoked := auth.revokedSet[session.ID] // the entry now holds when it may be dropped (6 Dec 2026)
	auth.mu.RUnlock()
	if !revoked {
		t.Error("expected old session to be revoked")
	}
}

func TestRefreshRevokedSession(t *testing.T) {
	auth := newTestAuth()
	ctx := context.Background()

	session, _ := auth.Authenticate(ctx, Credentials{
		Type:  "api-key",
		Token: "key-abc-123",
	})

	auth.Revoke(session.ID)

	_, err := auth.Refresh(ctx, session)
	if err != ErrSessionRevoked {
		t.Errorf("expected ErrSessionRevoked, got %v", err)
	}
}

func TestSessionLookup(t *testing.T) {
	auth := newTestAuth()
	ctx := context.Background()

	session, _ := auth.Authenticate(ctx, Credentials{
		Type:   "basic",
		UserID: "alice",
		Secret: "password123",
	})

	found, err := auth.Session(session.Token)
	if err != nil {
		t.Fatalf("Session: %v", err)
	}
	if found.UserID != "alice" {
		t.Errorf("expected alice, got %s", found.UserID)
	}
}

func TestSessionContext(t *testing.T) {
	session := &Session{ID: "test", UserID: "alice"}
	ctx := ContextWithSession(context.Background(), session)

	found, ok := SessionFromContext(ctx)
	if !ok {
		t.Fatal("expected session in context")
	}
	if found.UserID != "alice" {
		t.Errorf("expected alice, got %s", found.UserID)
	}
}

func TestExpiredSession(t *testing.T) {
	auth := newTestAuth()
	auth.sessionTTL = -time.Hour // expired immediately

	ctx := context.Background()
	session, _ := auth.Authenticate(ctx, Credentials{
		Type:   "basic",
		UserID: "alice",
		Secret: "password123",
	})

	err := auth.Authorize(session, "read")
	if err != ErrSessionExpired {
		t.Errorf("expected ErrSessionExpired, got %v", err)
	}
}

func TestMultipleProviders(t *testing.T) {
	auth := newTestAuth()
	ctx := context.Background()

	// Authenticate via API key.
	s1, err := auth.Authenticate(ctx, Credentials{Type: "api-key", Token: "key-abc-123"})
	if err != nil {
		t.Fatalf("API key auth: %v", err)
	}

	// Authenticate via basic auth.
	s2, err := auth.Authenticate(ctx, Credentials{Type: "basic", UserID: "bob", Secret: "secret456"})
	if err != nil {
		t.Fatalf("basic auth: %v", err)
	}

	// Both should work simultaneously.
	if s1.UserID == s2.UserID {
		t.Error("expected different users")
	}
	if err := auth.Authorize(s1, "delete"); err != nil {
		t.Error("admin should delete")
	}
	if err := auth.Authorize(s2, "delete"); err == nil {
		t.Error("editor should not delete")
	}
}

// Found while writing the auth system's rules (29 Nov 2026, BUGS rows 265-272).
func TestFixed29Nov2026(t *testing.T) {
	mk := func(opts ...Option) *AuthSystem {
		base := []Option{WithUsers(map[string]UserInfo{"alice": {Secret: "pw", Roles: []string{"user"}}}),
			WithPermissions(map[string][]string{"user": {"read"}, "admin": {"*"}})}
		return New(append(base, opts...)...)
	}
	login := func(a *AuthSystem, pw string) (*Session, error) {
		return a.Authenticate(context.Background(), Credentials{Type: "basic", UserID: "alice", Secret: pw})
	}
	t.Run("a revoked session's token gives nothing", func(t *testing.T) {
		a := mk()
		s, _ := login(a, "pw")
		a.Revoke(s.ID)
		if got, err := a.Session(s.Token); err == nil || got != nil {
			t.Errorf("Session(token) after Revoke gave %v, %v", got, err)
		}
		if _, err := a.Authenticate(context.Background(), Credentials{Type: "jwt", Token: s.Token}); err == nil {
			t.Error("the revoked session's token logged in")
		}
	})
	t.Run("wrong passwords lock the user out", func(t *testing.T) {
		now := time.Unix(1000, 0)
		a := mk(WithLockout(3, time.Minute), WithClock(func() time.Time { return now }))
		for i := 0; i < 3; i++ {
			login(a, "bad")
		}
		if _, err := login(a, "pw"); !errors.Is(err, ErrLockedOut) {
			t.Errorf("expected a lockout, got %v", err)
		}
		now = now.Add(2 * time.Minute)
		if _, err := login(a, "pw"); err != nil {
			t.Errorf("after the lock: %v", err)
		}
	})
	t.Run("roles written on the session object are not believed", func(t *testing.T) {
		a := mk()
		s, _ := login(a, "pw")
		forged := *s
		forged.Roles = []string{"admin"}
		if a.Authorize(&forged, "delete") == nil {
			t.Error("forged roles were believed")
		}
	})
}

// Added 29 Nov 2026 (BUGS rows 274, 275).
func TestSecretsAndPasswords(t *testing.T) {
	t.Run("the password hash is PBKDF2-HMAC-SHA256 (RFC 7914 vector)", func(t *testing.T) {
		got := fmt.Sprintf("%x", hashPassword("passwd", []byte("salt"), 1))
		if got != "55ac046e56e3089fec1691c22544b605f94185216dde0465e68b9d57c20dacbc" {
			t.Errorf("got %s", got)
		}
	})
	t.Run("without a secret, one system's token is no good to another", func(t *testing.T) {
		users := map[string]UserInfo{"alice": {Secret: "pw", Roles: []string{"user"}}}
		a := New(WithUsers(users), WithPasswordIterations(1))
		b := New(WithUsers(users), WithPasswordIterations(1))
		s, err := a.Authenticate(context.Background(), Credentials{Type: "basic", UserID: "alice", Secret: "pw"})
		if err != nil {
			t.Fatal(err)
		}
		if _, err := b.Session(s.Token); err == nil {
			t.Error("a token from another system without a secret was accepted")
		}
	})
	t.Run("passwords are not kept as given", func(t *testing.T) {
		a := New(WithUsers(map[string]UserInfo{"alice": {Secret: "pw"}}), WithPasswordIterations(1))
		if a.users != nil || bytes.Contains(a.hashed["alice"].pw.hash, []byte("pw")) {
			t.Error("the password is kept as given")
		}
	})
}

// Found by an independent security review, 6 Dec 2026.
func TestGuessesSentAtOnceAreNotAllTried(t *testing.T) {
	a := New(WithUsers(map[string]UserInfo{"victim": {Secret: "right", Roles: []string{"user"}}}),
		WithPasswordIterations(1), WithLockout(5, time.Minute))
	var wg sync.WaitGroup
	var in, lockedOut int64
	for i := 0; i < 200; i++ {
		wg.Add(1)
		go func(i int) {
			defer wg.Done()
			pw := fmt.Sprintf("guess-%d", i)
			if i == 150 {
				pw = "right"
			}
			_, err := a.Authenticate(context.Background(), Credentials{Type: "basic", UserID: "victim", Secret: pw})
			if err == nil {
				atomic.AddInt64(&in, 1)
			} else if errors.Is(err, ErrLockedOut) {
				atomic.AddInt64(&lockedOut, 1)
			}
		}(i)
	}
	wg.Wait()
	// At most 5 passwords are ever under test or failed; whether the right one was among the first
	// five depends on the order they arrived, so only the bound is checked.
	if lockedOut < 195 {
		t.Fatalf("200 guesses at once against a limit of 5: only %d were refused as locked out (logged in: %d)", lockedOut, in)
	}
}

func TestATokenIssuedElsewhereIsOneSessionAndEndsWithTheToken(t *testing.T) {
	now := time.Unix(1_000_000, 0)
	a := New(WithSecret("test-secret-key-32bytes-long!!!!"), WithSessionTTL(time.Hour),
		WithPermissions(map[string][]string{"admin": {"delete"}}), WithClock(func() time.Time { return now }))
	token := a.generateJWT("root", []string{"admin"}, now.Add(5*time.Second), "") // no session named: as if issued elsewhere
	ctx := context.Background()
	s1, err := a.Authenticate(ctx, Credentials{Type: "jwt", Token: token})
	if err != nil {
		t.Fatal(err)
	}
	s2, _ := a.Authenticate(ctx, Credentials{Type: "jwt", Token: token})
	s3, _ := a.Session(token)
	if s2 == nil || s3 == nil || s1.ID != s2.ID || s1.ID != s3.ID {
		t.Fatal("the same token must be the same session however often it is shown")
	}
	if !s1.ExpiresAt.Equal(now.Add(5 * time.Second)) {
		t.Fatalf("the session must end when the token does, got %v", s1.ExpiresAt.Sub(now))
	}
	a.Revoke(s1.ID)
	if _, err := a.Session(token); err == nil {
		t.Fatal("after Revoke the token must not open another session")
	}
	if _, err := a.Authenticate(ctx, Credentials{Type: "jwt", Token: token}); err == nil {
		t.Fatal("after Revoke the token must not sign in")
	}
	other := a.generateJWT("root", []string{"admin"}, now.Add(5*time.Second), "")
	_ = other
	now = now.Add(30 * time.Minute)
	if a.Authorize(s1, "delete") == nil {
		t.Fatal("a session must not outlive its token")
	}
}

func TestATokenHasOneSpelling(t *testing.T) {
	a := newTestAuth()
	s, err := a.Authenticate(context.Background(), Credentials{Type: "basic", UserID: "alice", Secret: "password123"})
	if err != nil {
		t.Fatal(err)
	}
	last := s.Token[len(s.Token)-1]
	for _, c := range "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_" {
		if byte(c) == last {
			continue
		}
		if _, err := a.jwtClaimsOf(s.Token[:len(s.Token)-1] + string(c)); err == nil {
			t.Fatalf("the token with its last character changed to %q was accepted", c)
		}
	}
}

// 7 Dec 2026: a session id is 128 bits from the secure source. Before, a failed read of the
// source was not looked at and every id was the same sixteen zero bytes.
type noRandomness struct{}

func (noRandomness) Read([]byte) (int, error) { return 0, errors.New("no randomness") }

func TestASessionIDIs128BitsAndNeverTwice(t *testing.T) {
	auth := newTestAuth()
	seen := map[string]bool{}
	for i := 0; i < 2000; i++ {
		s, err := auth.Authenticate(context.Background(), Credentials{Type: "api-key", Token: "key-abc-123"})
		if err != nil {
			t.Fatalf("Authenticate: %v", err)
		}
		raw, err := base64.RawURLEncoding.DecodeString(s.ID)
		if err != nil || len(raw) < 16 {
			t.Fatalf("a session id of %d bytes (%v), want at least 16", len(raw), err)
		}
		if seen[s.ID] {
			t.Fatalf("the session id %d was given before", i)
		}
		seen[s.ID] = true
	}
}

func TestNoSessionIDWithoutRandomness(t *testing.T) {
	old := rand.Reader
	rand.Reader = noRandomness{}
	defer func() {
		rand.Reader = old
		if recover() == nil {
			t.Fatal("a session id was made with no randomness")
		}
	}()
	generateID()
}
