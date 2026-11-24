package option

import (
	"math"
	"testing"
)

func TestSome(t *testing.T) {
	tests := []struct {
		name     string
		value    int
		wantSome bool
		wantNone bool
	}{
		{"some(42)", 42, true, false},
		{"some(0)", 0, true, false},
		{"some(-1)", -1, true, false},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			opt := Some(tt.value)
			if IsSome(opt) != tt.wantSome {
				t.Errorf("IsSome = %v, want %v", IsSome(opt), tt.wantSome)
			}
			if IsNone(opt) != tt.wantNone {
				t.Errorf("IsNone = %v, want %v", IsNone(opt), tt.wantNone)
			}
		})
	}
}

func TestNone(t *testing.T) {
	t.Run("none is absent", func(t *testing.T) {
		opt := None[int]()
		if IsSome(opt) {
			t.Error("IsSome should be false for None")
		}
		if !IsNone(opt) {
			t.Error("IsNone should be true for None")
		}
	})
}

func TestUnwrap(t *testing.T) {
	t.Run("unwrap some returns value", func(t *testing.T) {
		opt := Some(42)
		got := Unwrap(opt)
		if got != 42 {
			t.Errorf("Unwrap = %v, want 42", got)
		}
	})

	t.Run("unwrap none panics", func(t *testing.T) {
		defer func() {
			r := recover()
			if r == nil {
				t.Error("expected panic")
			}
			msg, ok := r.(string)
			if !ok || msg != "Called unwrap on None" {
				t.Errorf("unexpected panic message: %v", r)
			}
		}()
		Unwrap(None[int]())
	})
}

func TestUnwrapOr(t *testing.T) {
	tests := []struct {
		name         string
		opt          Option[int]
		defaultValue int
		want         int
	}{
		{"some returns value", Some(42), 0, 42},
		{"none returns default", None[int](), 0, 0},
		{"none returns non-zero default", None[int](), 99, 99},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			got := UnwrapOr(tt.opt, tt.defaultValue)
			if got != tt.want {
				t.Errorf("UnwrapOr = %v, want %v", got, tt.want)
			}
		})
	}
}

func TestMap(t *testing.T) {
	double := func(x int) int { return x * 2 }

	tests := []struct {
		name     string
		opt      Option[int]
		wantSome bool
		wantVal  int
	}{
		{"map some(5) doubles", Some(5), true, 10},
		{"map none stays none", None[int](), false, 0},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			result := Map(tt.opt, double)
			if IsSome(result) != tt.wantSome {
				t.Errorf("IsSome = %v, want %v", IsSome(result), tt.wantSome)
			}
			if tt.wantSome && Unwrap(result) != tt.wantVal {
				t.Errorf("value = %v, want %v", Unwrap(result), tt.wantVal)
			}
		})
	}
}

func TestMapNotCalledOnNone(t *testing.T) {
	t.Run("map on none does not call fn", func(t *testing.T) {
		called := false
		Map(None[int](), func(x int) int {
			called = true
			return x
		})
		if called {
			t.Error("fn should not be called on None")
		}
	})
}

func TestMapChain(t *testing.T) {
	t.Run("map chain on some", func(t *testing.T) {
		// some(5).map(x+1).map(x*2) => some(12)
		result := Map(Map(Some(5), func(x int) int { return x + 1 }), func(x int) int { return x * 2 })
		if !IsSome(result) || Unwrap(result) != 12 {
			t.Errorf("expected Some(12), got %v", result)
		}
	})
	t.Run("map chain on none", func(t *testing.T) {
		result := Map(Map(None[int](), func(x int) int { return x + 1 }), func(x int) int { return x * 2 })
		if !IsNone(result) {
			t.Error("expected None")
		}
	})
}

func TestFlatMap(t *testing.T) {
	safeDivide := func(x int) Option[int] {
		if x == 0 {
			return None[int]()
		}
		return Some(100 / x)
	}

	tests := []struct {
		name     string
		opt      Option[int]
		wantSome bool
		wantVal  int
	}{
		{"flatMap some(5) gives some", Some(5), true, 20},
		{"flatMap some(0) gives none", Some(0), false, 0},
		{"flatMap none gives none", None[int](), false, 0},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			result := FlatMap(tt.opt, safeDivide)
			if IsSome(result) != tt.wantSome {
				t.Errorf("IsSome = %v, want %v", IsSome(result), tt.wantSome)
			}
			if tt.wantSome && Unwrap(result) != tt.wantVal {
				t.Errorf("value = %v, want %v", Unwrap(result), tt.wantVal)
			}
		})
	}
}

func TestFlatMapAvoidNesting(t *testing.T) {
	t.Run("flatMap avoids nesting - positive", func(t *testing.T) {
		result := FlatMap(Some(5), func(x int) Option[int] {
			if x > 0 {
				return Some(x * 2)
			}
			return None[int]()
		})
		if !IsSome(result) || Unwrap(result) != 10 {
			t.Errorf("expected Some(10), got %v", result)
		}
	})
	t.Run("flatMap avoids nesting - negative", func(t *testing.T) {
		result := FlatMap(Some(-1), func(x int) Option[int] {
			if x > 0 {
				return Some(x * 2)
			}
			return None[int]()
		})
		if !IsNone(result) {
			t.Error("expected None")
		}
	})
}

func TestFilter(t *testing.T) {
	tests := []struct {
		name     string
		opt      Option[int]
		pred     func(int) bool
		wantSome bool
		wantVal  int
	}{
		{"filter some passing pred", Some(5), func(x int) bool { return x > 3 }, true, 5},
		{"filter some failing pred", Some(2), func(x int) bool { return x > 3 }, false, 0},
		{"filter none", None[int](), func(x int) bool { return true }, false, 0},
		{"filter always true", Some(7), func(x int) bool { return true }, true, 7},
		{"filter always false", Some(7), func(x int) bool { return false }, false, 0},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			result := Filter(tt.opt, tt.pred)
			if IsSome(result) != tt.wantSome {
				t.Errorf("IsSome = %v, want %v", IsSome(result), tt.wantSome)
			}
			if tt.wantSome && Unwrap(result) != tt.wantVal {
				t.Errorf("value = %v, want %v", Unwrap(result), tt.wantVal)
			}
		})
	}
}

func TestFold(t *testing.T) {
	whenNone := func() string { return "empty" }
	whenSome := func(x int) string { return "value" }

	tests := []struct {
		name string
		opt  Option[int]
		want string
	}{
		{"fold some", Some(5), "value"},
		{"fold none", None[int](), "empty"},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			got := Fold(tt.opt, whenNone, whenSome)
			if got != tt.want {
				t.Errorf("Fold = %v, want %v", got, tt.want)
			}
		})
	}
}

func TestEquals(t *testing.T) {
	tests := []struct {
		name string
		opt1 Option[int]
		opt2 Option[int]
		want bool
	}{
		{"some(5) == some(5)", Some(5), Some(5), true},
		{"some(5) != some(6)", Some(5), Some(6), false},
		{"none == none", None[int](), None[int](), true},
		{"some(5) != none", Some(5), None[int](), false},
		{"none != some(5)", None[int](), Some(5), false},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			got := Equals(tt.opt1, tt.opt2)
			if got != tt.want {
				t.Errorf("Equals = %v, want %v", got, tt.want)
			}
		})
	}
}

func TestEqualsFunc(t *testing.T) {
	t.Run("custom equality function", func(t *testing.T) {
		// Compare by absolute value
		absEq := func(a, b int) bool {
			if a < 0 {
				a = -a
			}
			if b < 0 {
				b = -b
			}
			return a == b
		}
		got := EqualsFunc(Some(-5), Some(5), absEq)
		if !got {
			t.Error("expected true with absolute value equality")
		}
	})
}

func TestFalsyValuesAreSome(t *testing.T) {
	t.Run("some(0) is some", func(t *testing.T) {
		if !IsSome(Some(0)) {
			t.Error("Some(0) should be Some")
		}
	})
	t.Run("some(false) is some", func(t *testing.T) {
		if !IsSome(Some(false)) {
			t.Error("Some(false) should be Some")
		}
	})
	t.Run("some empty string is some", func(t *testing.T) {
		if !IsSome(Some("")) {
			t.Error("Some(\"\") should be Some")
		}
	})
}

func TestStringOption(t *testing.T) {
	t.Run("some string", func(t *testing.T) {
		opt := Some("hello")
		if !IsSome(opt) {
			t.Error("expected Some")
		}
		if Unwrap(opt) != "hello" {
			t.Errorf("expected hello, got %v", Unwrap(opt))
		}
	})
}

func TestFunctorLaw(t *testing.T) {
	t.Run("map identity", func(t *testing.T) {
		identity := func(x int) int { return x }
		opt := Some(42)
		result := Map(opt, identity)
		if !Equals(opt, result) {
			t.Error("map(opt, identity) should equal opt")
		}
	})

	t.Run("functor composition", func(t *testing.T) {
		f := func(x int) int { return x + 1 }
		g := func(x int) int { return x * 2 }
		opt := Some(5)
		lhs := Map(Map(opt, f), g)
		rhs := Map(opt, func(x int) int { return g(f(x)) })
		if !Equals(lhs, rhs) {
			t.Errorf("functor composition law failed: lhs=%v rhs=%v", lhs, rhs)
		}
	})
}

func TestMonadLaws(t *testing.T) {
	f := func(x int) Option[int] { return Some(x * 2) }

	t.Run("left identity: flatMap(some(x), f) == f(x)", func(t *testing.T) {
		x := 5
		lhs := FlatMap(Some(x), f)
		rhs := f(x)
		if !Equals(lhs, rhs) {
			t.Errorf("left identity failed: lhs=%v rhs=%v", lhs, rhs)
		}
	})

	t.Run("right identity: flatMap(opt, some) == opt", func(t *testing.T) {
		opt := Some(5)
		result := FlatMap(opt, func(x int) Option[int] { return Some(x) })
		if !Equals(opt, result) {
			t.Errorf("right identity failed: result=%v", result)
		}
	})
}

func TestImmutability(t *testing.T) {
	t.Run("operations do not mutate input", func(t *testing.T) {
		original := Some(5)
		_ = Map(original, func(x int) int { return x * 2 })
		_ = Filter(original, func(x int) bool { return false })
		// original should still be Some(5)
		if !IsSome(original) || Unwrap(original) != 5 {
			t.Error("original option was mutated")
		}
	})
}

func TestMapBetweenTypes(t *testing.T) {
	t.Run("map int to string", func(t *testing.T) {
		opt := Some(42)
		result := Map(opt, func(x int) string { return "value" })
		if !IsSome(result) || Unwrap(result) != "value" {
			t.Error("map int to string failed")
		}
	})
	t.Run("map none int to string", func(t *testing.T) {
		opt := None[int]()
		result := Map(opt, func(x int) string { return "value" })
		if !IsNone(result) {
			t.Error("expected None")
		}
	})
}

// Laws proved in Lean (option section of proofs/lean/Uncode/Level2.lean), about a model.
// These tests hold this code to the same laws.
func TestProvedLaws(t *testing.T) {
	samples := []Option[int]{Some(5), Some(0), Some(-3), None[int]()}
	half := func(x int) Option[int] {
		if x%2 == 0 {
			return Some(x / 2)
		}
		return None[int]()
	}
	pos := func(x int) Option[int] {
		if x > 0 {
			return Some(x)
		}
		return None[int]()
	}
	id := func(x int) int { return x }
	inc := func(x int) int { return x + 1 }
	gt := func(x int) bool { return x > -1 }
	lt := func(x int) bool { return x < 3 }

	for _, o := range samples {
		if !Equals(Map(o, id), o) || !Equals(Map(Map(o, inc), func(x int) int { return x * 2 }), Map(o, func(x int) int { return (x + 1) * 2 })) {
			t.Errorf("map laws: %v", o)
		}
		if !Equals(FlatMap(o, Some[int]), o) {
			t.Errorf("right identity: %v", o)
		}
		if !Equals(FlatMap(FlatMap(o, half), pos), FlatMap(o, func(x int) Option[int] { return FlatMap(half(x), pos) })) {
			t.Errorf("associativity: %v", o)
		}
		if !Equals(Map(o, inc), FlatMap(o, func(x int) Option[int] { return Some(x + 1) })) {
			t.Errorf("map is flatMap: %v", o)
		}
		if !Equals(Filter(o, func(int) bool { return true }), o) || IsSome(Filter(o, func(int) bool { return false })) {
			t.Errorf("filter always true / always false: %v", o)
		}
		if !Equals(Filter(Filter(o, gt), gt), Filter(o, gt)) || !Equals(Filter(Filter(o, gt), lt), Filter(o, func(x int) bool { return gt(x) && lt(x) })) {
			t.Errorf("filter twice / two filters: %v", o)
		}
		if !Equals(Fold(o, None[int], Some[int]), o) || IsSome(o) == IsNone(o) {
			t.Errorf("fold rebuilds / some or none: %v", o)
		}
	}
	for _, x := range []int{4, 3, 0} {
		if !Equals(FlatMap(Some(x), half), half(x)) {
			t.Errorf("left identity: %d", x)
		}
	}

	t.Run("nothing stays nothing and no function is called", func(t *testing.T) {
		calls := 0
		n := None[int]()
		a := Map(n, func(x int) int { calls++; return x })
		b := FlatMap(n, func(x int) Option[int] { calls++; return Some(x) })
		c := Filter(n, func(int) bool { calls++; return true })
		if calls != 0 || IsSome(a) || IsSome(b) || IsSome(c) || UnwrapOr(n, 7) != 7 {
			t.Errorf("calls=%d", calls)
		}
	})

	t.Run("an option always equals itself, also holding NaN", func(t *testing.T) {
		o := Some(math.NaN())
		if !Equals(o, o) || Equals(Some(1.0), o) || !Equals(None[float64](), None[float64]()) {
			t.Error("equals is wrong around NaN")
		}
	})

	t.Run("values that == cannot compare are compared by content, without a panic", func(t *testing.T) {
		if !Equals(Some[any]([]int{1, 2}), Some[any]([]int{1, 2})) || Equals(Some[any]([]int{1, 2}), Some[any]([]int{1, 3})) {
			t.Error("slices inside any compared wrongly")
		}
	})

	t.Run("a nil pointer is a value: Some(nil) is a Some", func(t *testing.T) {
		var p *int
		f := func(v *int) Option[string] { return Some("called") }
		if !IsSome(Some(p)) || !Equals(FlatMap(Some(p), f), f(p)) {
			t.Error("left identity fails for nil")
		}
	})
}
