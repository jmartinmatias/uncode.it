package keeper

// A yes that ends, and a no that takes a yes back (27 Dec 2026).

import (
	"fmt"
	"os"
	"strings"
	"testing"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
)

// lateWire is a wire that ana says yes to at ts(3), good until ts(5).
func lateWire(t *testing.T, p string, r gate.Rules) string {
	t.Helper()
	wire, err := Request(p, r, "agent:a", "wire 9000", "wires", map[string]any{"amount": 9000}, ts(2))
	if err != nil {
		t.Fatal(err)
	}
	if q, err := ApproveUntil(p, r, wire, "person:ana", sk, ts(5), ts(3)); err != nil || q.Status != gate.Allowed || fmt.Sprint(q.Until) != "["+ts(5)+"]" {
		t.Fatal(err, q)
	}
	return wire
}

func TestAnApprovalWithAnEndRunsUpToItAndNotAfter(t *testing.T) {
	p, r, ran := fresh(t), rules(t), 0
	wire := lateWire(t, p, r)
	run := func(q gate.RequestInfo) (any, error) { ran++; return "sent", nil }
	if _, err := Act(p, r, wire, run, ts(6)); !strings.Contains(why(err), "not allowed") || ran != 0 {
		t.Fatal(why(err), ran)
	}
	if now, _ := Pending(p, r, ts(5)); len(now) != 1 || now[0].Status != gate.Allowed {
		t.Fatalf("%+v", now)
	}
	late, _ := Pending(p, r)
	all, _ := Requests(p, r)
	if len(late) != 1 || late[0].Status != gate.Waiting || len(late[0].Approvals) != 0 || len(all) != 1 || all[0].Status != gate.Waiting {
		t.Fatalf("%+v %+v", late, all)
	}
	// the same person may say yes again, and the call runs once
	if _, err := ApproveUntil(p, r, wire, "person:ana", sk, ts(7), ts(7)); err != nil {
		t.Fatal(err)
	}
	if out, err := Act(p, r, wire, run, ts(7)); err != nil || !out.Ok || ran != 1 || !Audit(p, r).Ok {
		t.Fatal(err, out, ran)
	}
}

func TestAnEndThatIsNoEndIsRefused(t *testing.T) {
	p, r := fresh(t), rules(t)
	wire, _ := Request(p, r, "agent:a", "wire 9000", "wires", map[string]any{"amount": 9000}, ts(2))
	before, _ := os.ReadFile(p)
	for until, said := range map[string]string{"": "a time such as", "tomorrow": "a time such as", ts(2): "would have ended already: it is " + ts(3)} {
		if _, err := ApproveUntil(p, r, wire, "person:ana", sk, until, ts(3)); !strings.Contains(why(err), said) {
			t.Errorf("%q: %s", until, why(err))
		}
	}
	if after, _ := os.ReadFile(p); string(after) != string(before) {
		t.Error("something was written")
	}
}

func TestANoTakesAYesBackBeforeTheActionStarts(t *testing.T) {
	p, r, ran := fresh(t), rules(t), 0
	_, wire := story(t, p, r)
	if q, err := Answer(p, r, "deny", wire, "person:ana", sk, ts(4)); err != nil || q.Status != gate.Denied {
		t.Fatal(err, q)
	}
	if _, err := Act(p, r, wire, func(q gate.RequestInfo) (any, error) { ran++; return nil, nil }, ts(5)); !strings.Contains(why(err), "not allowed") || ran != 0 {
		t.Error(why(err), ran)
	}
	if _, err := Answer(p, r, "approve", wire, "person:ana", sk, ts(5)); !strings.Contains(why(err), "already decided") || !Audit(p, r).Ok {
		t.Error(why(err))
	}
}

func TestTheEndOfAnApprovalHoldsInTheNextFile(t *testing.T) {
	r := rules(t)
	for _, late := range []string{ts(5), ts(6)} {
		p := t.TempDir() + "/log.json"
		if err := Init(p, 2); err != nil {
			t.Fatal(err)
		}
		wire := lateWire(t, p, r)
		if _, err := Request(p, r, "agent:a", "a note", "notes", nil, ts(4)); err != nil { // goes on in a new file
			t.Fatal(err)
		}
		if files, err := Parts(p); err != nil || len(files) != 2 {
			t.Fatal(err, len(files))
		}
		_, err := Act(p, r, wire, func(q gate.RequestInfo) (any, error) { return "sent", nil }, late)
		if late == ts(5) && err != nil || late == ts(6) && !strings.Contains(why(err), "not allowed") || !Audit(p, r).Ok {
			t.Error(late, why(err))
		}
	}
}
