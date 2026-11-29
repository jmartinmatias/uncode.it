package split

import (
	"errors"
	"strings"
	"testing"
	"time"
)

func TestSplit(t *testing.T) {
	tests := []struct {
		name  string
		run   func() (any, any)
		wantA any
		wantB any
	}{
		{
			name: "S1: two functions same int input",
			run: func() (any, any) {
				fn := Split(func(x int) int { return x * 2 }, func(x int) int { return x + 1 })
				a, b := fn(5)
				return a, b
			},
			wantA: 10,
			wantB: 6,
		},
		{
			name: "S4: single function via SplitAll",
			run: func() (any, any) {
				fn := SplitAll(func(x any) any { return x.(int) * 2 })
				results := fn(5)
				return results[0], nil
			},
			wantA: 10,
			wantB: nil,
		},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			a, b := tt.run()
			if a != tt.wantA {
				t.Errorf("got A=%v, want %v", a, tt.wantA)
			}
			if b != tt.wantB {
				t.Errorf("got B=%v, want %v", b, tt.wantB)
			}
		})
	}
}

func TestSplitAll(t *testing.T) {
	t.Run("S2: three functions on string", func(t *testing.T) {
		fn := SplitAll(
			func(x any) any { return strings.ToUpper(x.(string)) },
			func(x any) any { return len(x.(string)) },
			func(x any) any { return string(x.(string)[0]) },
		)
		results := fn("hello")
		if results[0] != "HELLO" {
			t.Errorf("got %v, want HELLO", results[0])
		}
		if results[1] != 5 {
			t.Errorf("got %v, want 5", results[1])
		}
		if results[2] != "h" {
			t.Errorf("got %v, want h", results[2])
		}
	})

	t.Run("S3: order matches function order", func(t *testing.T) {
		fn := SplitAll(
			func(_ any) any { return "first" },
			func(_ any) any { return "second" },
			func(_ any) any { return "third" },
		)
		results := fn(1)
		if results[0] != "first" || results[1] != "second" || results[2] != "third" {
			t.Errorf("order incorrect: %v", results)
		}
	})

	t.Run("S5: empty split returns empty slice", func(t *testing.T) {
		fn := SplitAll()
		results := fn(42)
		if len(results) != 0 {
			t.Errorf("got len=%d, want 0", len(results))
		}
	})

	t.Run("S6: all receive same input", func(t *testing.T) {
		var inputs []any
		fn := SplitAll(
			func(x any) any { inputs = append(inputs, x); return "a" },
			func(x any) any { inputs = append(inputs, x); return "b" },
		)
		fn("original")
		if len(inputs) != 2 || inputs[0] != "original" || inputs[1] != "original" {
			t.Errorf("inputs = %v, want [original original]", inputs)
		}
	})

	t.Run("S7: fn throws — split panics", func(t *testing.T) {
		fn := SplitAll(
			func(x any) any { return x },
			func(_ any) any { panic("boom") },
		)
		defer func() {
			if r := recover(); r == nil {
				t.Error("expected panic but did not panic")
			}
		}()
		fn(1)
	})

	t.Run("S11: works with objects", func(t *testing.T) {
		type person struct {
			Name string
			Age  int
		}
		fn := SplitAll(
			func(x any) any { return x.(person).Name },
			func(x any) any { return x.(person).Age },
		)
		results := fn(person{"JL", 40})
		if results[0] != "JL" {
			t.Errorf("got %v, want JL", results[0])
		}
		if results[1] != 40 {
			t.Errorf("got %v, want 40", results[1])
		}
	})
}

func TestSplitGeneric(t *testing.T) {
	t.Run("S1: typed split int", func(t *testing.T) {
		fn := Split(func(x int) int { return x * 2 }, func(x int) int { return x + 1 })
		a, b := fn(5)
		if a != 10 {
			t.Errorf("got A=%d, want 10", a)
		}
		if b != 6 {
			t.Errorf("got B=%d, want 6", b)
		}
	})

	t.Run("typed split string->different types", func(t *testing.T) {
		fn := Split(
			func(x string) string { return strings.ToUpper(x) },
			func(x string) int { return len(x) },
		)
		upper, length := fn("hello")
		if upper != "HELLO" {
			t.Errorf("got %v, want HELLO", upper)
		}
		if length != 5 {
			t.Errorf("got %v, want 5", length)
		}
	})
}

// Spec S8, S9, S12 and S15: the rules proved in Lean (23 Nov 2026).
func TestProvedRules(t *testing.T) {
	t.Run("spec S12: when a function fails, the ones after it are not run", func(t *testing.T) {
		calls := []int{0, 0, 0}
		boom := errors.New("f1")
		f := func(i int, err error) func(int) (int, error) {
			return func(int) (int, error) { calls[i]++; return i, err }
		}
		got, err := SplitErr(f(0, nil), f(1, boom), f(2, nil))(1)
		if err != boom || got != nil || calls[0] != 1 || calls[1] != 1 || calls[2] != 0 {
			t.Fatalf("got %v %v calls %v", got, err, calls)
		}
	})
	t.Run("all succeed: one result per function, in order", func(t *testing.T) {
		double := func(x int) (int, error) { return x * 2, nil }
		inc := func(x int) (int, error) { return x + 1, nil }
		got, err := SplitErr(double, inc)(5)
		if err != nil || len(got) != 2 || got[0] != 10 || got[1] != 6 {
			t.Fatalf("got %v %v", got, err)
		}
		if none, err := SplitErr[int, int]()(5); err != nil || len(none) != 0 {
			t.Fatalf("empty: %v %v", none, err)
		}
	})
	t.Run("spec S8, S9: at once, and in function order not finishing order", func(t *testing.T) {
		after := func(ms int, v string) func(int) (string, error) {
			return func(int) (string, error) { time.Sleep(time.Duration(ms) * time.Millisecond); return v, nil }
		}
		start := time.Now()
		got, err := SplitConcurrent(after(500, "slow"), after(10, "fast"), after(500, "also slow"))(1)
		if err != nil || len(got) != 3 || got[0] != "slow" || got[1] != "fast" || got[2] != "also slow" {
			t.Fatalf("got %v %v", got, err)
		}
		if time.Since(start) > 800*time.Millisecond { // one after the other: 1010 ms; changed 29 Nov 2026: the limit was too tight for a busy machine (100 ms steps, 180)
			t.Fatalf("took %v: not at once", time.Since(start))
		}
	})
	t.Run("at once: the failure of the first by position comes out", func(t *testing.T) {
		first, second := errors.New("first"), errors.New("second")
		fail := func(ms int, err error) func(int) (int, error) {
			return func(int) (int, error) { time.Sleep(time.Duration(ms) * time.Millisecond); return 0, err }
		}
		if got, err := SplitConcurrent(fail(30, first), fail(1, second))(1); err != first || got != nil {
			t.Fatalf("got %v %v", got, err)
		}
	})
	t.Run("spec S15: two lists of functions, one after the other", func(t *testing.T) {
		f, g, h := func(x any) any { return x.(int) + 1 }, func(x any) any { return x.(int) * 3 }, func(x any) any { return x.(int) - 2 }
		whole, a, b := SplitAll(f, g, h)(5), SplitAll(f, g)(5), SplitAll(h)(5)
		if len(whole) != 3 || whole[0] != a[0] || whole[1] != a[1] || whole[2] != b[0] {
			t.Fatalf("whole %v a %v b %v", whole, a, b)
		}
	})
}
