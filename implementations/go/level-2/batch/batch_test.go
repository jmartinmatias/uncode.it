package batch

import (
	"errors"
	"reflect"
	"testing"
)

func TestBatch(t *testing.T) {
	t.Run("S1: basic batching 5 items into chunks of 2", func(t *testing.T) {
		got := Batch([]int{1, 2, 3, 4, 5}, 2)
		want := [][]int{{1, 2}, {3, 4}, {5}}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("expected %v, got %v", want, got)
		}
	})

	t.Run("S2: exact multiple — no remainder", func(t *testing.T) {
		got := Batch([]int{1, 2, 3, 4, 5, 6}, 3)
		want := [][]int{{1, 2, 3}, {4, 5, 6}}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("expected %v, got %v", want, got)
		}
	})

	t.Run("S3: batch size of 1 — each item alone", func(t *testing.T) {
		got := Batch([]string{"a", "b", "c"}, 1)
		want := [][]string{{"a"}, {"b"}, {"c"}}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("expected %v, got %v", want, got)
		}
	})

	t.Run("S4: empty input returns empty slice", func(t *testing.T) {
		got := Batch([]int{}, 3)
		if len(got) != 0 {
			t.Errorf("expected empty result, got %v", got)
		}
	})

	t.Run("S5: single item", func(t *testing.T) {
		got := Batch([]int{42}, 5)
		want := [][]int{{42}}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("expected %v, got %v", want, got)
		}
	})

	t.Run("S6: batch size larger than collection", func(t *testing.T) {
		got := Batch([]int{1, 2, 3}, 100)
		want := [][]int{{1, 2, 3}}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("expected %v, got %v", want, got)
		}
	})

	t.Run("Large dataset chunked correctly", func(t *testing.T) {
		items := make([]int, 100)
		for i := range items {
			items[i] = i
		}
		got := Batch(items, 7)
		// 100/7 = 14 full + 1 partial = 15 batches
		if len(got) != 15 {
			t.Errorf("expected 15 batches, got %d", len(got))
		}
		// last batch has 100 - 14*7 = 2 elements
		if len(got[14]) != 2 {
			t.Errorf("expected last batch to have 2 elements, got %d", len(got[14]))
		}
	})
}

func TestBatchBy(t *testing.T) {
	t.Run("S1: process all batches, results concatenated in order", func(t *testing.T) {
		got, err := BatchBy([]int{1, 2, 3, 4, 5}, 2, func(chunk []int) ([]int, error) {
			out := make([]int, len(chunk))
			for i, v := range chunk {
				out[i] = v * 2
			}
			return out, nil
		})
		want := []int{2, 4, 6, 8, 10}
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("expected %v, got %v", want, got)
		}
	})

	t.Run("S2: error stops processing", func(t *testing.T) {
		count := 0
		_, err := BatchBy([]int{1, 2, 3}, 1, func(chunk []int) ([]int, error) {
			count++
			if count == 2 {
				return nil, errors.New("fail")
			}
			return chunk, nil
		})
		if err == nil {
			t.Error("expected an error")
		}
		if count != 2 {
			t.Errorf("expected 2 calls before error, got %d", count)
		}
	})

	t.Run("S3: empty input returns empty slice", func(t *testing.T) {
		got, err := BatchBy([]int{}, 2, func(chunk []int) ([]int, error) { return chunk, nil })
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if len(got) != 0 {
			t.Errorf("expected empty, got %v", got)
		}
	})

	t.Run("S4: chunks have correct size", func(t *testing.T) {
		var sizes []int
		BatchBy([]int{1, 2, 3, 4, 5}, 3, func(chunk []int) ([]int, error) {
			sizes = append(sizes, len(chunk))
			return chunk, nil
		})
		want := []int{3, 2}
		if !reflect.DeepEqual(sizes, want) {
			t.Errorf("expected chunk sizes %v, got %v", want, sizes)
		}
	})

	t.Run("S5: order preserved when chunk reverses", func(t *testing.T) {
		got, _ := BatchBy([]int{1, 2, 3, 4}, 2, func(chunk []int) ([]int, error) {
			reversed := make([]int, len(chunk))
			for i, v := range chunk {
				reversed[len(chunk)-1-i] = v
			}
			return reversed, nil
		})
		want := []int{2, 1, 4, 3}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("expected %v, got %v", want, got)
		}
	})
}

func TestTake(t *testing.T) {
	t.Run("S1: take first n elements", func(t *testing.T) {
		got := Take([]int{1, 2, 3, 4, 5}, 2)
		want := []int{1, 2}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("expected %v, got %v", want, got)
		}
	})

	t.Run("S2: take more than length returns whole slice", func(t *testing.T) {
		got := Take([]int{1, 2, 3}, 10)
		if !reflect.DeepEqual(got, []int{1, 2, 3}) {
			t.Errorf("expected [1 2 3], got %v", got)
		}
	})

	t.Run("S3: take zero returns empty", func(t *testing.T) {
		got := Take([]int{1, 2, 3}, 0)
		if len(got) != 0 {
			t.Errorf("expected empty, got %v", got)
		}
	})

	t.Run("S4: take from empty slice", func(t *testing.T) {
		got := Take([]int{}, 5)
		if len(got) != 0 {
			t.Errorf("expected empty, got %v", got)
		}
	})
}
