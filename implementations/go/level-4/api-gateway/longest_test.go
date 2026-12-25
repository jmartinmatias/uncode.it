package apigateway

import (
	"math"
	"testing"
)

// A window beyond what a duration can hold used to wrap round to a negative one.
func TestLongestWindowStillLimits(t *testing.T) {
	g := New(WithRateLimit(RateLimitConfig{WindowMs: math.MaxInt64, Max: 2}))
	let := 0
	for i := 0; i < 5; i++ {
		if g.allowRequest("one") {
			let++
		}
	}
	if let != 2 {
		t.Fatalf("let %d requests through, want 2", let)
	}
}
