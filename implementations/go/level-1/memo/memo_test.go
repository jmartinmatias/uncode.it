package memo

import (
	"testing"
)

func TestMemo(t *testing.T) {
	t.Run("S1: caches result — fn called only once", func(t *testing.T) {
		count := 0
		fn := Memo(func(x int) int { count++; return x * 2 })
		fn.Call(5)
		fn.Call(5)
		if count != 1 {
			t.Errorf("count = %d, want 1", count)
		}
	})

	t.Run("S2: returns correct result", func(t *testing.T) {
		fn := Memo(func(x int) int { return x * 2 })
		if got := fn.Call(5); got != 10 {
			t.Errorf("got %d, want 10", got)
		}
		if got := fn.Call(5); got != 10 {
			t.Errorf("got %d, want 10 (cached)", got)
		}
	})

	t.Run("S3: different inputs cached separately", func(t *testing.T) {
		count := 0
		fn := Memo(func(x int) int { count++; return x * 2 })
		fn.Call(5)
		fn.Call(6)
		if count != 2 {
			t.Errorf("count = %d, want 2", count)
		}
	})

	t.Run("S5: cache is per-instance", func(t *testing.T) {
		fn1 := Memo(func(x int) int { return x * 2 })
		fn2 := Memo(func(x int) int { return x * 2 })
		fn1.Call(5)
		cache2 := fn2.Cache()
		if _, ok := cache2[5]; ok {
			t.Error("fn2 cache should not have fn1's entry")
		}
	})

	t.Run("S6: clear invalidates cache", func(t *testing.T) {
		count := 0
		fn := Memo(func(x int) int { count++; return x * 2 })
		fn.Call(5)
		fn.Clear()
		fn.Call(5)
		if count != 2 {
			t.Errorf("count = %d, want 2 after clear", count)
		}
	})

	t.Run("S9: composable — pipe-like usage", func(t *testing.T) {
		expensive := Memo(func(x int) int { return x * 2 })
		// pipe: x + 1, then expensive
		pipe := func(x int) int { return expensive.Call(x + 1) }
		got := pipe(5)
		if got != 12 {
			t.Errorf("got %d, want 12", got)
		}
	})

	t.Run("S12: fn returning zero value is still cached", func(t *testing.T) {
		count := 0
		fn := Memo(func(x int) int { count++; return 0 })
		fn.Call(1)
		fn.Call(1)
		if count != 1 {
			t.Errorf("count = %d, want 1 (zero value should be cached)", count)
		}
	})
}

func TestMemoWithNilPointer(t *testing.T) {
	t.Run("S7: nil pointer as input", func(t *testing.T) {
		fn := Memo(func(x *int) string {
			if x == nil {
				return "null"
			}
			return "other"
		})
		got := fn.Call(nil)
		if got != "null" {
			t.Errorf("got %q, want null", got)
		}
		got2 := fn.Call(nil)
		if got2 != "null" {
			t.Errorf("got %q, want null (cached)", got2)
		}
	})
}

func TestMemoWithKeyFn(t *testing.T) {
	t.Run("S4: custom key function by id", func(t *testing.T) {
		type obj struct {
			ID int
			X  int
		}
		fn := MemoKey(
			func(o obj) int { return o.X * 2 },
			func(o obj) string { return DefaultKeyFn(o.ID) },
		)
		// First call with id=1, x=5 → 10
		got := fn.Call(obj{1, 5})
		if got != 10 {
			t.Errorf("got %d, want 10", got)
		}
		// Second call with same id=1 but different x → should still return 10 (cached by id)
		got2 := fn.Call(obj{1, 99})
		if got2 != 10 {
			t.Errorf("got %d, want 10 (cached by id)", got2)
		}
	})

	t.Run("S8: object input with default JSON key", func(t *testing.T) {
		type obj struct{ A, B int }
		fn := MemoKey(
			func(o obj) int { return o.A + o.B },
			func(o obj) string { return DefaultKeyFn(o) },
		)
		got1 := fn.Call(obj{1, 2})
		got2 := fn.Call(obj{1, 2})
		if got1 != 3 || got2 != 3 {
			t.Errorf("got %d, %d, want 3, 3", got1, got2)
		}
	})
}

func TestMemoMaxSize(t *testing.T) {
	t.Run("S10: maxSize LRU eviction", func(t *testing.T) {
		count := 0
		fn := Memo(func(x int) int { count++; return x * 2 }, 2)
		fn.Call(1) // count=1, cache: {1}
		fn.Call(2) // count=2, cache: {1,2}
		fn.Call(3) // count=3, cache: {2,3}, 1 evicted
		// Now fn.Call(1) should recompute since it was evicted
		countBefore := count
		fn.Call(1)
		if count != countBefore+1 {
			t.Errorf("expected recompute after eviction: count=%d, want %d", count, countBefore+1)
		}
	})
}
