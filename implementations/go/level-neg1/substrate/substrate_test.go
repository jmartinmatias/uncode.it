// Package substrate probes what uncode needs from Go, and the facts where Go differs.
// See specs/level-neg1/SUBSTRATE.md.
package substrate

import (
	"errors"
	"math"
	"testing"
	"time"
)

// What uncode relies on

func TestFunctionValues(t *testing.T) {
	twice := func(f func(int) int) func(int) int { return func(x int) int { return f(f(x)) } }
	fs := []func(int) int{twice(func(x int) int { return x + 1 })}
	if fs[0](1) != 3 {
		t.Error("functions must be values")
	}
}

func TestClosures(t *testing.T) {
	makeF := func(v int) func() int { return func() int { return v } }
	a, b := makeF(1), makeF(2)
	if a() != 1 || b() != 2 {
		t.Error("a closure must keep its variable")
	}
}

func depth(n int) int {
	if n == 0 {
		return 0
	}
	return 1 + depth(n-1)
}

func TestRecursion(t *testing.T) {
	if depth(200000) != 200000 {
		t.Error("recursion must reach 200,000 (Go grows its stack)")
	}
}

func TestShortCircuit(t *testing.T) {
	ran := false
	second := func() bool { ran = true; return true }
	if (false && second()) || !(true || second()) || ran {
		t.Error("&& and || must skip the second operand")
	}
}

var errDeep = errors.New("deep")

func deepErr(n int) error {
	if n == 0 {
		return errDeep
	}
	return deepErr(n - 1)
}

func TestErrorsPropagate(t *testing.T) {
	if !errors.Is(deepErr(50), errDeep) {
		t.Error("an error must reach the caller")
	}
	defer func() {
		if recover() == nil {
			t.Error("a panic must propagate and be recoverable")
		}
	}()
	func() { panic("deep") }()
}

func TestConcurrency(t *testing.T) {
	done := make(chan string, 2)
	go func() { time.Sleep(20 * time.Millisecond); done <- "slow" }()
	go func() { done <- "fast" }()
	if first := <-done; first != "fast" {
		t.Errorf("first = %s, want fast", first)
	}
	<-done
}

func TestOrderedLists(t *testing.T) {
	xs := []int{}
	xs = append(xs, 3, 1, 2)
	if xs[0] != 3 || xs[1] != 1 || xs[2] != 2 {
		t.Error("a slice must keep insertion order")
	}
}

// Facts that differ between languages (a change here means the spec table needs updating)

func TestKeyOrderIsNotGuaranteed(t *testing.T) {
	m := map[string]int{"a": 1, "b": 2, "c": 3, "d": 4, "e": 5}
	seen := map[string]bool{}
	for i := 0; i < 200; i++ {
		s := ""
		for k := range m {
			s += k
		}
		seen[s] = true
	}
	if len(seen) < 2 {
		t.Error("expected Go to give map keys in more than one order")
	}
}

func TestIntegersWrapOnOverflow(t *testing.T) {
	x := int64(math.MaxInt64)
	x++
	if x != math.MinInt64 {
		t.Errorf("MaxInt64 + 1 = %d, want MinInt64", x)
	}
}

func TestNaNIsNotEqualToItself(t *testing.T) {
	n := math.NaN()
	if n == n {
		t.Error("NaN == NaN must be false")
	}
}

func TestNegativeZeroEqualsZero(t *testing.T) {
	if 0.0 != math.Copysign(0, -1) {
		t.Error("-0 must equal 0")
	}
}

func TestFloatRoundingAtRunTime(t *testing.T) {
	a, b := 0.1, 0.2
	if a+b == 0.3 {
		t.Error("0.1 + 0.2 must not equal 0.3 at run time (only exact constant arithmetic gives 0.3)")
	}
}

func TestTextComparesBytes(t *testing.T) {
	if !("｡" < "😀") {
		t.Error("Go compares UTF-8 bytes: U+FF61 must sort before U+1F600")
	}
	if len("😀") != 4 {
		t.Error("len counts bytes: 4 for U+1F600")
	}
}
