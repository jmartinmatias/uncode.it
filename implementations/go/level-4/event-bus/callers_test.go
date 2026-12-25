package eventbus

import (
	"context"
	"errors"
	"sync"
	"testing"
	"time"
)

// SPEC: a one-event subscription gets at most one. Until 25 Dec 2026 a replay gave it every event.
func TestAOneEventSubscriptionGetsOneReplayedEvent(t *testing.T) {
	b := New(WithPersistence(true))
	var got []any
	take := func(e Event) error { got = append(got, e.Payload); return nil }
	b.SubscribeOnce("t", take)
	b.Publish("t", 1)
	b.Publish("t", 2)
	b.Flush()
	b.Replay("t", time.Time{}, time.Time{})
	b.Flush()
	if len(got) != 1 || got[0] != 1 {
		t.Errorf("after two events and a replay it got %v", got)
	}
	got = nil
	b.SubscribeOnce("t", take)
	b.Replay("t", time.Time{}, time.Time{})
	b.Publish("t", 3)
	b.Flush()
	if len(got) != 1 || got[0] != 1 {
		t.Errorf("a new one got %v", got)
	}
}

// A WaitGroup's Wait ends the program when an Add comes as it wakes.
func TestFlushWhileOthersPublish(t *testing.T) {
	b := New()
	b.Subscribe("t", func(Event) error { return nil })
	stop := time.Now().Add(300 * time.Millisecond)
	var wg sync.WaitGroup
	for i := 0; i < 2; i++ {
		wg.Add(2)
		go func() {
			defer wg.Done()
			for time.Now().Before(stop) {
				b.Publish("t", 1)
			}
		}()
		go func() {
			defer wg.Done()
			for time.Now().Before(stop) {
				b.Flush()
			}
		}()
	}
	wg.Wait()
	b.Flush()
}

func TestNothingIsLeftOfARequestOrOfAOneEventSubscription(t *testing.T) {
	b := New()
	b.Subscribe("q", func(e Event) error {
		b.Reply(e.Payload.(map[string]any)["replyTopic"].(string), 1)
		return nil
	})
	for i := 0; i < 50; i++ {
		if _, err := b.Request(context.Background(), "q", i, 5*time.Second); err != nil {
			t.Fatal(err)
		}
		b.SubscribeOnce("once", func(Event) error { return nil })
		b.Publish("once", i)
	}
	if topics := b.Topics(); len(topics) != 2 {
		t.Errorf("%d topics after 50 requests on one", len(topics))
	}
	if left := len(b.subscriptions["once"]); left != 0 {
		t.Errorf("%d one-event subscriptions that had their event are still there", left)
	}
}

func TestACallerThatGaveUpIsNotToldOfATimeout(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, err := New().Request(ctx, "q", 1, time.Hour); !errors.Is(err, context.Canceled) {
		t.Errorf("got %v", err)
	}
	if _, err := New().Request(context.Background(), "q", 1, time.Millisecond); err == nil || err.Error() != `request timeout on topic "q"` {
		t.Errorf("got %v", err)
	}
}

func TestAHandlerIsAlwaysTriedOnce(t *testing.T) {
	b, n := New(WithMaxRetries(-1)), 0
	b.Subscribe("t", func(Event) error { n++; return nil })
	b.Publish("t", 1)
	b.Flush()
	if n != 1 {
		t.Errorf("tried %d times", n)
	}
}
