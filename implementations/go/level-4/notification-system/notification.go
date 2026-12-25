// Package notificationsystem provides multi-channel notification delivery with
// templates (text/template), scheduling, user preferences, quiet hours, retry,
// and delivery history. It composes L3 primitives: cache (template/preference
// caching) and store (notification history).
//
// DEVIATION: Uses Go's standard text/template for template rendering instead of
// a custom template system. Uses goroutines and channels for parallel delivery
// and scheduling instead of L3 queue/worker, as this is more idiomatic in Go.
package notificationsystem

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"fmt"
	"html/template"
	"sort"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/cache"
)

// Priority levels for notifications.
type Priority string

const (
	PriorityLow    Priority = "low"
	PriorityNormal Priority = "normal"
	PriorityUrgent Priority = "urgent"
)

// DeliveryStatus describes the outcome of a notification delivery.
type DeliveryStatus string

const (
	StatusSent    DeliveryStatus = "sent"
	StatusFailed  DeliveryStatus = "failed"
	StatusPending DeliveryStatus = "pending"
)

// Notification is a message to be delivered.
type Notification struct {
	To       []string
	Template string
	Data     map[string]any
	Channel  string // override default channel
	Priority Priority
}

// DeliveryReport describes the result of sending a notification.
type DeliveryReport struct {
	ID        string
	To        string
	Channel   string
	Status    DeliveryStatus
	Error     error
	Timestamp time.Time
	// DeliverAt is set for a message held by quiet hours: when it will go.
	DeliverAt time.Time
}

// ChannelFunc is a function that delivers a notification via a specific channel.
// It receives the recipient, rendered subject, and rendered body.
type ChannelFunc func(ctx context.Context, to, subject, body string) error

// TemplateConfig defines a named notification template.
type TemplateConfig struct {
	Subject string // Go template string for subject
	Body    string // Go template string for body
}

// UserPreferences stores per-user notification preferences.
type UserPreferences struct {
	Channel    string // preferred channel
	QuietStart int    // quiet hours start (hour 0-23)
	QuietEnd   int    // quiet hours end (hour 0-23)
	// Disabled turns off every message that is not urgent. It replaced Enabled on 30 Nov 2026: with
	// Enabled, preferences that set only a channel (Enabled left at false, Go's zero value) silently
	// turned the user's messages off.
	Disabled bool
}

// Option configures a NotificationSystem.
type Option func(*NotificationSystem)

// WithDefaultChannel sets the default delivery channel.
func WithDefaultChannel(ch string) Option {
	return func(ns *NotificationSystem) { ns.defaultChannel = ch }
}

// WithDefaultPriority sets the default priority.
func WithDefaultPriority(p Priority) Option {
	return func(ns *NotificationSystem) { ns.defaultPriority = p }
}

// WithRetries sets the delivery retry count (default 3). Less than 0 is 0.
func WithRetries(n int) Option {
	return func(ns *NotificationSystem) { ns.maxRetries = max(n, 0) }
}

// WithRetryDelay sets the wait before the first retry (default 1 s); it is twice as long before each
// next one. Until 25 Dec 2026 there was none, and the tries came at once, one after another.
func WithRetryDelay(d time.Duration) Option {
	return func(ns *NotificationSystem) { ns.retryDelay = d }
}

// WithClock sets the clock (added 29 Nov 2026). Quiet hours are read in the clock's location,
// and Schedule and RunDue measure time by it.
func WithClock(now func() time.Time) Option {
	return func(ns *NotificationSystem) { ns.now = now }
}

// NotificationSystem manages multi-channel notification delivery.
type NotificationSystem struct {
	mu sync.RWMutex

	channels        map[string]ChannelFunc
	templates       map[string]TemplateConfig
	defaultChannel  string
	defaultPriority Priority
	maxRetries      int
	retryDelay      time.Duration

	// User preferences
	preferences map[string]UserPreferences

	// L3 cache for compiled templates
	templateCache *cache.Cache[string, *template.Template]

	// History
	historyMu sync.Mutex
	history   []DeliveryReport

	// Scheduling
	scheduleMu sync.Mutex
	scheduled  map[string]*scheduledNotification
	seq        int

	// Events
	eventMu        sync.RWMutex
	listeners      map[string][]nsListenerEntry
	nextListenerID int

	// Time source (for testing)
	now func() time.Time
}

type nsListenerEntry struct {
	id int
	fn func(any)
}

type scheduledNotification struct {
	ID           string
	Notification Notification
	At           time.Time
	seq          int
	timer        *time.Timer
}

// New creates a NotificationSystem.
func New(opts ...Option) *NotificationSystem {
	ns := &NotificationSystem{
		channels:        make(map[string]ChannelFunc),
		templates:       make(map[string]TemplateConfig),
		defaultChannel:  "email",
		defaultPriority: PriorityNormal,
		maxRetries:      3,
		retryDelay:      time.Second,
		preferences:     make(map[string]UserPreferences),
		templateCache:   cache.New(cache.Options[string, *template.Template]{MaxSize: 1000}),
		scheduled:       make(map[string]*scheduledNotification),
		listeners:       make(map[string][]nsListenerEntry),
		now:             time.Now,
	}
	for _, o := range opts {
		o(ns)
	}
	return ns
}

// RegisterChannel adds a delivery channel.
func (ns *NotificationSystem) RegisterChannel(name string, fn ChannelFunc) {
	ns.mu.Lock()
	defer ns.mu.Unlock()
	ns.channels[name] = fn
}

// RegisterTemplate adds a notification template.
func (ns *NotificationSystem) RegisterTemplate(name string, cfg TemplateConfig) {
	ns.mu.Lock()
	defer ns.mu.Unlock()
	ns.templates[name] = cfg
}

// Send delivers a notification to all recipients.
func (ns *NotificationSystem) Send(ctx context.Context, n Notification) ([]DeliveryReport, error) {
	if len(n.To) == 0 {
		return nil, fmt.Errorf("no recipients")
	}
	if n.Priority == "" {
		n.Priority = ns.defaultPriority
	}

	// Render template.
	subject, body, err := ns.renderTemplate(n.Template, n.Data)
	if err != nil {
		return nil, fmt.Errorf("template render: %w", err)
	}

	var reports []DeliveryReport
	var mu sync.Mutex
	var wg sync.WaitGroup

	for _, to := range n.To {
		to := to
		wg.Add(1)
		go func() {
			defer wg.Done()
			report := ns.deliverToRecipient(ctx, to, n, subject, body)
			mu.Lock()
			reports = append(reports, report)
			mu.Unlock()
		}()
	}

	wg.Wait()
	return reports, nil
}

// SendBatch sends multiple notifications.
func (ns *NotificationSystem) SendBatch(ctx context.Context, notifications []Notification) ([]DeliveryReport, error) {
	var allReports []DeliveryReport
	var mu sync.Mutex
	var wg sync.WaitGroup

	for _, n := range notifications {
		n := n
		wg.Add(1)
		go func() {
			defer wg.Done()
			reports, err := ns.Send(ctx, n)
			if err != nil {
				mu.Lock()
				allReports = append(allReports, DeliveryReport{
					Status:    StatusFailed,
					Error:     err,
					Timestamp: ns.now(),
				})
				mu.Unlock()
				return
			}
			mu.Lock()
			allReports = append(allReports, reports...)
			mu.Unlock()
		}()
	}

	wg.Wait()
	return allReports, nil
}

// Schedule sends a notification at a future time, measured by the clock. Returns a scheduled ID.
// Until 29 Nov 2026 the wait was measured by the real clock whatever WithClock said, and there was
// no way to run what was due by the configured clock.
func (ns *NotificationSystem) Schedule(n Notification, at time.Time) string {
	return ns.scheduleAt(n, at)
}

func (ns *NotificationSystem) scheduleAt(n Notification, at time.Time) string {
	id := generateNID()
	ns.scheduleMu.Lock()
	ns.seq++
	s := &scheduledNotification{ID: id, Notification: n, At: at, seq: ns.seq}
	ns.scheduled[id] = s
	s.timer = time.AfterFunc(at.Sub(ns.now()), func() { ns.runOne(context.Background(), id) })
	ns.scheduleMu.Unlock()
	return id
}

// runOne sends a waiting message once: whichever of its timer and RunDue comes first.
func (ns *NotificationSystem) runOne(ctx context.Context, id string) {
	ns.scheduleMu.Lock()
	s, ok := ns.scheduled[id]
	if ok {
		s.timer.Stop()
		delete(ns.scheduled, id)
	}
	ns.scheduleMu.Unlock()
	if !ok {
		return
	}
	if _, err := ns.Send(ctx, s.Notification); err != nil {
		// Nobody waits for this answer. Until 25 Dec 2026 such a message (its template unknown, say) was
		// gone without a word.
		for _, to := range s.Notification.To {
			ns.record("failed", DeliveryReport{
				ID: generateNID(), To: to, Channel: ns.resolveChannel(to, s.Notification.Channel),
				Status: StatusFailed, Error: err, Timestamp: ns.now(),
			})
		}
	}
}

// record tells the listeners of a delivery and keeps it in the history.
func (ns *NotificationSystem) record(event string, report DeliveryReport) {
	ns.emit(event, report)
	ns.historyMu.Lock()
	ns.history = append(ns.history, report)
	ns.historyMu.Unlock()
}

// RunDue sends every scheduled or held message whose time has come by the clock, in the order
// they were scheduled (added 29 Nov 2026).
func (ns *NotificationSystem) RunDue(ctx context.Context) {
	now := ns.now()
	ns.scheduleMu.Lock()
	var due []*scheduledNotification
	for _, s := range ns.scheduled {
		if !s.At.After(now) {
			due = append(due, s)
		}
	}
	ns.scheduleMu.Unlock()
	sort.Slice(due, func(i, j int) bool { return due[i].seq < due[j].seq })
	for _, s := range due {
		ns.runOne(ctx, s.ID)
	}
}

// Cancel cancels a scheduled notification.
func (ns *NotificationSystem) Cancel(scheduledID string) {
	ns.scheduleMu.Lock()
	if s, ok := ns.scheduled[scheduledID]; ok {
		s.timer.Stop()
		delete(ns.scheduled, scheduledID)
	}
	ns.scheduleMu.Unlock()
}

// History returns delivery history for a user.
func (ns *NotificationSystem) History(userID string, limit int) []DeliveryReport {
	ns.historyMu.Lock()
	defer ns.historyMu.Unlock()

	var reports []DeliveryReport
	for _, r := range ns.history {
		if r.To == userID {
			reports = append(reports, r)
		}
	}

	if limit > 0 && len(reports) > limit {
		reports = reports[len(reports)-limit:]
	}
	return reports
}

// Preferences returns a user's notification preferences.
func (ns *NotificationSystem) Preferences(userID string) UserPreferences {
	ns.mu.RLock()
	defer ns.mu.RUnlock()
	if p, ok := ns.preferences[userID]; ok {
		return p
	}
	return UserPreferences{Channel: ns.defaultChannel}
}

// SetPreferences updates a user's notification preferences.
func (ns *NotificationSystem) SetPreferences(userID string, prefs UserPreferences) {
	ns.mu.Lock()
	defer ns.mu.Unlock()
	ns.preferences[userID] = prefs
}

// On registers an event listener. Returns unsubscribe function.
// Events: "sent", "failed", "bounced", "opened", "clicked"
func (ns *NotificationSystem) On(event string, fn func(any)) func() {
	ns.eventMu.Lock()
	id := ns.nextListenerID
	ns.nextListenerID++
	ns.listeners[event] = append(ns.listeners[event], nsListenerEntry{id: id, fn: fn})
	ns.eventMu.Unlock()
	return func() {
		ns.eventMu.Lock()
		defer ns.eventMu.Unlock()
		ls := ns.listeners[event]
		for i, entry := range ls {
			if entry.id == id {
				ns.listeners[event] = append(ls[:i], ls[i+1:]...)
				break
			}
		}
	}
}

func (ns *NotificationSystem) emit(event string, data any) {
	ns.eventMu.RLock()
	entries := make([]nsListenerEntry, len(ns.listeners[event]))
	copy(entries, ns.listeners[event])
	ns.eventMu.RUnlock()
	for _, entry := range entries {
		func() {
			defer func() { recover() }()
			entry.fn(data)
		}()
	}
}

func (ns *NotificationSystem) deliverToRecipient(ctx context.Context, to string, n Notification, subject, body string) DeliveryReport {
	// Determine channel: explicit override > user preference > default
	channel := ns.resolveChannel(to, n.Channel)

	// Check quiet hours (non-urgent only).
	if n.Priority != PriorityUrgent {
		ns.mu.RLock()
		if prefs, ok := ns.preferences[to]; ok {
			if prefs.Disabled {
				ns.mu.RUnlock()
				return DeliveryReport{
					ID:        generateNID(),
					To:        to,
					Channel:   channel,
					Status:    StatusFailed,
					Error:     fmt.Errorf("notifications disabled for user"),
					Timestamp: ns.now(),
				}
			}
			if ns.isQuietHours(prefs) {
				ns.mu.RUnlock()
				// Held until quiet hours end, then sent. Until 29 Nov 2026 it was reported pending
				// and never sent.
				t := ns.now()
				until := time.Date(t.Year(), t.Month(), t.Day(), prefs.QuietEnd, 0, 0, 0, t.Location())
				if !until.After(t) {
					until = until.AddDate(0, 0, 1)
				}
				held := n
				held.To = []string{to}
				ns.scheduleAt(held, until)
				return DeliveryReport{
					ID:        generateNID(),
					To:        to,
					Channel:   channel,
					Status:    StatusPending,
					Error:     fmt.Errorf("held by quiet hours"),
					Timestamp: t,
					DeliverAt: until,
				}
			}
		}
		ns.mu.RUnlock()
	}

	// Get channel function.
	ns.mu.RLock()
	channelFn, ok := ns.channels[channel]
	ns.mu.RUnlock()
	if !ok {
		report := DeliveryReport{
			ID:        generateNID(),
			To:        to,
			Channel:   channel,
			Status:    StatusFailed,
			Error:     fmt.Errorf("unknown channel %q", channel),
			Timestamp: ns.now(),
		}
		ns.emit("failed", report)
		ns.historyMu.Lock()
		ns.history = append(ns.history, report)
		ns.historyMu.Unlock()
		return report
	}

	// Deliver with retry.
	var lastErr error
	for attempt, wait := 0, ns.retryDelay; attempt <= ns.maxRetries; attempt++ {
		if attempt > 0 && wait > 0 {
			select {
			case <-time.After(wait):
			case <-ctx.Done(): // the caller gave up: the last error is the answer
			}
			if ctx.Err() != nil {
				break
			}
			wait *= 2
		}
		err := func() (retErr error) {
			defer func() {
				if r := recover(); r != nil {
					retErr = fmt.Errorf("channel panic: %v", r)
				}
			}()
			return channelFn(ctx, to, subject, body)
		}()
		if err == nil {
			report := DeliveryReport{
				ID:        generateNID(),
				To:        to,
				Channel:   channel,
				Status:    StatusSent,
				Timestamp: ns.now(),
			}
			ns.emit("sent", report)
			ns.historyMu.Lock()
			ns.history = append(ns.history, report)
			ns.historyMu.Unlock()
			return report
		}
		lastErr = err
	}

	report := DeliveryReport{
		ID:        generateNID(),
		To:        to,
		Channel:   channel,
		Status:    StatusFailed,
		Error:     lastErr,
		Timestamp: ns.now(),
	}
	ns.emit("failed", report)
	ns.historyMu.Lock()
	ns.history = append(ns.history, report)
	ns.historyMu.Unlock()
	return report
}

func (ns *NotificationSystem) resolveChannel(to, override string) string {
	if override != "" {
		return override
	}
	ns.mu.RLock()
	if prefs, ok := ns.preferences[to]; ok && prefs.Channel != "" {
		ns.mu.RUnlock()
		return prefs.Channel
	}
	ns.mu.RUnlock()
	return ns.defaultChannel
}

func (ns *NotificationSystem) isQuietHours(prefs UserPreferences) bool {
	if prefs.QuietStart == prefs.QuietEnd {
		return false
	}
	hour := ns.now().Hour()
	if prefs.QuietStart < prefs.QuietEnd {
		return hour >= prefs.QuietStart && hour < prefs.QuietEnd
	}
	// Wraps midnight: e.g., 22-6
	return hour >= prefs.QuietStart || hour < prefs.QuietEnd
}

func (ns *NotificationSystem) renderTemplate(name string, data map[string]any) (string, string, error) {
	ns.mu.RLock()
	tmplCfg, ok := ns.templates[name]
	ns.mu.RUnlock()
	if !ok {
		return "", "", fmt.Errorf("template %q not found", name)
	}

	renderOne := func(text string) (string, error) {
		// Check cache.
		cacheKey := name + ":" + text
		if cached, ok := ns.templateCache.Get(cacheKey); ok {
			var buf strings.Builder
			if err := cached.Execute(&buf, data); err != nil {
				return "", err
			}
			return buf.String(), nil
		}

		tmpl, err := template.New(name).Parse(text)
		if err != nil {
			return "", err
		}
		ns.templateCache.Set(cacheKey, tmpl)

		var buf strings.Builder
		if err := tmpl.Execute(&buf, data); err != nil {
			return "", err
		}
		return buf.String(), nil
	}

	subject, err := renderOne(tmplCfg.Subject)
	if err != nil {
		return "", "", fmt.Errorf("subject template: %w", err)
	}
	body, err := renderOne(tmplCfg.Body)
	if err != nil {
		return "", "", fmt.Errorf("body template: %w", err)
	}

	return subject, body, nil
}

// HistoryAll returns all delivery history.
func (ns *NotificationSystem) HistoryAll() []DeliveryReport {
	ns.historyMu.Lock()
	defer ns.historyMu.Unlock()
	out := make([]DeliveryReport, len(ns.history))
	copy(out, ns.history)
	return out
}

// PendingScheduled returns the number of pending scheduled notifications.
func (ns *NotificationSystem) PendingScheduled() int {
	ns.scheduleMu.Lock()
	defer ns.scheduleMu.Unlock()
	return len(ns.scheduled)
}

var nidCounter int64

func generateNID() string {
	n := atomic.AddInt64(&nidCounter, 1)
	b := make([]byte, 4)
	rand.Read(b)
	return fmt.Sprintf("n-%d-%s", n, hex.EncodeToString(b))
}
