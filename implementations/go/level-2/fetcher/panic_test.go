package fetcher

import (
	"errors"
	"testing"
	"time"
)

// Without the recover this test does not fail: it ends the whole test program.
func TestAPanicUnderWithTimeoutIsAFailure(t *testing.T) {
	own := errors.New("own")
	if _, err := WithTimeout(1000, func() (*FetchResult, error) { panic(own) }); !errors.Is(err, own) {
		t.Errorf("got %v", err)
	}
	gone := make(chan struct{})
	_, err := WithTimeout(5, func() (*FetchResult, error) {
		defer close(gone)
		time.Sleep(20 * time.Millisecond)
		panic("late")
	})
	if err == nil || err.Error() != (&FetchError{Message: "global timeout exceeded"}).Error() {
		t.Errorf("got %v", err)
	}
	<-gone
	time.Sleep(10 * time.Millisecond)
}
