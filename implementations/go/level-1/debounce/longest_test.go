package debounce

import (
	"math"
	"sync/atomic"
	"testing"
	"time"
)

// A delay beyond what a duration can hold used to wrap round to a negative one.
func TestLongestDelayDoesNotFireAtOnce(t *testing.T) {
	var fired atomic.Int64
	d := Debounce(func(...any) { fired.Add(1) }, math.MaxInt64)
	d.Call(1)
	time.Sleep(30 * time.Millisecond)
	if fired.Load() != 0 {
		t.Fatal("fired at once")
	}
	d.Flush()
	if fired.Load() != 1 {
		t.Fatal("flush did not fire the waiting call")
	}
}
