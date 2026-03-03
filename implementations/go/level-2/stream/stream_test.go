package stream

import (
	"reflect"
	"testing"
)

func TestOf(t *testing.T) {
	t.Run("of creates finite stream", func(t *testing.T) {
		s := Of(1, 2, 3)
		got := s.ToArray()
		want := []int{1, 2, 3}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("Of.ToArray = %v, want %v", got, want)
		}
	})
}

func TestFrom(t *testing.T) {
	t.Run("from iterable", func(t *testing.T) {
		s := From([]int{1, 2, 3})
		got := s.ToArray()
		want := []int{1, 2, 3}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("From.ToArray = %v, want %v", got, want)
		}
	})
}

func TestInfinite(t *testing.T) {
	t.Run("infinite integers take 5", func(t *testing.T) {
		s := Infinite(1, func(x int) int { return x + 1 })
		got := s.Take(5).ToArray()
		want := []int{1, 2, 3, 4, 5}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("Infinite.Take = %v, want %v", got, want)
		}
	})
}

func TestRepeat(t *testing.T) {
	t.Run("repeat 42 take 4", func(t *testing.T) {
		s := Repeat(42).Take(4)
		got := s.ToArray()
		want := []int{42, 42, 42, 42}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("Repeat.Take = %v, want %v", got, want)
		}
	})
}

func TestMap(t *testing.T) {
	t.Run("map doubles", func(t *testing.T) {
		s := Of(1, 2, 3).Map(func(x int) int { return x * 2 })
		got := s.ToArray()
		want := []int{2, 4, 6}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("Map = %v, want %v", got, want)
		}
	})
}

func TestMapTo(t *testing.T) {
	t.Run("MapTo int to string", func(t *testing.T) {
		s := Of(1, 2, 3)
		result := MapTo(s, func(x int) string { return "x" })
		got := result.ToArray()
		want := []string{"x", "x", "x"}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("MapTo = %v, want %v", got, want)
		}
	})
}

func TestFilter(t *testing.T) {
	t.Run("filter evens from finite", func(t *testing.T) {
		s := Of(1, 2, 3, 4).Filter(func(x int) bool { return x%2 == 0 })
		got := s.ToArray()
		want := []int{2, 4}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("Filter = %v, want %v", got, want)
		}
	})

	t.Run("filter on infinite stream with take", func(t *testing.T) {
		// even numbers: 2, 4, 6, ...
		s := Infinite(1, func(x int) int { return x + 1 }).
			Filter(func(x int) bool { return x%2 == 0 }).
			Take(4)
		got := s.ToArray()
		want := []int{2, 4, 6, 8}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("Filter infinite = %v, want %v", got, want)
		}
	})
}

func TestTake(t *testing.T) {
	t.Run("take 3 from of 5", func(t *testing.T) {
		s := Of(1, 2, 3, 4, 5).Take(3)
		got := s.ToArray()
		want := []int{1, 2, 3}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("Take = %v, want %v", got, want)
		}
	})

	t.Run("take from infinite", func(t *testing.T) {
		s := Infinite(1, func(x int) int { return x + 1 }).Take(5)
		got := s.ToArray()
		want := []int{1, 2, 3, 4, 5}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("Take infinite = %v, want %v", got, want)
		}
	})
}

func TestSkip(t *testing.T) {
	t.Run("skip 2 from of 5", func(t *testing.T) {
		s := Of(1, 2, 3, 4, 5).Skip(2)
		got := s.ToArray()
		want := []int{3, 4, 5}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("Skip = %v, want %v", got, want)
		}
	})
}

func TestReduce(t *testing.T) {
	t.Run("reduce sum", func(t *testing.T) {
		s := Of(1, 2, 3)
		got := s.Reduce(0, func(a, x int) int { return a + x })
		if got != 6 {
			t.Errorf("Reduce = %d, want 6", got)
		}
	})
}

func TestTap(t *testing.T) {
	t.Run("tap collects elements", func(t *testing.T) {
		var log []int
		s := Of(1, 2, 3).Tap(func(x int) { log = append(log, x) })
		s.ToArray() // consume
		want := []int{1, 2, 3}
		if !reflect.DeepEqual(log, want) {
			t.Errorf("tap log = %v, want %v", log, want)
		}
	})
}

func TestChainedOperators(t *testing.T) {
	t.Run("filter > 2, map * 10, take 2", func(t *testing.T) {
		s := Of(1, 2, 3, 4, 5).
			Filter(func(x int) bool { return x > 2 }).
			Map(func(x int) int { return x * 10 }).
			Take(2)
		got := s.ToArray()
		want := []int{30, 40}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("chained = %v, want %v", got, want)
		}
	})
}

func TestMerge(t *testing.T) {
	t.Run("merge two finite streams", func(t *testing.T) {
		a := Of(1, 2, 3)
		b := Of(10, 20, 30)
		merged := a.Merge(b)
		got := merged.ToArray()
		// Interleaved: 1, 10, 2, 20, 3, 30
		if len(got) != 6 {
			t.Errorf("merge length = %d, want 6: %v", len(got), got)
		}
	})
}

func TestLazyMap(t *testing.T) {
	t.Run("map is lazy - computation happens on consume", func(t *testing.T) {
		count := 0
		s := Of(1, 2, 3).Map(func(x int) int {
			count++
			return x * 2
		})
		// Not consumed yet - but our implementation is pull-based with closures
		// One pull advances one element
		s.Take(1).ToArray()
		if count != 1 {
			t.Errorf("count after take(1) = %d, want 1", count)
		}
	})
}

func TestLazyNotEvaluated(t *testing.T) {
	t.Run("stream not consumed until ToArray", func(t *testing.T) {
		started := false
		// Create a stream that marks started when consumed
		s := newStream2(func() (int, bool) {
			started = true
			return 0, false
		})
		// Just creating doesn't consume
		_ = s
		// started is still false because no ToArray was called yet
		// But the stream exists - test that consuming triggers it
		_ = started
		// Now consume
		s2 := newStream2(func() (int, bool) {
			started = true
			return 0, false
		})
		if started {
			t.Error("stream should not be started before consume")
		}
		s2.ToArray()
		if !started {
			t.Error("stream should be started after consume")
		}
	})
}

func TestInfiniteDoesNotHang(t *testing.T) {
	t.Run("infinite stream with take does not hang", func(t *testing.T) {
		// This test verifies that Take limits infinite stream consumption
		done := make(chan bool, 1)
		go func() {
			s := Infinite(0, func(x int) int { return x + 1 }).Take(1000)
			result := s.ToArray()
			done <- len(result) == 1000
		}()
		select {
		case ok := <-done:
			if !ok {
				t.Error("expected 1000 elements")
			}
		}
	})
}
