package converge

import "testing"

func TestConverge(t *testing.T) {
	t.Run("S1: two views of one value", func(t *testing.T) {
		sum := func(xs []float64) float64 {
			s := 0.0
			for _, x := range xs {
				s += x
			}
			return s
		}
		length := func(xs []float64) float64 { return float64(len(xs)) }
		avg := Converge(func(a, b float64) float64 { return a / b }, sum, length)
		if got := avg([]float64{2, 4, 6}); got != 4 {
			t.Errorf("average = %v, want 4", got)
		}
	})

	t.Run("S2: side by side into a pair", func(t *testing.T) {
		type pair struct{ a, b int }
		p := Converge(func(a, b int) pair { return pair{a, b} },
			func(x int) int { return x + 1 }, func(x int) int { return x * 2 })(5)
		if p != (pair{6, 10}) {
			t.Errorf("got %v, want {6 10}", p)
		}
	})

	t.Run("S3: S form with identity", func(t *testing.T) {
		got := Converge(func(x, y int) int { return x + y },
			func(x int) int { return x }, func(x int) int { return x * 10 })(3)
		if got != 33 {
			t.Errorf("got %d, want 33", got)
		}
	})

	t.Run("S4: each branch runs once", func(t *testing.T) {
		fc, gc := 0, 0
		Converge(func(a, b int) int { return a + b },
			func(x int) int { fc++; return x }, func(x int) int { gc++; return x })(1)
		if fc != 1 || gc != 1 {
			t.Errorf("f ran %d times, g ran %d times, want 1 and 1", fc, gc)
		}
	})

	t.Run("S5: lazy", func(t *testing.T) {
		calls := 0
		Converge(func(a, b int) int { calls++; return a + b },
			func(x int) int { calls++; return x }, func(x int) int { calls++; return x })
		if calls != 0 {
			t.Errorf("%d calls before use, want 0", calls)
		}
	})

	t.Run("S6: panics propagate", func(t *testing.T) {
		defer func() {
			if recover() == nil {
				t.Error("expected the panic from g to propagate")
			}
		}()
		Converge(func(a, b int) int { return a + b },
			func(x int) int { return x }, func(x int) int { panic("boom") })(1)
	})
}
