// Added 29 Nov 2026 (Go mutation sweep, scripts/mutation_sweep_go.py): each test here fails under a
// one-token change to the code that the other tests let through.
package monitor

import (
	"testing"
	"time"
)

func TestSweepAlertExactlyOneCooldownLaterIsSent(t *testing.T) {
	hi := ThresholdConfig[int]{Name: "hi", Check: func(x int) bool { return x > 5 }, Severity: Critical}
	v := 9
	clock := time.Unix(0, 0)
	m := New(func() (int, error) { return v, nil }, Options[int]{Thresholds: []ThresholdConfig[int]{hi}, Cooldown: time.Minute, Now: func() time.Time { return clock }})
	alerts := 0
	m.OnAlert(func(ThresholdConfig[int], int) { alerts++ })
	m.Check()
	v = 1
	clock = clock.Add(30 * time.Second)
	m.Check()
	v = 9
	clock = clock.Add(30 * time.Second) // one cooldown after the first alert
	m.Check()
	if alerts != 2 {
		t.Fatalf("alerts at least one cooldown apart are sent: got %d", alerts)
	}
}
