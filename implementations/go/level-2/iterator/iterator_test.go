package iterator

import (
	"reflect"
	"testing"
)

func TestFrom(t *testing.T) {
	t.Run("from array", func(t *testing.T) {
		it := From([]int{1, 2, 3})
		got := it.ToArray()
		want := []int{1, 2, 3}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("ToArray = %v, want %v", got, want)
		}
	})

	t.Run("from empty", func(t *testing.T) {
		it := From([]int{})
		got := it.ToArray()
		if len(got) != 0 {
			t.Errorf("expected empty, got %v", got)
		}
	})
}

func TestRange(t *testing.T) {
	t.Run("range 1 to 5", func(t *testing.T) {
		it := Range(1, 5)
		got := it.ToArray()
		want := []int{1, 2, 3, 4}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("Range = %v, want %v", got, want)
		}
	})

	t.Run("range with step 3", func(t *testing.T) {
		it := Range(0, 10, 3)
		got := it.ToArray()
		want := []int{0, 3, 6, 9}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("Range with step = %v, want %v", got, want)
		}
	})
}

func TestRepeat(t *testing.T) {
	t.Run("repeat x take 4", func(t *testing.T) {
		it := Repeat("x").Take(4)
		got := it.ToArray()
		want := []string{"x", "x", "x", "x"}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("Repeat.Take = %v, want %v", got, want)
		}
	})
}

func TestGenerate(t *testing.T) {
	t.Run("generate infinite fibonacci", func(t *testing.T) {
		// Each state is [a, b], next state is [b, a+b]
		type pair = [2]int
		it := Generate(pair{0, 1}, func(s pair) pair {
			return pair{s[1], s[0] + s[1]}
		})
		// Map to first element and take 7
		result := MapTo(it.Take(7), func(s pair) int { return s[0] })
		got := result.ToArray()
		want := []int{0, 1, 1, 2, 3, 5, 8}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("Fibonacci = %v, want %v", got, want)
		}
	})
}

func TestMap(t *testing.T) {
	t.Run("map doubles", func(t *testing.T) {
		it := From([]int{1, 2, 3}).Map(func(x int) int { return x * 2 })
		got := it.ToArray()
		want := []int{2, 4, 6}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("Map = %v, want %v", got, want)
		}
	})
}

func TestMapLazy(t *testing.T) {
	t.Run("map is lazy - only evaluates on demand", func(t *testing.T) {
		count := 0
		it := Range(1, 100).Map(func(x int) int {
			count++
			return x * 2
		})
		it.Next() // consume one
		if count != 1 {
			t.Errorf("count = %d, want 1 (lazy evaluation)", count)
		}
	})
}

func TestFilter(t *testing.T) {
	t.Run("filter evens", func(t *testing.T) {
		it := Range(1, 10).Filter(func(x int) bool { return x%2 == 0 })
		got := it.ToArray()
		want := []int{2, 4, 6, 8}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("Filter = %v, want %v", got, want)
		}
	})
}

func TestFilterLazy(t *testing.T) {
	t.Run("filter is lazy", func(t *testing.T) {
		// filter over 1..10, only consume first filtered element
		it := Range(1, 10).Filter(func(x int) bool { return x%2 == 0 })
		r := it.Next()
		if r.Done || r.Value != 2 {
			t.Errorf("first even = %v (done=%v), want 2", r.Value, r.Done)
		}
	})
}

func TestTake(t *testing.T) {
	t.Run("take first 5 from infinite", func(t *testing.T) {
		it := Range(1, 1<<30).Take(5)
		got := it.ToArray()
		want := []int{1, 2, 3, 4, 5}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("Take = %v, want %v", got, want)
		}
	})

	t.Run("take more than available", func(t *testing.T) {
		it := From([]int{1, 2}).Take(10)
		got := it.ToArray()
		want := []int{1, 2}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("Take = %v, want %v", got, want)
		}
	})
}

func TestTakeWhile(t *testing.T) {
	t.Run("takeWhile x < 5", func(t *testing.T) {
		it := Range(1, 1<<30).TakeWhile(func(x int) bool { return x < 5 })
		got := it.ToArray()
		want := []int{1, 2, 3, 4}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("TakeWhile = %v, want %v", got, want)
		}
	})
}

func TestSkip(t *testing.T) {
	t.Run("skip 3 from range 1..10", func(t *testing.T) {
		it := Range(1, 10).Skip(3)
		got := it.ToArray()
		want := []int{4, 5, 6, 7, 8, 9}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("Skip = %v, want %v", got, want)
		}
	})
}

func TestZip(t *testing.T) {
	t.Run("zip two iterators", func(t *testing.T) {
		it1 := From([]int{1, 2, 3})
		it2 := From([]string{"a", "b", "c"})
		zipped := Zip(it1, it2)
		got := zipped.ToArray()
		want := [][2]any{{1, "a"}, {2, "b"}, {3, "c"}}
		if len(got) != len(want) {
			t.Errorf("zip length = %d, want %d", len(got), len(want))
			return
		}
		for i, pair := range got {
			if pair[0] != want[i][0] || pair[1] != want[i][1] {
				t.Errorf("zip[%d] = %v, want %v", i, pair, want[i])
			}
		}
	})

	t.Run("zip stops at shortest", func(t *testing.T) {
		it1 := From([]int{1, 2, 3})
		it2 := From([]int{10, 20})
		zipped := Zip(it1, it2)
		got := zipped.ToArray()
		if len(got) != 2 {
			t.Errorf("zip length = %d, want 2", len(got))
		}
	})
}

func TestChainedLazy(t *testing.T) {
	t.Run("range.filter.map.take chained lazily", func(t *testing.T) {
		it := Range(1, 100).
			Filter(func(x int) bool { return x%3 == 0 }).
			Map(func(x int) int { return x * 10 }).
			Take(3)
		got := it.ToArray()
		want := []int{30, 60, 90}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("chained = %v, want %v", got, want)
		}
	})
}

func TestReduce(t *testing.T) {
	t.Run("reduce sum range 1..5", func(t *testing.T) {
		it := Range(1, 5)
		got := it.Reduce(0, func(a, x int) int { return a + x })
		if got != 10 {
			t.Errorf("Reduce = %d, want 10", got)
		}
	})
}

func TestReduceU(t *testing.T) {
	t.Run("reduce to string concat", func(t *testing.T) {
		it := From([]int{1, 2, 3})
		got := ReduceU(it, "", func(acc string, x int) string {
			if acc == "" {
				return "1"
			}
			return acc + "," + string(rune('0'+x))
		})
		want := "1,2,3"
		if got != want {
			t.Errorf("ReduceU = %v, want %v", got, want)
		}
	})
}

func TestSinglePassExhaustion(t *testing.T) {
	t.Run("single pass exhaustion", func(t *testing.T) {
		it := From([]int{1, 2})
		r1 := it.Next()
		if r1.Done || r1.Value != 1 {
			t.Errorf("first next = {%v, done=%v}, want {1, false}", r1.Value, r1.Done)
		}
		r2 := it.Next()
		if r2.Done || r2.Value != 2 {
			t.Errorf("second next = {%v, done=%v}, want {2, false}", r2.Value, r2.Done)
		}
		r3 := it.Next()
		if !r3.Done {
			t.Errorf("third next should be done, got value=%v", r3.Value)
		}
	})
}

func TestMapTo(t *testing.T) {
	t.Run("MapTo int to string", func(t *testing.T) {
		it := From([]int{1, 2, 3})
		result := MapTo(it, func(x int) string { return "val" })
		got := result.ToArray()
		want := []string{"val", "val", "val"}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("MapTo = %v, want %v", got, want)
		}
	})
}

func TestGenerateCount(t *testing.T) {
	t.Run("generate is lazy - no computation until consumed", func(t *testing.T) {
		count := 0
		it := Generate(0, func(s int) int {
			count++
			return s + 1
		})
		// Before consuming, generator hasn't run for next items
		// (the initial value is set, but next hasn't been called)
		if count != 0 {
			t.Errorf("count before consume = %d, want 0", count)
		}
		it.Next() // consumes first (initial=0, no fn call)
		if count != 0 {
			t.Errorf("count after first next = %d, want 0 (first uses initial)", count)
		}
		it.Next() // consumes second (fn called once)
		if count != 1 {
			t.Errorf("count after second next = %d, want 1", count)
		}
	})
}
