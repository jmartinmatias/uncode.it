package transformer

import (
	"errors"
	"reflect"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

// Parallel (added 24 Nov 2026). Two rules are tested and not proved, because the Lean model has
// no clock: never more at once than allowed. One is proved on a model of "any order of
// finishing" (transformer_parallel_*): the results are the plain map, in input order.

func TestParallelKeepsTheOrder(t *testing.T) {
	items := []int{5, 1, 4, 2, 3}
	out, err := Parallel(items, func(x int) (int, error) {
		time.Sleep(time.Duration(x) * 2 * time.Millisecond)
		return x * 10, nil
	}, 3)
	if err != nil || !reflect.DeepEqual(out, []int{50, 10, 40, 20, 30}) {
		t.Fatalf("out %v err %v", out, err)
	}
	if out, err := Parallel([]int{}, func(x int) (int, error) { return x, nil }, 2); err != nil || len(out) != 0 {
		t.Fatalf("empty: %v %v", out, err)
	}
}

func TestParallelIsThePlainMapAtAnyLimit(t *testing.T) {
	items := make([]int, 17)
	want := make([]int, 17)
	for i := range items {
		items[i] = i
		want[i] = i * i
	}
	for _, limit := range []int{-1, 0, 1, 2, 4, 17, 100} {
		out, err := Parallel(items, func(x int) (int, error) { return x * x, nil }, limit)
		if err != nil || !reflect.DeepEqual(out, want) {
			t.Fatalf("limit %d: %v %v", limit, out, err)
		}
	}
}

func TestParallelNeverMoreAtOnceThanAllowed(t *testing.T) {
	for _, limit := range []int{1, 2, 3, 5} {
		var running, most int32
		_, _ = Parallel(make([]int, 12), func(int) (int, error) {
			now := atomic.AddInt32(&running, 1)
			for {
				seen := atomic.LoadInt32(&most)
				if now <= seen || atomic.CompareAndSwapInt32(&most, seen, now) {
					break
				}
			}
			time.Sleep(4 * time.Millisecond)
			atomic.AddInt32(&running, -1)
			return 0, nil
		}, limit)
		if int(most) > limit || most < 1 {
			t.Fatalf("limit %d: %d ran at once", limit, most)
		}
	}
}

func TestParallelStopsStartingAfterAFailure(t *testing.T) {
	boom := errors.New("boom")
	var mu sync.Mutex
	started := []int{}
	out, err := Parallel([]int{0, 1, 2, 3, 4, 5, 6, 7}, func(x int) (int, error) {
		mu.Lock()
		started = append(started, x)
		mu.Unlock()
		// The failing item fails at once and the others take a while, so whatever the
		// machine's load, nothing after the first two or three can have been started.
		if x == 1 {
			return 0, boom
		}
		time.Sleep(15 * time.Millisecond)
		return x, nil
	}, 2)
	if err != boom || out != nil || len(started) > 3 {
		t.Fatalf("err %v out %v started %v", err, out, started)
	}
	_, err = Parallel([]int{1}, func(int) (int, error) { panic("bad") }, 1)
	if err == nil {
		t.Fatal("a panic in the work must come out as an error")
	}
}
