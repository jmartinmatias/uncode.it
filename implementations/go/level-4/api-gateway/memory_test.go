// Added 29 Nov 2026: a client was kept for ever once seen by the rate limiter, and the response cache
// had no limit, so new clients or new URLs grew them without end.
package apigateway

import (
	"fmt"
	"testing"
	"time"
)

func TestRateLimiterDropsClientsWithNothingLeftInTheWindow(t *testing.T) {
	g := New(WithRateLimit(RateLimitConfig{WindowMs: 1000, Max: 5}))
	at := time.Unix(0, 0)
	g.now = func() time.Time { return at }
	for i := 0; i < 5000; i++ {
		g.allowRequest(fmt.Sprintf("client-%d", i))
	}
	at = at.Add(5 * time.Second)
	for i := 0; i < 1100; i++ {
		g.allowRequest("steady")
	}
	if n := len(g.rateClients); n > 2 {
		t.Fatalf("%d clients kept", n)
	}
}

func TestTheResponseCacheHasALimit(t *testing.T) {
	g := New(WithCacheTTL(60000))
	for i := 0; i < 1500; i++ {
		g.respCache.Set(fmt.Sprintf("GET /x?%d", i), cachedResponse{})
	}
	if n := g.respCache.Size(); n > 1000 {
		t.Fatalf("%d answers cached", n)
	}
}
