package pool

import (
	"math"
	"testing"
	"time"
)

// 2^63/10^6 ms and a little more wraps round to a short wait, not to a negative one.
func TestLongestLimitIsKept(t *testing.T) {
	for _, ms := range []int{math.MaxInt64, 18446744073710} {
		p := NewPool(func() *int { return new(int) }, 1, ms)
		held, _ := p.Acquire()
		go func() { time.Sleep(20 * time.Millisecond); p.Release(held) }()
		if _, err := p.Acquire(); err != nil {
			t.Fatalf("limit %d: %v", ms, err)
		}
	}
}
