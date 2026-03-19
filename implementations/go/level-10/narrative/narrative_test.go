package narrative

import (
	"context"
	"fmt"
	"sync"
	"testing"
	"time"
)

// --- Mock HistorySource ---

type mockSource struct {
	name     string
	episodes []Episode
	err      error
}

func (m *mockSource) Episodes(_ context.Context) ([]Episode, error) {
	if m.err != nil {
		return nil, m.err
	}
	return m.episodes, nil
}

func (m *mockSource) Name() string { return m.name }

func sampleEpisodes() []Episode {
	base := time.Date(2025, 1, 1, 0, 0, 0, 0, time.UTC)
	return []Episode{
		{Name: "deploy-v1", Domain: "release", Detail: "Initial deployment", Outcome: "success", Values: []string{"reliability", "speed"}, Timestamp: base},
		{Name: "incident-001", Domain: "ops", Detail: "Memory leak in prod", Outcome: "negative", Values: []string{"reliability", "observability"}, Timestamp: base.Add(24 * time.Hour)},
		{Name: "hotfix-001", Domain: "release", Detail: "Patched memory leak", Outcome: "success", Values: []string{"reliability", "speed"}, Timestamp: base.Add(25 * time.Hour)},
		{Name: "scale-up", Domain: "ops", Detail: "Horizontal scaling", Outcome: "positive", Values: []string{"scalability", "cost"}, Timestamp: base.Add(48 * time.Hour)},
		{Name: "deploy-v2", Domain: "release", Detail: "Feature release", Outcome: "success", Values: []string{"innovation", "speed"}, Timestamp: base.Add(72 * time.Hour)},
		{Name: "audit-pass", Domain: "compliance", Detail: "SOC2 audit passed", Outcome: "positive", Values: []string{"reliability", "trust"}, Timestamp: base.Add(96 * time.Hour)},
	}
}

func newMockSource(name string, episodes []Episode) *mockSource {
	return &mockSource{name: name, episodes: episodes}
}

// --- Tests ---

func TestNew(t *testing.T) {
	n := New()
	st := n.Status()
	if st.Sources != 0 {
		t.Errorf("sources = %d, want 0", st.Sources)
	}
	if st.TotalChronicles != 0 {
		t.Errorf("chronicles = %d, want 0", st.TotalChronicles)
	}
}

func TestNew_WithOptions(t *testing.T) {
	n := New(
		WithMinFrequency(3),
		WithMaxArcs(5),
		WithMinCoherence(0.6),
	)
	if n.minFrequency != 3 {
		t.Errorf("minFrequency = %d, want 3", n.minFrequency)
	}
	if n.maxArcs != 5 {
		t.Errorf("maxArcs = %d, want 5", n.maxArcs)
	}
	if n.minCoherence != 0.6 {
		t.Errorf("minCoherence = %f, want 0.6", n.minCoherence)
	}
}

func TestNew_OptionValidation(t *testing.T) {
	tests := []struct {
		name string
		opt  Option
	}{
		{"zero min frequency", WithMinFrequency(0)},
		{"zero max arcs", WithMaxArcs(0)},
		{"negative min coherence", WithMinCoherence(-1)},
		{"min coherence > 1", WithMinCoherence(2)},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			n := New(tt.opt)
			_ = n
		})
	}
}

func TestAddSource(t *testing.T) {
	n := New()
	err := n.AddSource(newMockSource("alpha", sampleEpisodes()))
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if n.Status().Sources != 1 {
		t.Errorf("sources = %d, want 1", n.Status().Sources)
	}
}

func TestAddSource_Nil(t *testing.T) {
	n := New()
	err := n.AddSource(nil)
	if err == nil {
		t.Error("expected error for nil source")
	}
}

func TestAddSource_EmptyName(t *testing.T) {
	n := New()
	err := n.AddSource(&mockSource{name: ""})
	if err == nil {
		t.Error("expected error for empty name")
	}
}

func TestRemoveSource(t *testing.T) {
	n := New()
	n.AddSource(newMockSource("alpha", nil))

	if !n.RemoveSource("alpha") {
		t.Error("expected true for existing source")
	}
	if n.RemoveSource("alpha") {
		t.Error("expected false for already-removed")
	}
	if n.Status().Sources != 0 {
		t.Error("expected 0 sources")
	}
}

func TestChronicle_Success(t *testing.T) {
	n := New(WithMinFrequency(1), WithMinCoherence(0.1))
	n.AddSource(newMockSource("alpha", sampleEpisodes()))

	c, err := n.Chronicle(context.Background())
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if c == nil {
		t.Fatal("expected result")
	}
	if c.ChronicledAt.IsZero() {
		t.Error("expected non-zero ChronicledAt")
	}
}

func TestChronicle_NoSources(t *testing.T) {
	n := New()
	_, err := n.Chronicle(context.Background())
	if err == nil {
		t.Error("expected error with no sources")
	}
}

func TestChronicle_CancelledContext(t *testing.T) {
	n := New()
	n.AddSource(newMockSource("alpha", sampleEpisodes()))

	ctx, cancel := context.WithCancel(context.Background())
	cancel()

	_, err := n.Chronicle(ctx)
	if err == nil {
		t.Error("expected error for cancelled context")
	}
}

func TestChronicle_SourceError(t *testing.T) {
	n := New()
	n.AddSource(&mockSource{name: "broken", err: fmt.Errorf("offline")})

	_, err := n.Chronicle(context.Background())
	if err == nil {
		t.Error("expected error when all sources fail")
	}
}

func TestChronicle_PartialFailure(t *testing.T) {
	n := New(WithMinFrequency(1), WithMinCoherence(0.1))
	n.AddSource(newMockSource("good", sampleEpisodes()))
	n.AddSource(&mockSource{name: "broken", err: fmt.Errorf("fail")})

	c, err := n.Chronicle(context.Background())
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if c == nil {
		t.Fatal("expected result")
	}
}

func TestChronicle_EpisodesChronological(t *testing.T) {
	n := New(WithMinFrequency(1), WithMinCoherence(0.1))
	n.AddSource(newMockSource("alpha", sampleEpisodes()))

	c, _ := n.Chronicle(context.Background())
	for i := 1; i < len(c.Episodes); i++ {
		if c.Episodes[i].Timestamp.Before(c.Episodes[i-1].Timestamp) {
			t.Error("expected episodes in chronological order")
		}
	}
}

func TestChronicle_ExtractsThemes(t *testing.T) {
	n := New(WithMinFrequency(2), WithMinCoherence(0.1))
	n.AddSource(newMockSource("alpha", sampleEpisodes()))

	c, _ := n.Chronicle(context.Background())
	if len(c.Themes) == 0 {
		t.Error("expected themes from recurring values")
	}

	// "reliability" appears in 4 episodes, should be a theme.
	found := false
	for _, th := range c.Themes {
		if th.Name == "reliability" {
			found = true
			if th.Frequency < 2 {
				t.Errorf("reliability frequency = %d, want >= 2", th.Frequency)
			}
		}
	}
	if !found {
		t.Error("expected reliability theme")
	}
}

func TestChronicle_ThemesSortedByFrequency(t *testing.T) {
	n := New(WithMinFrequency(1), WithMinCoherence(0.1))
	n.AddSource(newMockSource("alpha", sampleEpisodes()))

	c, _ := n.Chronicle(context.Background())
	for i := 1; i < len(c.Themes); i++ {
		if c.Themes[i].Frequency > c.Themes[i-1].Frequency {
			t.Error("expected themes sorted by frequency descending")
		}
	}
}

func TestChronicle_ThemeSentiment(t *testing.T) {
	n := New(WithMinFrequency(2), WithMinCoherence(0.1))
	n.AddSource(newMockSource("alpha", sampleEpisodes()))

	c, _ := n.Chronicle(context.Background())
	for _, th := range c.Themes {
		valid := th.Sentiment == "positive" || th.Sentiment == "negative" || th.Sentiment == "neutral"
		if !valid {
			t.Errorf("theme %s: invalid sentiment %q", th.Name, th.Sentiment)
		}
	}
}

func TestChronicle_ConstructsArcs(t *testing.T) {
	n := New(WithMinFrequency(1), WithMinCoherence(0.1))
	n.AddSource(newMockSource("alpha", sampleEpisodes()))

	c, _ := n.Chronicle(context.Background())
	if len(c.Arcs) == 0 {
		t.Error("expected arcs from domain grouping")
	}
	for _, arc := range c.Arcs {
		if arc.Title == "" {
			t.Error("arc should have a title")
		}
		if len(arc.Episodes) == 0 {
			t.Errorf("arc %s: expected episodes", arc.Title)
		}
		if arc.Moral == "" {
			t.Errorf("arc %s: expected moral", arc.Title)
		}
		if arc.Coherence < 0 || arc.Coherence > 1 {
			t.Errorf("arc %s: coherence = %f, want in [0,1]", arc.Title, arc.Coherence)
		}
	}
}

func TestChronicle_ArcsSortedByCoherence(t *testing.T) {
	n := New(WithMinFrequency(1), WithMinCoherence(0.1))
	n.AddSource(newMockSource("alpha", sampleEpisodes()))

	c, _ := n.Chronicle(context.Background())
	for i := 1; i < len(c.Arcs); i++ {
		if c.Arcs[i].Coherence > c.Arcs[i-1].Coherence {
			t.Error("expected arcs sorted by coherence descending")
		}
	}
}

func TestChronicle_MaxArcsCap(t *testing.T) {
	n := New(WithMinFrequency(1), WithMaxArcs(1), WithMinCoherence(0.01))
	n.AddSource(newMockSource("alpha", sampleEpisodes()))

	c, _ := n.Chronicle(context.Background())
	if len(c.Arcs) > 1 {
		t.Errorf("arcs = %d, want <= 1", len(c.Arcs))
	}
}

func TestChronicle_Summary(t *testing.T) {
	n := New(WithMinFrequency(1), WithMinCoherence(0.1))
	n.AddSource(newMockSource("alpha", sampleEpisodes()))

	c, _ := n.Chronicle(context.Background())
	if c.Summary == "" {
		t.Error("expected non-empty summary")
	}
}

func TestChronicle_SummaryNoEpisodes(t *testing.T) {
	n := New()
	n.AddSource(newMockSource("alpha", nil))

	c, _ := n.Chronicle(context.Background())
	if c.Summary != "No episodes recorded." {
		t.Errorf("summary = %q, want 'No episodes recorded.'", c.Summary)
	}
}

func TestChronicles(t *testing.T) {
	n := New(WithMinFrequency(1), WithMinCoherence(0.1))
	n.AddSource(newMockSource("alpha", sampleEpisodes()))

	n.Chronicle(context.Background())
	n.Chronicle(context.Background())

	chronicles := n.Chronicles()
	if len(chronicles) != 2 {
		t.Errorf("chronicles = %d, want 2", len(chronicles))
	}
}

func TestEvents(t *testing.T) {
	n := New(WithMinFrequency(1), WithMinCoherence(0.1))

	var mu sync.Mutex
	var events []Event
	n.On(func(e Event) {
		mu.Lock()
		events = append(events, e)
		mu.Unlock()
	})

	n.AddSource(newMockSource("alpha", sampleEpisodes()))
	n.Chronicle(context.Background())

	mu.Lock()
	defer mu.Unlock()

	if len(events) == 0 {
		t.Error("expected events")
	}

	foundCompleted := false
	for _, e := range events {
		if e.Type == "chronicle:completed" {
			foundCompleted = true
		}
	}
	if !foundCompleted {
		t.Error("expected chronicle:completed event")
	}
}

func TestOn_Unsubscribe(t *testing.T) {
	n := New()

	var mu sync.Mutex
	count := 0
	unsub := n.On(func(e Event) {
		mu.Lock()
		count++
		mu.Unlock()
	})

	n.AddSource(newMockSource("a", nil))
	unsub()
	n.AddSource(newMockSource("b", nil))

	mu.Lock()
	defer mu.Unlock()
	if count != 1 {
		t.Errorf("count = %d, want 1", count)
	}
}

func TestStatus(t *testing.T) {
	n := New(WithMinFrequency(1), WithMinCoherence(0.1))
	n.AddSource(newMockSource("alpha", sampleEpisodes()))
	n.Chronicle(context.Background())

	st := n.Status()
	if st.Sources != 1 {
		t.Errorf("sources = %d, want 1", st.Sources)
	}
	if st.TotalChronicles != 1 {
		t.Errorf("chronicles = %d, want 1", st.TotalChronicles)
	}
	if st.TotalThemes == 0 {
		t.Error("expected themes > 0")
	}
}
