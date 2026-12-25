package notificationsystem

import (
	"context"
	"errors"
	"testing"
	"time"
)

// SPEC: "failed deliveries retry with backoff per channel". Until 25 Dec 2026 the tries came at once.
func TestTheWaitBetweenTriesDoubles(t *testing.T) {
	ns := New(WithRetries(2), WithRetryDelay(20*time.Millisecond))
	var at []time.Time
	ns.RegisterChannel("email", func(context.Context, string, string, string) error {
		at = append(at, time.Now())
		return errors.New("busy")
	})
	ns.RegisterTemplate("t", TemplateConfig{})
	ns.Send(context.Background(), Notification{To: []string{"ann"}, Template: "t"})
	if len(at) != 3 || at[1].Sub(at[0]) < 20*time.Millisecond || at[2].Sub(at[1]) < 40*time.Millisecond {
		t.Errorf("tried at %v", at)
	}
}

func TestACallerThatGivesUpIsNotKeptWaiting(t *testing.T) {
	ns, tries := New(WithRetryDelay(time.Hour)), 0
	ctx, cancel := context.WithCancel(context.Background())
	ns.RegisterChannel("email", func(context.Context, string, string, string) error { tries++; cancel(); return errors.New("busy") })
	ns.RegisterTemplate("t", TemplateConfig{})
	reports, _ := ns.Send(ctx, Notification{To: []string{"ann"}, Template: "t"})
	if tries != 1 || len(reports) != 1 || reports[0].Status != StatusFailed || reports[0].Error.Error() != "busy" {
		t.Errorf("%d tries, %v", tries, reports)
	}
}

// Below zero counts as none, as for the other bricks. Nothing was sent, and the report had no error.
func TestRetriesBelowZeroAreNone(t *testing.T) {
	ns, tries := New(WithRetries(-1)), 0
	ns.RegisterChannel("email", func(context.Context, string, string, string) error { tries++; return nil })
	ns.RegisterTemplate("t", TemplateConfig{})
	reports, _ := ns.Send(context.Background(), Notification{To: []string{"ann"}, Template: "t"})
	if tries != 1 || reports[0].Status != StatusSent {
		t.Errorf("%d tries, %v", tries, reports)
	}
}

// Nobody waits for the answer of a scheduled message, so its failure must be told.
func TestAScheduledMessageThatCannotBeSentIsReported(t *testing.T) {
	ns := New()
	told := 0
	ns.On("failed", func(any) { told++ })
	ns.Schedule(Notification{To: []string{"ann"}, Template: "no such template"}, time.Now().Add(-time.Hour))
	for i := 0; i < 200 && len(ns.History("ann", 0)) == 0; i++ {
		time.Sleep(5 * time.Millisecond)
	}
	h := ns.History("ann", 0)
	if len(h) != 1 || h[0].Status != StatusFailed || h[0].Error == nil || told != 1 {
		t.Errorf("history %v, told %d times", h, told)
	}
}
