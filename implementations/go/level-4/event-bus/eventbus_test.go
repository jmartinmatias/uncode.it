package eventbus

import (
	"context"
	"fmt"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

func TestEventBusPublishSubscribe(t *testing.T) {
	bus := New()

	var received int64
	bus.Subscribe("test.event", func(e Event) error {
		atomic.AddInt64(&received, 1)
		return nil
	})

	bus.Publish("test.event", "hello")

	if atomic.LoadInt64(&received) != 1 {
		t.Errorf("expected 1 event received, got %d", received)
	}
}

func TestEventBusMultipleSubscribers(t *testing.T) {
	bus := New()

	var count int64
	for i := 0; i < 3; i++ {
		bus.Subscribe("topic", func(e Event) error {
			atomic.AddInt64(&count, 1)
			return nil
		})
	}

	bus.Publish("topic", "data")

	if atomic.LoadInt64(&count) != 3 {
		t.Errorf("expected 3 deliveries, got %d", count)
	}
}

func TestEventBusWildcard(t *testing.T) {
	bus := New()

	var received []string
	var mu sync.Mutex

	bus.Subscribe("user.*", func(e Event) error {
		mu.Lock()
		received = append(received, e.Topic)
		mu.Unlock()
		return nil
	})

	bus.Publish("user.created", nil)
	bus.Publish("user.deleted", nil)
	bus.Publish("order.created", nil)

	mu.Lock()
	defer mu.Unlock()
	if len(received) != 2 {
		t.Errorf("expected 2 events, got %d: %v", len(received), received)
	}
}

func TestEventBusUnsubscribe(t *testing.T) {
	bus := New()

	var count int64
	unsub := bus.Subscribe("topic", func(e Event) error {
		atomic.AddInt64(&count, 1)
		return nil
	})

	bus.Publish("topic", nil)
	unsub()
	bus.Publish("topic", nil)

	if atomic.LoadInt64(&count) != 1 {
		t.Errorf("expected 1 delivery, got %d", count)
	}
}

func TestEventBusSubscribeOnce(t *testing.T) {
	bus := New()

	var count int64
	bus.SubscribeOnce("once-topic", func(e Event) error {
		atomic.AddInt64(&count, 1)
		return nil
	})

	bus.Publish("once-topic", nil)
	bus.Publish("once-topic", nil)

	if atomic.LoadInt64(&count) != 1 {
		t.Errorf("expected 1 delivery, got %d", count)
	}
}

func TestEventBusPersistence(t *testing.T) {
	bus := New(WithPersistence(true))

	bus.Publish("log.info", "message1")
	bus.Publish("log.info", "message2")
	bus.Publish("log.error", "message3")

	history := bus.History("log.info", 0)
	if len(history) != 2 {
		t.Errorf("expected 2 history events, got %d", len(history))
	}

	// Limit
	history = bus.History("log.info", 1)
	if len(history) != 1 {
		t.Errorf("expected 1 limited history event, got %d", len(history))
	}
}

func TestEventBusReplay(t *testing.T) {
	bus := New(WithPersistence(true))

	bus.Publish("replay.topic", "event1")
	bus.Publish("replay.topic", "event2")

	var replayed int64
	bus.Subscribe("replay.topic", func(e Event) error {
		atomic.AddInt64(&replayed, 1)
		return nil
	})

	bus.Replay("replay.topic", time.Time{}, time.Time{})

	if atomic.LoadInt64(&replayed) != 2 {
		t.Errorf("expected 2 replayed events, got %d", replayed)
	}
}

func TestEventBusRequestReply(t *testing.T) {
	bus := New()

	// Set up responder.
	bus.Subscribe("math.add", func(e Event) error {
		req := e.Payload.(map[string]any)
		replyTopic := req["replyTopic"].(string)
		payload := req["payload"].(map[string]int)
		result := payload["a"] + payload["b"]
		bus.Reply(replyTopic, result)
		return nil
	})

	result, err := bus.Request(
		context.Background(),
		"math.add",
		map[string]int{"a": 3, "b": 4},
		time.Second,
	)
	if err != nil {
		t.Fatalf("Request: %v", err)
	}
	if result != 7 {
		t.Errorf("expected 7, got %v", result)
	}
}

func TestEventBusRequestTimeout(t *testing.T) {
	bus := New()

	// No responder — should timeout.
	_, err := bus.Request(
		context.Background(),
		"no.responder",
		nil,
		50*time.Millisecond,
	)
	if err == nil {
		t.Error("expected timeout error")
	}
}

func TestEventBusDeadLetter(t *testing.T) {
	bus := New(WithDeadLetter(true), WithMaxRetries(1))

	bus.Subscribe("failing", func(e Event) error {
		return fmt.Errorf("always fails")
	})

	bus.Publish("failing", "data")

	dl := bus.DeadLetters()
	if len(dl) != 1 {
		t.Errorf("expected 1 dead letter, got %d", len(dl))
	}
}

func TestEventBusRetry(t *testing.T) {
	bus := New(WithMaxRetries(2))

	var attempts int64
	bus.Subscribe("retry-topic", func(e Event) error {
		if atomic.AddInt64(&attempts, 1) < 3 {
			return fmt.Errorf("fail")
		}
		return nil
	})

	bus.Publish("retry-topic", nil)

	if atomic.LoadInt64(&attempts) != 3 {
		t.Errorf("expected 3 attempts, got %d", attempts)
	}
}

func TestEventBusTopics(t *testing.T) {
	bus := New(WithPersistence(true))

	bus.Publish("topic1", nil)
	bus.Publish("topic2", nil)

	topics := bus.Topics()
	if len(topics) < 2 {
		t.Errorf("expected at least 2 topics, got %d", len(topics))
	}
}

func TestEventBusMetaEvents(t *testing.T) {
	bus := New()

	var published int64
	bus.On("publish", func(_ any) { atomic.AddInt64(&published, 1) })

	bus.Subscribe("test", func(e Event) error { return nil })
	bus.Publish("test", nil)

	if atomic.LoadInt64(&published) != 1 {
		t.Errorf("expected 1 publish meta-event, got %d", published)
	}
}

func TestEventBusEventImmutability(t *testing.T) {
	bus := New(WithPersistence(true))

	bus.Publish("immutable", map[string]string{"key": "value"})

	history := bus.History("immutable", 1)
	if len(history) != 1 {
		t.Fatal("expected 1 event in history")
	}

	if history[0].ID == "" {
		t.Error("expected non-empty event ID")
	}
	if history[0].Timestamp.IsZero() {
		t.Error("expected non-zero timestamp")
	}
}

