package authsystem

import (
	"context"
	"testing"
	"time"
)

// Added 25 Dec 2026: a password was hashed with the lock held, so while anyone logged in, or guessed,
// every other user's requests waited.
func TestAPasswordCheckHoldsNoLock(t *testing.T) {
	a := New(WithPasswordIterations(1))
	a.iterations = 300_000 // three times the usual, so that the first looks fall inside it
	done := make(chan struct{})
	go func() { a.validateBasic("nobody", "x"); close(done) }()
	for i := 0; i < 20; i++ {
		time.Sleep(5 * time.Millisecond)
		if !a.mu.TryLock() {
			t.Fatal("the lock is held while a password is hashed, so every other request waits")
		}
		a.mu.Unlock()
	}
	<-done
}

func TestRefreshingForeverKeepsNothing(t *testing.T) {
	now := time.Unix(1_800_000_000, 0)
	a := New(WithClock(func() time.Time { return now }), WithAPIKeys(map[string]APIKeyInfo{"k": {UserID: "bot"}}), WithSessionTTL(time.Minute))
	s, _ := a.Authenticate(context.Background(), Credentials{Type: "api-key", Token: "k"})
	for i := 0; i < 2000; i++ {
		now = now.Add(time.Second)
		var err error
		if s, err = a.Refresh(context.Background(), s); err != nil {
			t.Fatal(err)
		}
	}
	if n := len(a.revokedSet); n > 400 {
		t.Fatalf("%d revoked ids kept of sessions that last a minute", n)
	}
}
