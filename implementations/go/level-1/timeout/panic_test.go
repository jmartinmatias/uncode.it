package timeout

import (
	"context"
	"errors"
	"testing"
	"time"
)

var errOwn = errors.New("own")

// Without the recover these tests do not fail: they end the whole test program.
func TestAPanicIsTheOperationsError(t *testing.T) {
	cleaned := false
	_, err := Timeout(func() (int, error) { panic(errOwn) }, 1000, func() { cleaned = true })
	if !errors.Is(err, errOwn) || IsTimeout(err) || cleaned {
		t.Errorf("Timeout: %v, cleaned %v", err, cleaned)
	}
	_, err = TimeoutWithContext(context.Background(), func(context.Context) (int, error) { panic(errOwn) }, 1000)
	if !errors.Is(err, errOwn) || IsTimeout(err) {
		t.Errorf("TimeoutWithContext: %v", err)
	}
}

// SPEC: "Whichever comes first wins; anything that arrives later changes nothing."
func TestAPanicAfterTheLimitChangesNothing(t *testing.T) {
	gone := make(chan struct{})
	_, err := Timeout(func() (int, error) {
		defer close(gone)
		time.Sleep(20 * time.Millisecond)
		panic("late")
	}, 5)
	if !IsTimeout(err) {
		t.Errorf("got %v", err)
	}
	<-gone
	time.Sleep(10 * time.Millisecond)
}
