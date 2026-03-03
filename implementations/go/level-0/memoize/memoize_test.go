package memoize

import (
	"fmt"
	"testing"
)

func TestMemoize(t *testing.T) {
	t.Run("S1: Caches result", func(t *testing.T) {
		callCount := 0
		fn := func(args ...any) any {
			callCount++
			return args[0].(int) * 2
		}
		mfn := Memoize(fn)

		if got := mfn(5); got != 10 {
			t.Errorf("mfn(5) = %v, want 10", got)
		}
		if callCount != 1 {
			t.Errorf("callCount = %d, want 1 after first call", callCount)
		}

		if got := mfn(5); got != 10 {
			t.Errorf("mfn(5) second call = %v, want 10", got)
		}
		if callCount != 1 {
			t.Errorf("callCount = %d, want still 1 after cached call", callCount)
		}
	})

	t.Run("S2: Different args — different cache entries", func(t *testing.T) {
		fn := func(args ...any) any {
			return args[0].(int) * 2
		}
		mfn := Memoize(fn)

		if got := mfn(5); got != 10 {
			t.Errorf("mfn(5) = %v, want 10", got)
		}
		if got := mfn(6); got != 12 {
			t.Errorf("mfn(6) = %v, want 12", got)
		}
	})

	t.Run("S3: Same interface — multi-arg", func(t *testing.T) {
		add := func(args ...any) any {
			return args[0].(int) + args[1].(int)
		}
		mfn := Memoize(add)
		if got := mfn(5, 3); got != 8 {
			t.Errorf("mfn(5, 3) = %v, want 8", got)
		}
	})

	t.Run("S4: maxSize eviction — LRU", func(t *testing.T) {
		callCount := 0
		fn := func(args ...any) any {
			callCount++
			return args[0].(int) * 2
		}
		mfn := Memoize(fn, Options{MaxSize: 2})

		mfn(1) // callCount=1, cache: {1}
		mfn(2) // callCount=2, cache: {1, 2}
		mfn(3) // callCount=3, cache: {2, 3} (1 evicted)

		prevCount := callCount
		mfn(1) // should recompute since 1 was evicted
		if callCount != prevCount+1 {
			t.Errorf("mfn(1) after eviction: callCount = %d, want %d", callCount, prevCount+1)
		}
	})

	t.Run("S5: Custom keyFn", func(t *testing.T) {
		callCount := 0
		fn := func(args ...any) any {
			callCount++
			return args[0].(map[string]any)["value"]
		}
		keyFn := func(args ...any) string {
			m := args[0].(map[string]any)
			return fmt.Sprintf("%v", m["id"])
		}
		mfn := Memoize(fn, Options{KeyFn: keyFn})

		// Same id, different name — should use same cache entry
		mfn(map[string]any{"id": 1, "value": "a"})
		if callCount != 1 {
			t.Errorf("callCount = %d, want 1", callCount)
		}
		mfn(map[string]any{"id": 1, "value": "b"})
		if callCount != 1 {
			t.Errorf("callCount = %d after same id: want still 1", callCount)
		}
	})

	t.Run("S6: No maxSize = unlimited", func(t *testing.T) {
		fn := func(args ...any) any { return args[0] }
		mfn := Memoize(fn)
		for i := 0; i < 100; i++ {
			mfn(i)
		}
		// All entries should be cached (no eviction)
		callCount := 0
		countFn := func(args ...any) any { callCount++; return args[0] }
		mfn2 := Memoize(countFn)
		for i := 0; i < 10; i++ {
			mfn2(i)
		}
		// Call same values again — should all be cached
		for i := 0; i < 10; i++ {
			mfn2(i)
		}
		if callCount != 10 {
			t.Errorf("callCount = %d, want 10 (no extra calls for cached entries)", callCount)
		}
	})

	t.Run("S8: Preserves errors — does not cache panics", func(t *testing.T) {
		callCount := 0
		fn := func(args ...any) any {
			callCount++
			x := args[0].(int)
			if x < 0 {
				panic("negative input")
			}
			return x * 2
		}
		mfn := Memoize(fn)

		// First call with valid input
		if got := mfn(5); got != 10 {
			t.Errorf("mfn(5) = %v, want 10", got)
		}

		// Panicking call — should propagate and NOT cache
		func() {
			defer func() {
				if r := recover(); r == nil {
					t.Errorf("Expected panic for negative input")
				}
			}()
			_ = mfn(-1)
		}()

		// Calling again after panic should re-execute fn (not return cached error)
		// Since we don't cache on panic, callCount should increase on retry
		prevCount := callCount
		func() {
			defer func() { recover() }()
			_ = mfn(-1)
		}()
		if callCount != prevCount+1 {
			t.Errorf("After panic: expected re-execution, callCount = %d, want %d", callCount, prevCount+1)
		}
	})
}
