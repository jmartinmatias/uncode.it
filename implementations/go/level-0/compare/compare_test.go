package compare

import (
	"math"
	"sort"
	"testing"
)

func TestCompare(t *testing.T) {
	tests := []struct {
		name string
		a, b any
		want int
	}{
		{"S1: Less than", 1, 2, -1},
		{"S2: Greater than", 5, 3, 1},
		{"S3: Equal", 4, 4, 0},
		{"S4a: Strings less", "apple", "banana", -1},
		{"S4b: Strings greater", "banana", "apple", 1},
		{"S4c: Strings equal", "same", "same", 0},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			got := Compare(tt.a, tt.b)
			if got != tt.want {
				t.Errorf("Compare(%v, %v) = %d, want %d", tt.a, tt.b, got, tt.want)
			}
		})
	}
}

func TestCompareConsistency(t *testing.T) {
	t.Run("S5: Consistency — compare(a,b)=-1 implies compare(b,a)=1", func(t *testing.T) {
		pairs := [][2]int{{1, 2}, {5, 3}, {10, 10}}
		for _, p := range pairs {
			ab := Compare(p[0], p[1])
			ba := Compare(p[1], p[0])
			if ab == -1 && ba != 1 {
				t.Errorf("Consistency fails: Compare(%d,%d)=%d but Compare(%d,%d)=%d", p[0], p[1], ab, p[1], p[0], ba)
			}
			if ab == 1 && ba != -1 {
				t.Errorf("Consistency fails: Compare(%d,%d)=%d but Compare(%d,%d)=%d", p[0], p[1], ab, p[1], p[0], ba)
			}
		}
	})
}

func TestCompareBy(t *testing.T) {
	t.Run("S6: compareBy with ints", func(t *testing.T) {
		type person struct{ Age int }
		byAge := CompareBy(func(x any) any { return x.(person).Age })
		if got := byAge(person{25}, person{30}); got != -1 {
			t.Errorf("CompareBy(age)({25}, {30}) = %d, want -1", got)
		}
		if got := byAge(person{30}, person{25}); got != 1 {
			t.Errorf("CompareBy(age)({30}, {25}) = %d, want 1", got)
		}
	})

	t.Run("S7: compareBy with strings", func(t *testing.T) {
		type person struct{ Name string }
		byName := CompareBy(func(x any) any { return x.(person).Name })
		if got := byName(person{"Alice"}, person{"Bob"}); got != -1 {
			t.Errorf("CompareBy(name)(Alice, Bob) = %d, want -1", got)
		}
	})
}

func TestReverseCompare(t *testing.T) {
	cmp := func(a, b any) int { return Compare(a, b) }

	t.Run("S8: reverseCompare", func(t *testing.T) {
		rev := ReverseCompare(cmp)
		if got := rev(1, 2); got != 1 {
			t.Errorf("ReverseCompare(compare)(1, 2) = %d, want 1", got)
		}
		if got := rev(5, 3); got != -1 {
			t.Errorf("ReverseCompare(compare)(5, 3) = %d, want -1", got)
		}
	})
}

func TestCompareComposable(t *testing.T) {
	t.Run("S9: Composable as sort comparator", func(t *testing.T) {
		nums := []int{3, 1, 2}
		sort.Slice(nums, func(i, j int) bool {
			return Compare(nums[i], nums[j]) < 0
		})
		want := []int{1, 2, 3}
		for i, v := range nums {
			if v != want[i] {
				t.Errorf("sorted[%d] = %d, want %d", i, v, want[i])
			}
		}
	})

	t.Run("S9b: reverseCompare as sort comparator", func(t *testing.T) {
		cmp := func(a, b any) int { return Compare(a, b) }
		rev := ReverseCompare(cmp)
		nums := []int{3, 1, 2}
		sort.Slice(nums, func(i, j int) bool {
			return rev(nums[i], nums[j]) < 0
		})
		want := []int{3, 2, 1}
		for i, v := range nums {
			if v != want[i] {
				t.Errorf("rev sorted[%d] = %d, want %d", i, v, want[i])
			}
		}
	})
}

// S11 and S12: NaN goes last (spec, 22 Nov 2026; proved sound in proofs/lean, nanLast_*)
func TestCompareNaNLast(t *testing.T) {
	nan, inf := math.NaN(), math.Inf(1)
	cases := []struct {
		name string
		a, b any
		want int
	}{
		{"S11a: NaN vs 1", nan, 1.0, 1},
		{"S11b: 1 vs NaN", 1.0, nan, -1},
		{"S11c: NaN vs +Inf", nan, inf, 1},
		{"S11d: NaN vs NaN", nan, nan, 0},
		{"S11e: float32 NaN vs 2", float32(nan), float32(2), 1},
	}
	for _, c := range cases {
		if got := Compare(c.a, c.b); got != c.want {
			t.Errorf("%s: Compare = %d, want %d", c.name, got, c.want)
		}
	}
	if got := Ordered(nan, 1.0); got != 1 {
		t.Errorf("Ordered(NaN, 1) = %d, want 1", got)
	}
	if got := By(func(x float64) float64 { return x })(1.0, nan); got != -1 {
		t.Errorf("By(identity)(1, NaN) = %d, want -1", got)
	}
	xs := []float64{nan, -1.5, 0, 2, inf}
	for _, a := range xs {
		for _, b := range xs {
			if Ordered(a, b) != -Ordered(b, a) {
				t.Errorf("inconsistent: Ordered(%v,%v)=%d, Ordered(%v,%v)=%d", a, b, Ordered(a, b), b, a, Ordered(b, a))
			}
		}
	}
}

func TestCompareSortsWithNaN(t *testing.T) {
	nums := []float64{3, math.NaN(), 1, 2}
	sort.SliceStable(nums, func(i, j int) bool { return Ordered(nums[i], nums[j]) < 0 })
	if nums[0] != 1 || nums[1] != 2 || nums[2] != 3 || !math.IsNaN(nums[3]) {
		t.Errorf("S12a: sorted = %v, want [1 2 3 NaN]", nums)
	}
}

// S13: strings by code point (Go compares UTF-8 bytes, which is the same order)
func TestCompareStringsByCodePoint(t *testing.T) {
	cases := []struct {
		a, b string
		want int
	}{
		{"\uff61", "😀", -1},
		{"😀", "\uff61", 1},
		{"a😀", "a😀b", -1},
		{"😀", "😀", 0},
	}
	for _, c := range cases {
		if got := Compare(c.a, c.b); got != c.want {
			t.Errorf("Compare(%q, %q) = %d, want %d", c.a, c.b, got, c.want)
		}
	}
}
