package cache

import (
	"math"
	"strings"
	"testing"
	"time"
)

// inTime runs f and fails the test when it does not come back.
func inTime(t *testing.T, what string, f func()) {
	t.Helper()
	done := make(chan struct{})
	go func() { defer close(done); f() }()
	select {
	case <-done:
	case <-time.After(2 * time.Second):
		t.Fatalf("%s: the cache waits for itself", what)
	}
}

// SPEC: "Events enable monitoring: hit rate, eviction patterns". A handler that asks the cache for
// its size waited for ever, and everyone else who used the cache with it.
func TestAHandlerMayUseTheCache(t *testing.T) {
	for _, event := range []string{EventHit, EventMiss, EventSet, EventEvict, EventExpire, "OnEvict"} {
		clock := time.Unix(0, 0)
		var c *Cache[string, int]
		calls := 0
		use := func() {
			calls++
			c.Size()
			c.Keys()
			if calls == 1 {
				c.Set("from the handler", 1)
				c.Get("from the handler")
			}
		}
		opts := Options[string, int]{MaxSize: 1, DefaultTTLMs: 10, Now: func() time.Time { return clock }}
		if event == "OnEvict" {
			opts.OnEvict = func(string, int) { use() }
		}
		c = New(opts)
		if event != "OnEvict" {
			c.On(event, func(EventData[string, int]) { use() })
		}
		inTime(t, event, func() {
			c.Set("a", 1)
			c.Get("a")
			c.Set("b", 2)
			clock = clock.Add(time.Second)
			for _, key := range c.Keys() {
				c.Get(key)
			}
		})
		if calls == 0 {
			t.Errorf("%s was never told", event)
		}
		if c.Size() > 1 {
			t.Errorf("%s: %d entries under a size of 1", event, c.Size())
		}
	}
}

// The events come in the order they came in while the lock was held.
func TestTheOrderOfTheEvents(t *testing.T) {
	clock := time.Unix(0, 0)
	var told []string
	c := New(Options[string, int]{MaxSize: 1, DefaultTTLMs: 10, Now: func() time.Time { return clock },
		OnEvict: func(k string, _ int) { told = append(told, "OnEvict "+k) }})
	for _, event := range []string{EventHit, EventMiss, EventSet, EventEvict, EventExpire} {
		event := event
		c.On(event, func(d EventData[string, int]) { told = append(told, event+" "+d.Key) })
	}
	c.Set("a", 1)
	c.Set("b", 2)
	c.Get("b")
	clock = clock.Add(time.Second)
	c.Get("b")
	want := "set a, set b, OnEvict a, evict a, hit b, expire b, miss b"
	if got := strings.Join(told, ", "); got != want {
		t.Errorf("got %s", got)
	}
}

// A handler that panics leaves the cache usable and inside its size.
func TestAHandlerThatPanics(t *testing.T) {
	c := New(Options[string, int]{MaxSize: 1})
	c.Set("a", 1)
	c.On(EventSet, func(EventData[string, int]) { panic("own") })
	func() {
		defer func() { _ = recover() }()
		c.Set("b", 2)
	}()
	inTime(t, "after a panic", func() {
		if v, ok := c.Get("b"); !ok || v != 2 || c.Size() != 1 {
			t.Errorf("got %v, %v, size %d", v, ok, c.Size())
		}
	})
}

// A time beyond what a duration can hold used to wrap round: 2^64 / 10^6 ms and a little more was
// less than a millisecond.
func TestLongestTimeToLiveIsKept(t *testing.T) {
	for _, ms := range []int{18_446_744_073_710, math.MaxInt64} {
		clock := time.Unix(0, 0)
		c := New(Options[string, int]{DefaultTTLMs: ms, Now: func() time.Time { return clock }})
		c.Set("default", 1)
		c.Set("own", 1, ms)
		clock = clock.Add(24 * time.Hour)
		if !c.Has("default") || !c.Has("own") {
			t.Errorf("a time to live of %d ms ended within a day", ms)
		}
	}
}
