package transformer

import (
	"errors"
	"reflect"
	"testing"
)

func TestSimpleMap(t *testing.T) {
	t.Run("map doubles", func(t *testing.T) {
		fn := New[int]().Map(func(x int) int { return x * 2 }).Build()
		got := fn([]int{1, 2, 3})
		want := []int{2, 4, 6}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("Map = %v, want %v", got, want)
		}
	})
}

func TestMapThenFilter(t *testing.T) {
	t.Run("map then filter", func(t *testing.T) {
		fn := New[int]().
			Map(func(x int) int { return x * 2 }).
			Filter(func(x int) bool { return x > 4 }).
			Build()
		got := fn([]int{1, 2, 3})
		want := []int{6}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("Map+Filter = %v, want %v", got, want)
		}
	})
}

func TestFullETL(t *testing.T) {
	t.Run("filter > 0, map * 10, reduce sum", func(t *testing.T) {
		fn := New[int]().
			Filter(func(x int) bool { return x > 0 }).
			Map(func(x int) int { return x * 10 }).
			Reduce(0, func(a, x int) int { return a + x }).
			Build()
		got := fn([]int{-1, 2, 3})
		// filter: [2, 3], map: [20, 30], reduce: [50]
		want := []int{50}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("ETL = %v, want %v", got, want)
		}
	})
}

func TestTap(t *testing.T) {
	t.Run("tap for logging", func(t *testing.T) {
		var log []int
		fn := New[int]().
			Tap(func(arr []int) { log = append(log, len(arr)) }).
			Map(func(x int) int { return x * 2 }).
			Build()
		fn([]int{1, 2, 3})
		// tap sees [1, 2, 3] before map, so len=3
		want := []int{3}
		if !reflect.DeepEqual(log, want) {
			t.Errorf("tap log = %v, want %v", log, want)
		}
	})
}

func TestEmptyTransformerIsIdentity(t *testing.T) {
	t.Run("empty transformer is identity", func(t *testing.T) {
		fn := New[int]().Build()
		input := []int{1, 2, 3}
		got := fn(input)
		if !reflect.DeepEqual(got, input) {
			t.Errorf("identity = %v, want %v", got, input)
		}
	})
}

func TestBuiltResultIsFunction(t *testing.T) {
	t.Run("Build returns a function", func(t *testing.T) {
		fn := New[int]().Map(func(x int) int { return x }).Build()
		// If we can call it, it's a function
		got := fn([]int{1, 2, 3})
		want := []int{1, 2, 3}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("fn = %v, want %v", got, want)
		}
	})
}

func TestPipeTransformer(t *testing.T) {
	t.Run("pipe with transformer", func(t *testing.T) {
		filter := New[int]().Filter(func(x int) bool { return x > 1 }).Build()
		// pipe: filter then get length
		result := filter([]int{1, 2, 3})
		if len(result) != 2 {
			t.Errorf("pipe result length = %d, want 2", len(result))
		}
	})
}

func TestImmutableBuilder(t *testing.T) {
	t.Run("builder is immutable", func(t *testing.T) {
		t1 := New[int]().Map(func(x int) int { return x + 1 })
		t2 := t1.Filter(func(x int) bool { return x > 2 })

		got1 := t1.Build()([]int{1, 2, 3})
		got2 := t2.Build()([]int{1, 2, 3})

		want1 := []int{2, 3, 4}
		want2 := []int{3, 4}

		if !reflect.DeepEqual(got1, want1) {
			t.Errorf("t1 = %v, want %v", got1, want1)
		}
		if !reflect.DeepEqual(got2, want2) {
			t.Errorf("t2 = %v, want %v", got2, want2)
		}
	})
}

func TestMultipleMapsCompose(t *testing.T) {
	t.Run("multiple maps compose", func(t *testing.T) {
		fn := New[int]().
			Map(func(x int) int { return x + 1 }).
			Map(func(x int) int { return x * 2 }).
			Build()
		got := fn([]int{1, 2})
		want := []int{4, 6}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("multi-map = %v, want %v", got, want)
		}
	})
}

func TestFilterThenReduce(t *testing.T) {
	t.Run("filter evens then sum", func(t *testing.T) {
		fn := New[int]().
			Filter(func(x int) bool { return x%2 == 0 }).
			Reduce(0, func(a, x int) int { return a + x }).
			Build()
		got := fn([]int{1, 2, 3, 4})
		want := []int{6}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("filter+reduce = %v, want %v", got, want)
		}
	})
}

func TestTransformFunc(t *testing.T) {
	t.Run("transform applies fn", func(t *testing.T) {
		got, err := Transform(5, func(x int) (string, error) {
			if x > 0 {
				return "positive", nil
			}
			return "", errors.New("non-positive")
		})
		if err != nil {
			t.Errorf("unexpected error: %v", err)
		}
		if got != "positive" {
			t.Errorf("Transform = %v, want positive", got)
		}
	})

	t.Run("transform propagates error", func(t *testing.T) {
		_, err := Transform(-1, func(x int) (string, error) {
			if x > 0 {
				return "positive", nil
			}
			return "", errors.New("non-positive")
		})
		if err == nil {
			t.Error("expected error")
		}
	})
}

func TestPipe(t *testing.T) {
	t.Run("pipe applies fns sequentially", func(t *testing.T) {
		pipeline := Pipe(
			func(x int) (int, error) { return x + 1, nil },
			func(x int) (int, error) { return x * 2, nil },
		)
		got, err := pipeline(5)
		if err != nil {
			t.Errorf("unexpected error: %v", err)
		}
		if got != 12 {
			t.Errorf("Pipe = %d, want 12", got)
		}
	})

	t.Run("pipe short circuits on error", func(t *testing.T) {
		called := false
		pipeline := Pipe(
			func(x int) (int, error) { return 0, errors.New("step 1 failed") },
			func(x int) (int, error) { called = true; return x, nil },
		)
		_, err := pipeline(5)
		if err == nil {
			t.Error("expected error")
		}
		if called {
			t.Error("second fn should not be called after error")
		}
	})
}

func TestBatch(t *testing.T) {
	t.Run("batch processes chunks", func(t *testing.T) {
		data := []int{1, 2, 3, 4, 5, 6, 7}
		got, err := Batch(data, 3, func(chunk []int) ([]int, error) {
			// double each element in batch
			result := make([]int, len(chunk))
			for i, v := range chunk {
				result[i] = v * 2
			}
			return result, nil
		})
		if err != nil {
			t.Errorf("unexpected error: %v", err)
		}
		want := []int{2, 4, 6, 8, 10, 12, 14}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("Batch = %v, want %v", got, want)
		}
	})

	t.Run("batch propagates error", func(t *testing.T) {
		data := []int{1, 2, 3}
		_, err := Batch(data, 1, func(chunk []int) ([]int, error) {
			if chunk[0] == 2 {
				return nil, errors.New("error on 2")
			}
			return chunk, nil
		})
		if err == nil {
			t.Error("expected error")
		}
	})

	t.Run("batch with empty data", func(t *testing.T) {
		got, err := Batch([]int{}, 3, func(chunk []int) ([]int, error) {
			return chunk, nil
		})
		if err != nil {
			t.Errorf("unexpected error: %v", err)
		}
		if len(got) != 0 {
			t.Errorf("expected empty, got %v", got)
		}
	})
}

func TestPipeValues(t *testing.T) {
	t.Run("pipe values composes pure functions", func(t *testing.T) {
		got := PipeValues(5,
			func(x int) int { return x + 1 },
			func(x int) int { return x * 2 },
		)
		if got != 12 {
			t.Errorf("PipeValues = %d, want 12", got)
		}
	})
}
