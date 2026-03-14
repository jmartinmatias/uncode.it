package cache

import (
	"errors"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

func TestGetAndSet(t *testing.T) {
	t.Run("get returns false on miss", func(t *testing.T) {
		c := New[string, int]()
		_, ok := c.Get("missing")
		if ok {
			t.Error("expected miss")
		}
	})

	t.Run("set then get returns value", func(t *testing.T) {
		c := New[string, int]()
		c.Set("a", 42)
		v, ok := c.Get("a")
		if !ok || v != 42 {
			t.Errorf("expected (42, true), got (%v, %v)", v, ok)
		}
	})

	t.Run("set overwrites existing value", func(t *testing.T) {
		c := New[string, int]()
		c.Set("a", 1)
		c.Set("a", 2)
		v, ok := c.Get("a")
		if !ok || v != 2 {
			t.Errorf("expected (2, true), got (%v, %v)", v, ok)
		}
	})
}

func TestHas(t *testing.T) {
	t.Run("has returns false for missing key", func(t *testing.T) {
		c := New[string, int]()
		if c.Has("x") {
			t.Error("expected false")
		}
	})

	t.Run("has returns true for existing key", func(t *testing.T) {
		c := New[string, int]()
		c.Set("x", 1)
		if !c.Has("x") {
			t.Error("expected true")
		}
	})
}

func TestDelete(t *testing.T) {
	t.Run("delete existing key returns true", func(t *testing.T) {
		c := New[string, int]()
		c.Set("a", 1)
		if !c.Delete("a") {
			t.Error("expected true")
		}
		if c.Has("a") {
			t.Error("key should be gone")
		}
	})

	t.Run("delete missing key returns false", func(t *testing.T) {
		c := New[string, int]()
		if c.Delete("nope") {
			t.Error("expected false")
		}
	})
}

func TestClear(t *testing.T) {
	t.Run("clear removes all entries", func(t *testing.T) {
		c := New[string, int]()
		c.Set("a", 1)
		c.Set("b", 2)
		c.Clear()
		if c.Size() != 0 {
			t.Errorf("size = %d, want 0", c.Size())
		}
	})
}

func TestSize(t *testing.T) {
	t.Run("size tracks entries", func(t *testing.T) {
		c := New[string, int]()
		if c.Size() != 0 {
			t.Errorf("initial size = %d", c.Size())
		}
		c.Set("a", 1)
		c.Set("b", 2)
		if c.Size() != 2 {
			t.Errorf("size = %d, want 2", c.Size())
		}
		c.Delete("a")
		if c.Size() != 1 {
			t.Errorf("size = %d, want 1", c.Size())
		}
	})
}

func TestKeys(t *testing.T) {
	t.Run("keys returns all keys in LRU order", func(t *testing.T) {
		c := New[string, int]()
		c.Set("a", 1)
		c.Set("b", 2)
		c.Set("c", 3)
		keys := c.Keys()
		if len(keys) != 3 {
			t.Fatalf("len = %d, want 3", len(keys))
		}
		// Most recent first
		if keys[0] != "c" || keys[1] != "b" || keys[2] != "a" {
			t.Errorf("keys = %v, want [c b a]", keys)
		}
	})
}

func TestEntries(t *testing.T) {
	t.Run("entries returns key-value pairs", func(t *testing.T) {
		c := New[string, int]()
		c.Set("x", 10)
		c.Set("y", 20)
		entries := c.Entries()
		if len(entries) != 2 {
			t.Fatalf("len = %d, want 2", len(entries))
		}
		// Most recent first
		if entries[0].Key != "y" || entries[0].Value != 20 {
			t.Errorf("first = %v", entries[0])
		}
	})
}

func TestTTL(t *testing.T) {
	t.Run("expired item returns miss", func(t *testing.T) {
		c := New[string, int](Options[string, int]{DefaultTTLMs: 50})

		c.Set("a", 1)
		time.Sleep(80 * time.Millisecond)

		_, ok := c.Get("a")
		if ok {
			t.Error("expected miss for expired item")
		}
	})

	t.Run("non-expired item returns hit", func(t *testing.T) {
		c := New[string, int](Options[string, int]{DefaultTTLMs: 200})

		c.Set("a", 1)
		v, ok := c.Get("a")
		if !ok || v != 1 {
			t.Errorf("expected (1, true), got (%v, %v)", v, ok)
		}
	})

	t.Run("per-entry TTL overrides default", func(t *testing.T) {
		c := New[string, int](Options[string, int]{DefaultTTLMs: 500})

		c.Set("short", 1, 50)
		c.Set("long", 2)

		time.Sleep(80 * time.Millisecond)

		_, okShort := c.Get("short")
		_, okLong := c.Get("long")
		if okShort {
			t.Error("short-TTL item should have expired")
		}
		if !okLong {
			t.Error("long-TTL item should still be valid")
		}
	})

	t.Run("has returns false for expired item", func(t *testing.T) {
		c := New[string, int](Options[string, int]{DefaultTTLMs: 50})
		c.Set("a", 1)
		time.Sleep(80 * time.Millisecond)
		if c.Has("a") {
			t.Error("expected false for expired item")
		}
	})
}

func TestLRUEviction(t *testing.T) {
	t.Run("evicts LRU item when maxSize exceeded", func(t *testing.T) {
		c := New[string, int](Options[string, int]{MaxSize: 3})

		c.Set("a", 1)
		c.Set("b", 2)
		c.Set("c", 3)
		c.Set("d", 4) // should evict "a"

		if c.Has("a") {
			t.Error("'a' should have been evicted")
		}
		if c.Size() != 3 {
			t.Errorf("size = %d, want 3", c.Size())
		}
		v, ok := c.Get("d")
		if !ok || v != 4 {
			t.Errorf("expected (4, true), got (%v, %v)", v, ok)
		}
	})

	t.Run("get promotes item preventing eviction", func(t *testing.T) {
		c := New[string, int](Options[string, int]{MaxSize: 3})

		c.Set("a", 1)
		c.Set("b", 2)
		c.Set("c", 3)
		c.Get("a")    // promote "a" — now LRU is "b"
		c.Set("d", 4) // should evict "b" (now LRU)

		if !c.Has("a") {
			t.Error("'a' should still exist after promotion")
		}
		if c.Has("b") {
			t.Error("'b' should have been evicted")
		}
	})
}

func TestOnEvictCallback(t *testing.T) {
	t.Run("onEvict is called on LRU eviction", func(t *testing.T) {
		var evictedKey string
		var evictedVal int
		c := New[string, int](Options[string, int]{
			MaxSize: 2,
			OnEvict: func(k string, v int) {
				evictedKey = k
				evictedVal = v
			},
		})

		c.Set("a", 1)
		c.Set("b", 2)
		c.Set("c", 3) // evicts "a"

		if evictedKey != "a" || evictedVal != 1 {
			t.Errorf("evicted = (%q, %d), want (a, 1)", evictedKey, evictedVal)
		}
	})
}

func TestWrap(t *testing.T) {
	t.Run("wrap caches function results", func(t *testing.T) {
		callCount := 0
		expensive := func(key string) (int, error) {
			callCount++
			return len(key), nil
		}

		c := New[string, int]()
		cached := Wrap(c, expensive)

		v1, err := cached("hello")
		if err != nil || v1 != 5 {
			t.Errorf("expected (5, nil), got (%d, %v)", v1, err)
		}
		v2, err := cached("hello")
		if err != nil || v2 != 5 {
			t.Errorf("expected (5, nil), got (%d, %v)", v2, err)
		}
		if callCount != 1 {
			t.Errorf("expected 1 call, got %d", callCount)
		}
	})

	t.Run("wrap does not cache errors", func(t *testing.T) {
		callCount := 0
		failing := func(key string) (int, error) {
			callCount++
			return 0, errors.New("fail")
		}

		c := New[string, int]()
		cached := Wrap(c, failing)

		_, err1 := cached("x")
		_, err2 := cached("x")
		if err1 == nil || err2 == nil {
			t.Error("expected errors")
		}
		if callCount != 2 {
			t.Errorf("expected 2 calls (no caching on error), got %d", callCount)
		}
	})
}

func TestWrapWithKeyFn(t *testing.T) {
	t.Run("wrapWithKeyFn uses custom key derivation", func(t *testing.T) {
		type Request struct {
			ID   int
			Name string
		}
		callCount := 0
		fn := func(req Request) (string, error) {
			callCount++
			return req.Name, nil
		}

		c := New[int, string]()
		cached := WrapWithKeyFn(c, fn, func(req Request) int { return req.ID })

		v1, _ := cached(Request{ID: 1, Name: "Alice"})
		v2, _ := cached(Request{ID: 1, Name: "Alice"})
		if v1 != "Alice" || v2 != "Alice" {
			t.Errorf("values = (%q, %q)", v1, v2)
		}
		if callCount != 1 {
			t.Errorf("expected 1 call, got %d", callCount)
		}
	})
}

func TestEvents(t *testing.T) {
	t.Run("hit event fires on cache hit", func(t *testing.T) {
		c := New[string, int]()
		var hits []string
		c.On(EventHit, func(data EventData[string, int]) {
			hits = append(hits, data.Key)
		})
		c.Set("a", 1)
		c.Get("a")
		if len(hits) != 1 || hits[0] != "a" {
			t.Errorf("hits = %v", hits)
		}
	})

	t.Run("miss event fires on cache miss", func(t *testing.T) {
		c := New[string, int]()
		var misses []string
		c.On(EventMiss, func(data EventData[string, int]) {
			misses = append(misses, data.Key)
		})
		c.Get("nope")
		if len(misses) != 1 || misses[0] != "nope" {
			t.Errorf("misses = %v", misses)
		}
	})

	t.Run("set event fires on set", func(t *testing.T) {
		c := New[string, int]()
		var sets []string
		c.On(EventSet, func(data EventData[string, int]) {
			sets = append(sets, data.Key)
		})
		c.Set("a", 1)
		c.Set("b", 2)
		if len(sets) != 2 {
			t.Errorf("sets = %v", sets)
		}
	})

	t.Run("evict event fires on LRU eviction", func(t *testing.T) {
		c := New[string, int](Options[string, int]{MaxSize: 2})
		var evictions []string
		c.On(EventEvict, func(data EventData[string, int]) {
			evictions = append(evictions, data.Key)
		})
		c.Set("a", 1)
		c.Set("b", 2)
		c.Set("c", 3) // evicts "a"
		if len(evictions) != 1 || evictions[0] != "a" {
			t.Errorf("evictions = %v", evictions)
		}
	})

	t.Run("expire event fires on lazy expiration", func(t *testing.T) {
		c := New[string, int](Options[string, int]{DefaultTTLMs: 50})
		var expirations []string
		c.On(EventExpire, func(data EventData[string, int]) {
			expirations = append(expirations, data.Key)
		})
		c.Set("a", 1)
		time.Sleep(80 * time.Millisecond)
		c.Get("a") // triggers lazy expiration
		if len(expirations) != 1 || expirations[0] != "a" {
			t.Errorf("expirations = %v", expirations)
		}
	})

	t.Run("unsubscribe stops event delivery", func(t *testing.T) {
		c := New[string, int]()
		count := 0
		unsub := c.On(EventSet, func(data EventData[string, int]) {
			count++
		})
		c.Set("a", 1)
		unsub()
		c.Set("b", 2)
		if count != 1 {
			t.Errorf("count = %d, want 1", count)
		}
	})
}

func TestThreadSafety(t *testing.T) {
	t.Run("concurrent get/set is safe", func(t *testing.T) {
		c := New[int, int](Options[int, int]{MaxSize: 100})
		var wg sync.WaitGroup

		for i := 0; i < 50; i++ {
			wg.Add(2)
			go func(n int) {
				defer wg.Done()
				c.Set(n, n*2)
			}(i)
			go func(n int) {
				defer wg.Done()
				c.Get(n)
			}(i)
		}
		wg.Wait()

		if c.Size() > 100 {
			t.Errorf("size = %d, exceeded maxSize", c.Size())
		}
	})

	t.Run("concurrent operations do not panic", func(t *testing.T) {
		defer func() {
			if r := recover(); r != nil {
				t.Errorf("unexpected panic: %v", r)
			}
		}()

		c := New[string, int](Options[string, int]{MaxSize: 10, DefaultTTLMs: 50})
		var wg sync.WaitGroup

		for i := 0; i < 100; i++ {
			wg.Add(1)
			go func(n int) {
				defer wg.Done()
				key := string(rune('a' + n%26))
				c.Set(key, n)
				c.Get(key)
				c.Has(key)
				c.Delete(key)
				c.Size()
				c.Keys()
			}(i)
		}
		wg.Wait()
	})
}

func TestLRUOrderUpdatedOnSet(t *testing.T) {
	t.Run("set existing key moves to front", func(t *testing.T) {
		c := New[string, int](Options[string, int]{MaxSize: 3})
		c.Set("a", 1)
		c.Set("b", 2)
		c.Set("c", 3)
		c.Set("a", 10)   // move "a" to front
		c.Set("d", 4)    // should evict "b" (now LRU)

		if !c.Has("a") {
			t.Error("'a' should still exist")
		}
		if c.Has("b") {
			t.Error("'b' should have been evicted")
		}
	})
}

func TestNoTTLMeansNoExpiry(t *testing.T) {
	t.Run("items without TTL never expire", func(t *testing.T) {
		c := New[string, int]()
		c.Set("a", 1)
		// No sleep needed — there's no TTL
		v, ok := c.Get("a")
		if !ok || v != 1 {
			t.Errorf("expected (1, true), got (%v, %v)", v, ok)
		}
	})
}

func TestEmptyCache(t *testing.T) {
	t.Run("keys on empty cache returns empty slice", func(t *testing.T) {
		c := New[string, int]()
		keys := c.Keys()
		if len(keys) != 0 {
			t.Errorf("expected empty, got %v", keys)
		}
	})

	t.Run("entries on empty cache returns empty slice", func(t *testing.T) {
		c := New[string, int]()
		entries := c.Entries()
		if len(entries) != 0 {
			t.Errorf("expected empty, got %v", entries)
		}
	})

	t.Run("clear on empty cache does not panic", func(t *testing.T) {
		c := New[string, int]()
		c.Clear()
	})
}

func TestEventHitRateTracking(t *testing.T) {
	t.Run("can track hit rate via events", func(t *testing.T) {
		c := New[string, int]()
		var hits, misses int64
		c.On(EventHit, func(_ EventData[string, int]) { atomic.AddInt64(&hits, 1) })
		c.On(EventMiss, func(_ EventData[string, int]) { atomic.AddInt64(&misses, 1) })

		c.Set("a", 1)
		c.Get("a") // hit
		c.Get("a") // hit
		c.Get("b") // miss

		if hits != 2 {
			t.Errorf("hits = %d, want 2", hits)
		}
		if misses != 1 {
			t.Errorf("misses = %d, want 1", misses)
		}
	})
}

func TestMultipleEvictions(t *testing.T) {
	t.Run("multiple items evicted in order", func(t *testing.T) {
		var evicted []string
		c := New[string, int](Options[string, int]{
			MaxSize: 2,
			OnEvict: func(k string, v int) {
				evicted = append(evicted, k)
			},
		})

		c.Set("a", 1)
		c.Set("b", 2)
		c.Set("c", 3) // evicts "a"
		c.Set("d", 4) // evicts "b"

		if len(evicted) != 2 || evicted[0] != "a" || evicted[1] != "b" {
			t.Errorf("evicted = %v, want [a b]", evicted)
		}
	})
}

func TestGenericTypes(t *testing.T) {
	t.Run("int keys and struct values", func(t *testing.T) {
		type User struct {
			Name string
			Age  int
		}
		c := New[int, User]()
		c.Set(1, User{Name: "Alice", Age: 30})
		v, ok := c.Get(1)
		if !ok || v.Name != "Alice" || v.Age != 30 {
			t.Errorf("expected Alice/30, got %v", v)
		}
	})
}
