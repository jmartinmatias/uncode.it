package toolbox

// A yes that ends, and a no that takes a yes back (27 Dec 2026).

import (
	"strings"
	"testing"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper"
)

func TestACallWhoseApprovalRanOutWaitsAgainAndRunsNothing(t *testing.T) {
	p, r := setup(t)
	ran := 0
	box := boxWith(t, p, r, "agent:a", &ran, 0, 1)
	call := func(at string, want string, runs int) Story {
		t.Helper()
		s, err := box.Call("pay", map[string]any{"to": "bob"}, "p1", at)
		if err != nil || s.Status != want || ran != runs {
			t.Fatal(err, s.Status, ran)
		}
		return s
	}
	id := call(ts(0), gate.Waiting, 0).ID
	yes := func(at, until string) {
		t.Helper()
		if _, err := keeper.ApproveUntil(p, r, id, "person:ana", sk, until, at); err != nil {
			t.Fatal(err)
		}
	}
	yes(ts(1), ts(2))
	call(ts(3), gate.Waiting, 0)
	if ids, err := box.RunAllowed(2, ts(3)); err != nil || len(ids) != 0 || ran != 0 {
		t.Fatal(err, ids, ran)
	}
	if h, err := box.History(); err != nil || len(h) != 1 || h[0].Status != gate.Waiting { // as of now, long after the end
		t.Fatal(err, h)
	}
	if _, err := box.Run(id, ts(3)); err == nil || !strings.Contains(err.Error(), "not allowed") {
		t.Fatal(err)
	}
	yes(ts(4), ts(5))
	call(ts(5), gate.Done, 1)
	call(ts(6), gate.Done, 1)
}

func TestANoAfterTheYesStopsTheCall(t *testing.T) {
	p, r := setup(t)
	ran := 0
	box := boxWith(t, p, r, "agent:a", &ran, 0, 1)
	s, err := box.Call("pay", map[string]any{"to": "bob"}, "p1")
	if err != nil {
		t.Fatal(err)
	}
	for _, kind := range []string{"approve", "deny"} {
		if _, err := keeper.Answer(p, r, kind, s.ID, "person:ana", sk); err != nil {
			t.Fatal(err)
		}
	}
	if s, err = box.Call("pay", map[string]any{"to": "bob"}, "p1"); err != nil || s.Status != gate.Denied || ran != 0 {
		t.Fatal(err, s, ran)
	}
}
