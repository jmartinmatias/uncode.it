package notificationsystem

import (
	"context"
	"fmt"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

func newTestNS() *NotificationSystem {
	ns := New(
		WithDefaultChannel("email"),
		WithRetries(1),
	)

	ns.RegisterTemplate("welcome", TemplateConfig{
		Subject: "Welcome, {{.Name}}!",
		Body:    "Hello {{.Name}}, welcome to {{.App}}.",
	})
	ns.RegisterTemplate("alert", TemplateConfig{
		Subject: "Alert: {{.Title}}",
		Body:    "{{.Message}}",
	})

	return ns
}

func TestNotificationSend(t *testing.T) {
	ns := newTestNS()

	var mu sync.Mutex
	var sent []struct{ to, subject, body string }
	ns.RegisterChannel("email", func(ctx context.Context, to, subject, body string) error {
		mu.Lock()
		sent = append(sent, struct{ to, subject, body string }{to, subject, body})
		mu.Unlock()
		return nil
	})

	reports, err := ns.Send(context.Background(), Notification{
		To:       []string{"alice@test.com"},
		Template: "welcome",
		Data:     map[string]any{"Name": "Alice", "App": "TestApp"},
	})
	if err != nil {
		t.Fatalf("Send: %v", err)
	}

	if len(reports) != 1 {
		t.Fatalf("expected 1 report, got %d", len(reports))
	}
	if reports[0].Status != StatusSent {
		t.Errorf("expected sent, got %s", reports[0].Status)
	}

	mu.Lock()
	defer mu.Unlock()
	if len(sent) != 1 {
		t.Fatalf("expected 1 sent, got %d", len(sent))
	}
	if sent[0].subject != "Welcome, Alice!" {
		t.Errorf("expected subject 'Welcome, Alice!', got %q", sent[0].subject)
	}
	if sent[0].body != "Hello Alice, welcome to TestApp." {
		t.Errorf("expected body 'Hello Alice, welcome to TestApp.', got %q", sent[0].body)
	}
}

func TestNotificationMultipleRecipients(t *testing.T) {
	ns := newTestNS()

	var count int64
	ns.RegisterChannel("email", func(ctx context.Context, to, subject, body string) error {
		atomic.AddInt64(&count, 1)
		return nil
	})

	reports, err := ns.Send(context.Background(), Notification{
		To:       []string{"a@test.com", "b@test.com", "c@test.com"},
		Template: "welcome",
		Data:     map[string]any{"Name": "User", "App": "App"},
	})
	if err != nil {
		t.Fatalf("Send: %v", err)
	}

	if len(reports) != 3 {
		t.Errorf("expected 3 reports, got %d", len(reports))
	}
	if atomic.LoadInt64(&count) != 3 {
		t.Errorf("expected 3 deliveries, got %d", count)
	}
}

func TestNotificationChannelOverride(t *testing.T) {
	ns := newTestNS()

	var usedChannel string
	ns.RegisterChannel("sms", func(ctx context.Context, to, subject, body string) error {
		usedChannel = "sms"
		return nil
	})
	ns.RegisterChannel("email", func(ctx context.Context, to, subject, body string) error {
		usedChannel = "email"
		return nil
	})

	ns.Send(context.Background(), Notification{
		To:       []string{"user1"},
		Template: "welcome",
		Data:     map[string]any{"Name": "U", "App": "A"},
		Channel:  "sms",
	})

	if usedChannel != "sms" {
		t.Errorf("expected sms channel, got %s", usedChannel)
	}
}

func TestNotificationUserPreferences(t *testing.T) {
	ns := newTestNS()

	var usedChannel string
	ns.RegisterChannel("push", func(ctx context.Context, to, subject, body string) error {
		usedChannel = "push"
		return nil
	})
	ns.RegisterChannel("email", func(ctx context.Context, to, subject, body string) error {
		usedChannel = "email"
		return nil
	})

	ns.SetPreferences("user1", UserPreferences{Channel: "push"})

	ns.Send(context.Background(), Notification{
		To:       []string{"user1"},
		Template: "welcome",
		Data:     map[string]any{"Name": "U", "App": "A"},
	})

	if usedChannel != "push" {
		t.Errorf("expected push channel from preferences, got %s", usedChannel)
	}

	prefs := ns.Preferences("user1")
	if prefs.Channel != "push" {
		t.Errorf("expected push preference, got %s", prefs.Channel)
	}
}

func TestNotificationRetry(t *testing.T) {
	ns := New(WithRetries(2))
	ns.RegisterTemplate("test", TemplateConfig{Subject: "test", Body: "test"})

	var attempts int64
	ns.RegisterChannel("email", func(ctx context.Context, to, subject, body string) error {
		n := atomic.AddInt64(&attempts, 1)
		if n <= 2 {
			return fmt.Errorf("temporary failure")
		}
		return nil
	})

	reports, _ := ns.Send(context.Background(), Notification{
		To:       []string{"user1"},
		Template: "test",
	})

	if len(reports) != 1 {
		t.Fatalf("expected 1 report, got %d", len(reports))
	}
	if reports[0].Status != StatusSent {
		t.Errorf("expected sent after retry, got %s", reports[0].Status)
	}
	if atomic.LoadInt64(&attempts) != 3 {
		t.Errorf("expected 3 attempts, got %d", attempts)
	}
}

func TestNotificationFailure(t *testing.T) {
	ns := New(WithRetries(0))
	ns.RegisterTemplate("test", TemplateConfig{Subject: "test", Body: "test"})
	ns.RegisterChannel("email", func(ctx context.Context, to, subject, body string) error {
		return fmt.Errorf("permanent failure")
	})

	reports, _ := ns.Send(context.Background(), Notification{
		To:       []string{"user1"},
		Template: "test",
	})

	if len(reports) != 1 {
		t.Fatalf("expected 1 report, got %d", len(reports))
	}
	if reports[0].Status != StatusFailed {
		t.Errorf("expected failed, got %s", reports[0].Status)
	}
}

func TestNotificationHistory(t *testing.T) {
	ns := newTestNS()
	ns.RegisterChannel("email", func(ctx context.Context, to, subject, body string) error {
		return nil
	})

	ns.Send(context.Background(), Notification{
		To:       []string{"alice"},
		Template: "welcome",
		Data:     map[string]any{"Name": "Alice", "App": "App"},
	})
	ns.Send(context.Background(), Notification{
		To:       []string{"alice"},
		Template: "alert",
		Data:     map[string]any{"Title": "Test", "Message": "msg"},
	})
	ns.Send(context.Background(), Notification{
		To:       []string{"bob"},
		Template: "welcome",
		Data:     map[string]any{"Name": "Bob", "App": "App"},
	})

	aliceHistory := ns.History("alice", 0)
	if len(aliceHistory) != 2 {
		t.Errorf("expected 2 history entries for alice, got %d", len(aliceHistory))
	}

	bobHistory := ns.History("bob", 0)
	if len(bobHistory) != 1 {
		t.Errorf("expected 1 history entry for bob, got %d", len(bobHistory))
	}

	allHistory := ns.HistoryAll()
	if len(allHistory) != 3 {
		t.Errorf("expected 3 total history entries, got %d", len(allHistory))
	}
}

func TestNotificationSchedule(t *testing.T) {
	ns := newTestNS()

	var delivered int64
	ns.RegisterChannel("email", func(ctx context.Context, to, subject, body string) error {
		atomic.AddInt64(&delivered, 1)
		return nil
	})

	// Schedule for 50ms from now.
	ns.Schedule(Notification{
		To:       []string{"user1"},
		Template: "welcome",
		Data:     map[string]any{"Name": "Sched", "App": "App"},
	}, time.Now().Add(50*time.Millisecond))

	// Should not be delivered yet.
	time.Sleep(10 * time.Millisecond)
	if atomic.LoadInt64(&delivered) != 0 {
		t.Error("expected no delivery yet")
	}

	// Wait for delivery.
	time.Sleep(100 * time.Millisecond)
	if atomic.LoadInt64(&delivered) != 1 {
		t.Errorf("expected 1 delivery, got %d", delivered)
	}
}

func TestNotificationCancel(t *testing.T) {
	ns := newTestNS()

	var delivered int64
	ns.RegisterChannel("email", func(ctx context.Context, to, subject, body string) error {
		atomic.AddInt64(&delivered, 1)
		return nil
	})

	id := ns.Schedule(Notification{
		To:       []string{"user1"},
		Template: "welcome",
		Data:     map[string]any{"Name": "C", "App": "A"},
	}, time.Now().Add(100*time.Millisecond))

	ns.Cancel(id)
	time.Sleep(150 * time.Millisecond)

	if atomic.LoadInt64(&delivered) != 0 {
		t.Error("expected no delivery after cancel")
	}
}

func TestNotificationEvents(t *testing.T) {
	ns := newTestNS()
	ns.RegisterChannel("email", func(ctx context.Context, to, subject, body string) error {
		return nil
	})

	var sentEvents int64
	ns.On("sent", func(_ any) { atomic.AddInt64(&sentEvents, 1) })

	ns.Send(context.Background(), Notification{
		To:       []string{"user1"},
		Template: "welcome",
		Data:     map[string]any{"Name": "E", "App": "A"},
	})

	if atomic.LoadInt64(&sentEvents) != 1 {
		t.Errorf("expected 1 sent event, got %d", sentEvents)
	}
}

func TestNotificationBatch(t *testing.T) {
	ns := newTestNS()

	var count int64
	ns.RegisterChannel("email", func(ctx context.Context, to, subject, body string) error {
		atomic.AddInt64(&count, 1)
		return nil
	})

	reports, err := ns.SendBatch(context.Background(), []Notification{
		{To: []string{"a"}, Template: "welcome", Data: map[string]any{"Name": "A", "App": "X"}},
		{To: []string{"b"}, Template: "welcome", Data: map[string]any{"Name": "B", "App": "X"}},
	})
	if err != nil {
		t.Fatalf("SendBatch: %v", err)
	}

	if len(reports) != 2 {
		t.Errorf("expected 2 reports, got %d", len(reports))
	}
	if atomic.LoadInt64(&count) != 2 {
		t.Errorf("expected 2 deliveries, got %d", count)
	}
}

func TestNotificationDisabledUser(t *testing.T) {
	ns := newTestNS()
	ns.RegisterChannel("email", func(ctx context.Context, to, subject, body string) error {
		return nil
	})

	ns.SetPreferences("user1", UserPreferences{Disabled: true})

	reports, _ := ns.Send(context.Background(), Notification{
		To:       []string{"user1"},
		Template: "welcome",
		Data:     map[string]any{"Name": "U", "App": "A"},
	})

	if len(reports) != 1 {
		t.Fatalf("expected 1 report, got %d", len(reports))
	}
	if reports[0].Status != StatusFailed {
		t.Errorf("expected failed for disabled user, got %s", reports[0].Status)
	}
}

func TestNotificationUnknownTemplate(t *testing.T) {
	ns := newTestNS()
	ns.RegisterChannel("email", func(ctx context.Context, to, subject, body string) error {
		return nil
	})

	_, err := ns.Send(context.Background(), Notification{
		To:       []string{"user1"},
		Template: "nonexistent",
	})
	if err == nil {
		t.Error("expected error for unknown template")
	}
}

// ─── Found while writing the notification rules (29 Nov 2026) ───

type fakeClock struct {
	mu sync.Mutex
	t  time.Time
}

func (c *fakeClock) now() time.Time  { c.mu.Lock(); defer c.mu.Unlock(); return c.t }
func (c *fakeClock) set(t time.Time) { c.mu.Lock(); c.t = t; c.mu.Unlock() }

func clockedNS(c *fakeClock, got *[]string, mu *sync.Mutex) *NotificationSystem {
	ns := New(WithClock(c.now), WithRetries(0))
	ns.RegisterTemplate("welcome", TemplateConfig{Subject: "Hi", Body: "Hello"})
	ns.RegisterChannel("email", func(ctx context.Context, to, s, b string) error {
		mu.Lock()
		*got = append(*got, to)
		mu.Unlock()
		return nil
	})
	return ns
}

func TestNotificationQuietHoursMessageGoesWhenTheyEnd(t *testing.T) {
	c := &fakeClock{t: time.Date(2026, 11, 29, 23, 0, 0, 0, time.UTC)}
	var got []string
	var mu sync.Mutex
	ns := clockedNS(c, &got, &mu)
	ns.SetPreferences("u", UserPreferences{QuietStart: 22, QuietEnd: 7})
	r, _ := ns.Send(context.Background(), Notification{To: []string{"u"}, Template: "welcome"})
	if r[0].Status != StatusPending || !r[0].DeliverAt.Equal(time.Date(2026, 11, 30, 7, 0, 0, 0, time.UTC)) {
		t.Fatalf("report %+v", r[0])
	}
	c.set(time.Date(2026, 11, 30, 6, 59, 0, 0, time.UTC))
	ns.RunDue(context.Background())
	if len(got) != 0 {
		t.Fatalf("sent during quiet hours: %v", got)
	}
	c.set(time.Date(2026, 11, 30, 7, 0, 0, 0, time.UTC))
	ns.RunDue(context.Background())
	ns.RunDue(context.Background())
	if len(got) != 1 || got[0] != "u" {
		t.Fatalf("want one delivery to u, got %v", got)
	}
}

func TestNotificationScheduleFollowsTheClock(t *testing.T) {
	c := &fakeClock{t: time.Date(2020, 1, 1, 12, 0, 0, 0, time.UTC)}
	var got []string
	var mu sync.Mutex
	ns := clockedNS(c, &got, &mu)
	// One hour ahead by the configured clock; the real clock is years later, so a real-time wait fires at once.
	id := ns.Schedule(Notification{To: []string{"u"}, Template: "welcome"}, c.now().Add(time.Hour))
	time.Sleep(30 * time.Millisecond)
	mu.Lock()
	early := len(got)
	mu.Unlock()
	if early != 0 {
		t.Fatalf("sent before its time")
	}
	c.set(c.now().Add(time.Hour))
	ns.RunDue(context.Background())
	if len(got) != 1 {
		t.Fatalf("want one delivery, got %v", got)
	}
	ns.Cancel(id)
}

// Decision 8, 30 Nov 2026 (BUGS row 287): preferences that set only a channel leave messages on.
func TestPreferencesThatSetOnlyAChannelLeaveMessagesOn(t *testing.T) {
	sent := 0
	ns := newTestNS()
	ns.RegisterChannel("sms", func(ctx context.Context, to, subject, body string) error { sent++; return nil })
	ns.SetPreferences("u", UserPreferences{Channel: "sms"})
	reports, err := ns.Send(context.Background(), Notification{To: []string{"u"}, Template: "welcome"})
	if sent != 1 {
		t.Fatalf("a user who only chose a channel was not sent the message: %+v, %v", reports, err)
	}
}
