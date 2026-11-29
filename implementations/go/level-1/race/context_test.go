package race

import (
	"context"
	"testing"
	"time"
)

// RaceWithContext had no test until 29 Nov 2026.
func TestRaceWithContext(t *testing.T) {
	loserSaw := make(chan error, 1)
	fn := RaceWithContext(
		func(ctx context.Context, _ any) (string, error) { return "fast", nil },
		func(ctx context.Context, _ any) (string, error) {
			select {
			case <-ctx.Done():
				loserSaw <- ctx.Err()
			case <-time.After(2 * time.Second):
				loserSaw <- nil
			}
			return "slow", nil
		},
	)
	v, err := fn(context.Background(), nil)
	if v != "fast" || err != nil {
		t.Fatalf("%v %v", v, err)
	}
	if e := <-loserSaw; e == nil {
		t.Fatal("the loser's context was not cancelled once the race was won")
	}
	if _, err := RaceWithContext[int]()(context.Background(), nil); err == nil {
		t.Fatal("no functions should be an error")
	}
}
