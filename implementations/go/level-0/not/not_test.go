package not

import "testing"

func TestNot(t *testing.T) {
	tests := []struct {
		name  string
		input bool
		want  bool
	}{
		{"S1: not true", true, false},
		{"S2: not false", false, true},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			got := Not(tt.input)
			if got != tt.want {
				t.Errorf("Not(%v) = %v, want %v", tt.input, got, tt.want)
			}
		})
	}
}

func TestNotFn(t *testing.T) {
	isPositive := func(x any) bool {
		v, ok := x.(int)
		if !ok {
			return false
		}
		return v > 0
	}

	t.Run("S3: notFn basic positive", func(t *testing.T) {
		notPositive := NotFn(isPositive)
		if notPositive(5) != false {
			t.Errorf("NotFn(isPositive)(5) = true, want false")
		}
		if notPositive(-3) != true {
			t.Errorf("NotFn(isPositive)(-3) = false, want true")
		}
	})

	t.Run("S4: Double negation", func(t *testing.T) {
		doubleNeg := NotFn(NotFn(isPositive))
		if doubleNeg(5) != isPositive(5) {
			t.Errorf("notFn(notFn(isPositive))(5) should equal isPositive(5)")
		}
	})

	t.Run("S5: notFn preserves input type - string length", func(t *testing.T) {
		isLong := func(x any) bool {
			s, ok := x.(string)
			if !ok {
				return false
			}
			return len(s) > 3
		}
		notLong := NotFn(isLong)
		if notLong("hi") != true {
			t.Errorf("NotFn(isLong)(\"hi\") = false, want true")
		}
		if notLong("hello") != false {
			t.Errorf("NotFn(isLong)(\"hello\") = true, want false")
		}
	})
}
