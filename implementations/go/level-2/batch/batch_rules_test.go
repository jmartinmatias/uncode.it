package batch

import (
	"errors"
	"reflect"
	"testing"
)

// Rules proved in Lean (batch section of proofs/lean/Uncode/Level2.lean), about a model.
// These tests hold this code to them; they do not prove the code.

func flatten(cs [][]int) []int {
	out := []int{}
	for _, c := range cs {
		out = append(out, c...)
	}
	return out
}

func TestRulesChunks(t *testing.T) {
	for length := 0; length <= 40; length++ {
		items := make([]int, length)
		for i := range items {
			items[i] = i
		}
		for size := 1; size <= 45; size++ {
			cs := Batch(items, size)
			if !reflect.DeepEqual(flatten(cs), items) { // batch_loses_nothing
				t.Fatalf("len %d size %d: chunks do not join back: %v", length, size, cs)
			}
			if len(cs) != (length+size-1)/size { // batch_number_of_chunks
				t.Fatalf("len %d size %d: %d chunks", length, size, len(cs))
			}
			for k, c := range cs {
				if len(c) == 0 || len(c) > size { // batch_no_chunk_is_empty, batch_no_chunk_is_too_big
					t.Fatalf("len %d size %d: chunk %d has %d items", length, size, k, len(c))
				}
				if k+1 < len(cs) && len(c) != size { // batch_all_but_the_last_are_full
					t.Fatalf("len %d size %d: chunk %d is not full", length, size, k)
				}
			}
			if length > 0 && length <= size && len(cs) != 1 { // batch_that_fits_is_one_chunk
				t.Fatalf("len %d size %d: expected one chunk", length, size)
			}
		}
	}
}

func TestRulesChunksAreCopies(t *testing.T) {
	items := []int{1, 2, 3, 4, 5, 6}
	cs := Batch(items, 2)
	cs[0] = append(cs[0], 99)
	cs[1][0] = -1
	if !reflect.DeepEqual(items, []int{1, 2, 3, 4, 5, 6}) || !reflect.DeepEqual(cs[1], []int{-1, 4}) || !reflect.DeepEqual(cs[2], []int{5, 6}) {
		t.Fatalf("a change to one chunk leaked: items %v chunks %v", items, cs)
	}
	first := Take(items, 2)
	_ = append(first, 77)
	if items[2] != 3 {
		t.Fatalf("appending to the result of Take changed the input: %v", items)
	}
}

func TestRulesTake(t *testing.T) { // take_is_the_start
	items := []int{1, 2, 3, 4, 5}
	for n := -2; n <= 8; n++ {
		got := Take(items, n)
		want := n
		if want < 0 {
			want = 0
		}
		if want > len(items) {
			want = len(items)
		}
		if len(got) != want || !reflect.DeepEqual(got, items[:want]) {
			t.Fatalf("Take(%d) = %v", n, got)
		}
	}
}

func TestRulesStopsAtTheFirstFailure(t *testing.T) {
	boom := errors.New("boom")
	for failAt := 0; failAt < 5; failAt++ {
		called := [][]int{}
		_, err := BatchBy([]int{0, 1, 2, 3, 4, 5, 6, 7, 8, 9}, 2, func(c []int) ([]int, error) {
			called = append(called, c)
			if len(called)-1 == failAt {
				return nil, boom
			}
			return c, nil
		})
		// batch_stops_at_the_first_failure, batch_calls_are_the_first_chunks
		if err != boom || len(called) != failAt+1 || called[failAt][0] != failAt*2 {
			t.Fatalf("fail at %d: err %v, called %v", failAt, err, called)
		}
	}
	called := 0
	out, err := BatchBy([]int{1, 2, 3, 4, 5}, 2, func(c []int) ([]int, error) { called++; return c, nil })
	if err != nil || called != 3 || !reflect.DeepEqual(out, []int{1, 2, 3, 4, 5}) { // batch_all_succeed
		t.Fatalf("all succeed: %v %v %d", out, err, called)
	}
}
