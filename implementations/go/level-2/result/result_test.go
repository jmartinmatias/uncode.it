package result

import (
	"errors"
	"math"
	"reflect"
	"strconv"
	"testing"
)

func TestOk(t *testing.T) {
	tests := []struct {
		name  string
		value int
	}{
		{"ok(42)", 42},
		{"ok(0)", 0},
		{"ok(-1)", -1},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			r := Ok[int, string](tt.value)
			if !IsOk(r) {
				t.Error("IsOk should be true")
			}
			if IsErr(r) {
				t.Error("IsErr should be false")
			}
		})
	}
}

func TestErr(t *testing.T) {
	tests := []struct {
		name string
		err  string
	}{
		{"err string", "fail"},
		{"err empty", ""},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			r := Err[int, string](tt.err)
			if IsOk(r) {
				t.Error("IsOk should be false")
			}
			if !IsErr(r) {
				t.Error("IsErr should be true")
			}
		})
	}
}

func TestUnwrap(t *testing.T) {
	t.Run("unwrap ok returns value", func(t *testing.T) {
		r := Ok[int, string](42)
		got := Unwrap(r)
		if got != 42 {
			t.Errorf("Unwrap = %v, want 42", got)
		}
	})

	t.Run("unwrap err panics", func(t *testing.T) {
		defer func() {
			if r := recover(); r == nil {
				t.Error("expected panic")
			}
		}()
		Unwrap(Err[int, string]("fail"))
	})
}

func TestUnwrapOr(t *testing.T) {
	tests := []struct {
		name         string
		r            Result[int, string]
		defaultValue int
		want         int
	}{
		{"ok returns value", Ok[int, string](42), 0, 42},
		{"err returns default", Err[int, string]("fail"), 0, 0},
		{"err returns non-zero default", Err[int, string]("fail"), 99, 99},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			got := UnwrapOr(tt.r, tt.defaultValue)
			if got != tt.want {
				t.Errorf("UnwrapOr = %v, want %v", got, tt.want)
			}
		})
	}
}

func TestUnwrapErr(t *testing.T) {
	t.Run("unwrapErr on err returns error", func(t *testing.T) {
		r := Err[int, string]("failed")
		got := UnwrapErr(r)
		if got != "failed" {
			t.Errorf("UnwrapErr = %v, want 'failed'", got)
		}
	})

	t.Run("unwrapErr on ok panics", func(t *testing.T) {
		defer func() {
			if r := recover(); r == nil {
				t.Error("expected panic")
			}
		}()
		UnwrapErr(Ok[int, string](42))
	})
}

func TestMap(t *testing.T) {
	double := func(x int) int { return x * 2 }

	tests := []struct {
		name    string
		r       Result[int, string]
		wantOk  bool
		wantVal int
	}{
		{"map ok doubles", Ok[int, string](5), true, 10},
		{"map err stays err", Err[int, string]("fail"), false, 0},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			result := Map(tt.r, double)
			if IsOk(result) != tt.wantOk {
				t.Errorf("IsOk = %v, want %v", IsOk(result), tt.wantOk)
			}
			if tt.wantOk && Unwrap(result) != tt.wantVal {
				t.Errorf("value = %v, want %v", Unwrap(result), tt.wantVal)
			}
		})
	}
}

func TestMapNotCalledOnErr(t *testing.T) {
	t.Run("map fn not called on err", func(t *testing.T) {
		called := false
		Map(Err[int, string]("fail"), func(x int) int {
			called = true
			return x
		})
		if called {
			t.Error("fn should not be called on Err")
		}
	})
}

func TestMapErr(t *testing.T) {
	toUpper := func(e string) string {
		result := ""
		for _, c := range e {
			if c >= 'a' && c <= 'z' {
				result += string(c - 32)
			} else {
				result += string(c)
			}
		}
		return result
	}

	tests := []struct {
		name     string
		r        Result[int, string]
		wantOk   bool
		wantErr  string
		wantVal  int
	}{
		{"mapErr on err transforms", Err[int, string]("fail"), false, "FAIL", 0},
		{"mapErr on ok passes through", Ok[int, string](5), true, "", 5},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			result := MapErr(tt.r, toUpper)
			if IsOk(result) != tt.wantOk {
				t.Errorf("IsOk = %v, want %v", IsOk(result), tt.wantOk)
			}
			if !tt.wantOk && UnwrapErr(result) != tt.wantErr {
				t.Errorf("err = %v, want %v", UnwrapErr(result), tt.wantErr)
			}
			if tt.wantOk && Unwrap(result) != tt.wantVal {
				t.Errorf("value = %v, want %v", Unwrap(result), tt.wantVal)
			}
		})
	}
}

func TestMapErrFnNotCalledOnOk(t *testing.T) {
	t.Run("mapErr fn not called on ok", func(t *testing.T) {
		called := false
		MapErr(Ok[int, string](5), func(e string) string {
			called = true
			return "transformed"
		})
		if called {
			t.Error("fn should not be called on Ok")
		}
	})
}

func TestFlatMap(t *testing.T) {
	safeDivide := func(x int) Result[int, string] {
		if x == 0 {
			return Err[int, string]("division by zero")
		}
		return Ok[int, string](100 / x)
	}

	tests := []struct {
		name    string
		r       Result[int, string]
		wantOk  bool
		wantVal int
	}{
		{"flatMap ok(5) succeeds", Ok[int, string](5), true, 20},
		{"flatMap ok(0) fails", Ok[int, string](0), false, 0},
		{"flatMap err passes through", Err[int, string]("fail"), false, 0},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			result := FlatMap(tt.r, safeDivide)
			if IsOk(result) != tt.wantOk {
				t.Errorf("IsOk = %v, want %v", IsOk(result), tt.wantOk)
			}
			if tt.wantOk && Unwrap(result) != tt.wantVal {
				t.Errorf("value = %v, want %v", Unwrap(result), tt.wantVal)
			}
		})
	}
}

func TestFlatMapScenarios(t *testing.T) {
	t.Run("ok positive flatMap ok", func(t *testing.T) {
		r := FlatMap(Ok[int, string](5), func(x int) Result[int, string] {
			if x > 0 {
				return Ok[int, string](x * 2)
			}
			return Err[int, string]("negative")
		})
		if !IsOk(r) || Unwrap(r) != 10 {
			t.Errorf("expected Ok(10), got %v", r)
		}
	})
	t.Run("ok negative flatMap err", func(t *testing.T) {
		r := FlatMap(Ok[int, string](-1), func(x int) Result[int, string] {
			if x > 0 {
				return Ok[int, string](x * 2)
			}
			return Err[int, string]("negative")
		})
		if !IsErr(r) {
			t.Error("expected Err")
		}
	})
}

func TestFlatMapErr(t *testing.T) {
	t.Run("flatMapErr on err recovers", func(t *testing.T) {
		r := FlatMapErr(Err[int, string]("not found"), func(e string) Result[int, error] {
			return Ok[int, error](42)
		})
		if !IsOk(r) || Unwrap(r) != 42 {
			t.Errorf("expected Ok(42), got %v", r)
		}
	})

	t.Run("flatMapErr on ok passes through", func(t *testing.T) {
		r := FlatMapErr(Ok[int, string](5), func(e string) Result[int, error] {
			return Ok[int, error](0)
		})
		if !IsOk(r) || Unwrap(r) != 5 {
			t.Errorf("expected Ok(5), got %v", r)
		}
	})
}

func TestOrElse(t *testing.T) {
	tests := []struct {
		name    string
		r       Result[int, string]
		wantOk  bool
		wantVal int
	}{
		{"orElse on err uses fallback", Err[int, string]("not found"), true, 99},
		{"orElse on ok passes through", Ok[int, string](5), true, 5},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			result := OrElse(tt.r, func(e string) Result[int, string] {
				return Ok[int, string](99)
			})
			if IsOk(result) != tt.wantOk {
				t.Errorf("IsOk = %v, want %v", IsOk(result), tt.wantOk)
			}
			if tt.wantOk && Unwrap(result) != tt.wantVal {
				t.Errorf("value = %v, want %v", Unwrap(result), tt.wantVal)
			}
		})
	}
}

func TestFold(t *testing.T) {
	whenErr := func(e string) string { return "error: " + e }
	whenOk := func(x int) string { return "success" }

	tests := []struct {
		name string
		r    Result[int, string]
		want string
	}{
		{"fold ok", Ok[int, string](5), "success"},
		{"fold err", Err[int, string]("failed"), "error: failed"},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			got := Fold(tt.r, whenErr, whenOk)
			if got != tt.want {
				t.Errorf("Fold = %v, want %v", got, tt.want)
			}
		})
	}
}

func TestTryCatch(t *testing.T) {
	t.Run("tryCatch success", func(t *testing.T) {
		r := TryCatch(func() (int, error) { return 42, nil })
		if !IsOk(r) || Unwrap(r) != 42 {
			t.Errorf("expected Ok(42), got %v", r)
		}
	})

	t.Run("tryCatch failure", func(t *testing.T) {
		r := TryCatch(func() (int, error) { return 0, errors.New("boom") })
		if !IsErr(r) {
			t.Error("expected Err")
		}
	})

	t.Run("tryCatch json parse success", func(t *testing.T) {
		r := TryCatch(func() (int, error) {
			n, err := strconv.Atoi("42")
			return n, err
		})
		if !IsOk(r) || Unwrap(r) != 42 {
			t.Errorf("expected Ok(42), got %v", r)
		}
	})

	t.Run("tryCatch json parse failure", func(t *testing.T) {
		r := TryCatch(func() (int, error) {
			return strconv.Atoi("not-a-number")
		})
		if !IsErr(r) {
			t.Error("expected Err on parse failure")
		}
	})
}

func TestAll(t *testing.T) {
	t.Run("all ok returns combined", func(t *testing.T) {
		results := []Result[int, string]{
			Ok[int, string](1),
			Ok[int, string](2),
			Ok[int, string](3),
		}
		r := All(results)
		if !IsOk(r) {
			t.Error("expected Ok")
		}
		vals := Unwrap(r)
		if len(vals) != 3 || vals[0] != 1 || vals[1] != 2 || vals[2] != 3 {
			t.Errorf("unexpected values: %v", vals)
		}
	})

	t.Run("all with one err returns first err", func(t *testing.T) {
		results := []Result[int, string]{
			Ok[int, string](1),
			Err[int, string]("b"),
			Ok[int, string](3),
		}
		r := All(results)
		if !IsErr(r) {
			t.Error("expected Err")
		}
		if UnwrapErr(r) != "b" {
			t.Errorf("expected err 'b', got %v", UnwrapErr(r))
		}
	})

	t.Run("all with empty slice returns ok empty", func(t *testing.T) {
		results := []Result[int, string]{}
		r := All(results)
		if !IsOk(r) {
			t.Error("expected Ok for empty slice")
		}
		vals := Unwrap(r)
		if len(vals) != 0 {
			t.Errorf("expected empty slice, got %v", vals)
		}
	})
}

func TestEquals(t *testing.T) {
	tests := []struct {
		name string
		r1   Result[int, string]
		r2   Result[int, string]
		want bool
	}{
		{"ok(5) == ok(5)", Ok[int, string](5), Ok[int, string](5), true},
		{"ok(5) != ok(6)", Ok[int, string](5), Ok[int, string](6), false},
		{"err(a) == err(a)", Err[int, string]("a"), Err[int, string]("a"), true},
		{"ok(5) != err(a)", Ok[int, string](5), Err[int, string]("a"), false},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			got := Equals(tt.r1, tt.r2)
			if got != tt.want {
				t.Errorf("Equals = %v, want %v", got, tt.want)
			}
		})
	}
}

func TestFunctorLaw(t *testing.T) {
	t.Run("map identity", func(t *testing.T) {
		identity := func(x int) int { return x }
		r := Ok[int, string](42)
		result := Map(r, identity)
		if !Equals(r, result) {
			t.Error("map(r, identity) should equal r")
		}
	})

	t.Run("functor composition", func(t *testing.T) {
		f := func(x int) int { return x + 1 }
		g := func(x int) int { return x * 2 }
		r := Ok[int, string](5)
		lhs := Map(Map(r, f), g)
		rhs := Map(r, func(x int) int { return g(f(x)) })
		if !Equals(lhs, rhs) {
			t.Errorf("functor composition law failed")
		}
	})
}

func TestMonadLaws(t *testing.T) {
	f := func(x int) Result[int, string] { return Ok[int, string](x * 2) }

	t.Run("left identity: flatMap(ok(x), f) == f(x)", func(t *testing.T) {
		x := 5
		lhs := FlatMap(Ok[int, string](x), f)
		rhs := f(x)
		if !Equals(lhs, rhs) {
			t.Errorf("left identity failed")
		}
	})

	t.Run("right identity: flatMap(r, ok) == r", func(t *testing.T) {
		r := Ok[int, string](5)
		result := FlatMap(r, func(x int) Result[int, string] { return Ok[int, string](x) })
		if !Equals(r, result) {
			t.Errorf("right identity failed")
		}
	})
}

func TestChaining(t *testing.T) {
	t.Run("chain succeeds", func(t *testing.T) {
		// ok(5).map(x+1).flatMap(x > 5 ? ok(x) : err).getOrElse(0) => 6
		r := FlatMap(
			Map(Ok[int, string](5), func(x int) int { return x + 1 }),
			func(x int) Result[int, string] {
				if x > 5 {
					return Ok[int, string](x)
				}
				return Err[int, string]("too small")
			},
		)
		got := UnwrapOr(r, 0)
		if got != 6 {
			t.Errorf("expected 6, got %v", got)
		}
	})

	t.Run("chain fails", func(t *testing.T) {
		r := FlatMap(
			Map(Ok[int, string](3), func(x int) int { return x + 1 }),
			func(x int) Result[int, string] {
				if x > 5 {
					return Ok[int, string](x)
				}
				return Err[int, string]("too small")
			},
		)
		got := UnwrapOr(r, 0)
		if got != 0 {
			t.Errorf("expected 0, got %v", got)
		}
	})
}

func TestImmutability(t *testing.T) {
	t.Run("operations do not mutate input", func(t *testing.T) {
		original := Ok[int, string](5)
		_ = Map(original, func(x int) int { return x * 2 })
		_ = MapErr(original, func(e string) string { return "changed" })
		if !IsOk(original) || Unwrap(original) != 5 {
			t.Error("original result was mutated")
		}
	})
}

func TestErrorCanBeAnyType(t *testing.T) {
	type customError struct {
		Code    int
		Message string
	}
	t.Run("error can be struct", func(t *testing.T) {
		r := Err[int, customError](customError{Code: 404, Message: "not found"})
		if !IsErr(r) {
			t.Error("expected Err")
		}
		e := UnwrapErr(r)
		if e.Code != 404 {
			t.Errorf("expected code 404, got %v", e.Code)
		}
	})
}

func TestAndThen(t *testing.T) {
	t.Run("andThen is alias for flatMap", func(t *testing.T) {
		f := func(x int) Result[int, string] { return Ok[int, string](x * 2) }
		r1 := FlatMap(Ok[int, string](5), f)
		r2 := AndThen(Ok[int, string](5), f)
		if !Equals(r1, r2) {
			t.Error("AndThen should behave like FlatMap")
		}
	})
}

// Laws proved in Lean (result section of proofs/lean/Uncode/Level2.lean).
func TestProvedLaws(t *testing.T) {
	type R = Result[int, string]
	samples := []R{Ok[int, string](5), Ok[int, string](0), Ok[int, string](-3), Err[int, string]("boom"), Err[int, string]("")}
	half := func(x int) R {
		if x%2 == 0 {
			return Ok[int, string](x / 2)
		}
		return Err[int, string]("odd")
	}
	pos := func(x int) R {
		if x > 0 {
			return Ok[int, string](x)
		}
		return Err[int, string]("not positive")
	}
	id := func(x int) int { return x }

	for _, r := range samples {
		if !Equals(Map(r, id), r) {
			t.Errorf("map identity: %v", r)
		}
		if !Equals(Map(Map(r, func(x int) int { return x + 1 }), func(x int) int { return x * 2 }), Map(r, func(x int) int { return (x + 1) * 2 })) {
			t.Errorf("map composition: %v", r)
		}
		if !Equals(FlatMap(r, Ok[int, string]), r) {
			t.Errorf("right identity: %v", r)
		}
		if !Equals(FlatMap(FlatMap(r, half), pos), FlatMap(r, func(x int) R { return FlatMap(half(x), pos) })) {
			t.Errorf("associativity: %v", r)
		}
		if !Equals(MapErr(r, func(e string) string { return e }), r) || !Equals(OrElse(r, Err[int, string]), r) {
			t.Errorf("mapErr identity / orElse right identity: %v", r)
		}
		if !Equals(Fold(r, Err[int, string], Ok[int, string]), r) {
			t.Errorf("fold rebuilds: %v", r)
		}
		if IsOk(r) == IsErr(r) {
			t.Errorf("ok and err at once: %v", r)
		}
	}
	for _, x := range []int{4, 3, 0} {
		if !Equals(FlatMap(Ok[int, string](x), half), half(x)) {
			t.Errorf("left identity: %d", x)
		}
	}

	t.Run("an error passes through untouched and nothing after it is called", func(t *testing.T) {
		calls := 0
		e := Err[int, string]("boom")
		a := Map(e, func(x int) int { calls++; return x })
		b := FlatMap(e, func(x int) R { calls++; return Ok[int, string](x) })
		if calls != 0 || !Equals(a, e) || !Equals(b, e) || UnwrapOr(e, 7) != 7 {
			t.Errorf("calls=%d a=%v b=%v", calls, a, b)
		}
	})

	t.Run("all is every value in order, or the first error", func(t *testing.T) {
		for _, vs := range [][]int{{}, {1}, {1, 2, 3}} {
			rs := make([]R, len(vs))
			for i, v := range vs {
				rs[i] = Ok[int, string](v)
			}
			got := All(rs)
			if !IsOk(got) || !reflect.DeepEqual(Unwrap(got), vs) {
				t.Errorf("all(%v) = %v", vs, got)
			}
		}
		got := All([]R{Ok[int, string](1), Err[int, string]("a"), Ok[int, string](3), Err[int, string]("b")})
		if !IsErr(got) || UnwrapErr(got) != "a" {
			t.Errorf("got %v, want the first error", got)
		}
	})

	t.Run("a result always equals itself, also holding NaN", func(t *testing.T) {
		r := Ok[float64, string](math.NaN())
		e := Err[string, float64](math.NaN())
		if !Equals(r, r) || !Equals(e, e) {
			t.Error("a result did not equal itself")
		}
		if Equals(Ok[float64, string](1), Ok[float64, string](math.NaN())) {
			t.Error("1 equals NaN")
		}
	})

	t.Run("values that == cannot compare are compared by content, without a panic", func(t *testing.T) {
		if !Equals(Ok[any, any]([]int{1, 2}), Ok[any, any]([]int{1, 2})) {
			t.Error("same slices not equal")
		}
		if Equals(Ok[any, any]([]int{1, 2}), Ok[any, any]([]int{1, 3})) {
			t.Error("different slices equal")
		}
		if !Equals(Err[any, any](map[string]int{"a": 1}), Err[any, any](map[string]int{"a": 1})) {
			t.Error("same maps not equal")
		}
	})

	t.Run("TryCatch catches a panic too", func(t *testing.T) {
		boom := errors.New("boom")
		a := TryCatch(func() (int, error) { panic(boom) })
		b := TryCatch(func() (int, error) { var m map[string]int; m["a"] = 1; return 1, nil })
		if !IsErr(a) || !errors.Is(UnwrapErr(a), boom) || !IsErr(b) {
			t.Errorf("a=%v b=%v", a, b)
		}
	})

	t.Run("Unwrap panics with the original error inside", func(t *testing.T) {
		boom := errors.New("boom")
		defer func() {
			p, ok := recover().(error)
			if !ok || !errors.Is(p, boom) {
				t.Errorf("panicked with %v", p)
			}
		}()
		Unwrap(Err[int, error](boom))
	})
}
