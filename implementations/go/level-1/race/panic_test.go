package race

import (
	"context"
	"errors"
	"strings"
	"testing"
	"time"
)

var errOwn = errors.New("own")

func quick(any) (string, error) { return "quick", nil }

// SPEC: "The losers are not cancelled. They keep running and their results, or failures, are ignored."
// Without the recover this test does not fail: it ends the whole test program.
func TestALoserThatPanicsIsIgnored(t *testing.T) {
	gone := make(chan struct{})
	loser := func(any) (string, error) {
		defer close(gone)
		time.Sleep(10 * time.Millisecond)
		panic("late")
	}
	if v, err := Race(quick, loser)(1); v != "quick" || err != nil {
		t.Fatalf("%q, %v", v, err)
	}
	<-gone
	time.Sleep(10 * time.Millisecond)
}

func TestAPanicIsAFailure(t *testing.T) {
	bad := func(any) (string, error) { panic(errOwn) }
	if _, err := Race(bad)(1); !errors.Is(err, errOwn) {
		t.Errorf("Race: %v", err)
	}
	slow := func(any) (string, error) { time.Sleep(10 * time.Millisecond); return "slow", nil }
	if v, err := RaceSettled(bad, slow)(1); v != "slow" || err != nil {
		t.Errorf("RaceSettled: %q, %v", v, err)
	}
	withCtx := func(context.Context, any) (string, error) { panic("text") }
	if _, err := RaceWithContext(withCtx)(context.Background(), 1); err == nil || !strings.Contains(err.Error(), "text") {
		t.Errorf("RaceWithContext: %v", err)
	}
}
