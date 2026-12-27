package gate

// A yes that ends, and a no that takes a yes back (27 Dec 2026). The same story in every language.

import (
	"reflect"
	"testing"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/signature"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-2/record"
)

const t9, t9l, ben = "2026-11-22T10:09:00Z", "2026-11-22T10:09:01Z", "person:ben"

var ending = Rules{"two": {Approval: true, Approvers: []string{ana, ben}, Needs: 2}, "one": {Approval: true}}

// endingLog is a request that needs two, one yes without an end and one good until t9.
func endingLog(t *testing.T) (asked, approved []chain.Link, id string) {
	m := must(t)
	asked = m(Request(ending, chain.Empty(), "agent:pay-1", "wire 25000 to ACME", "two", "2026-11-22T10:00:00Z", map[string]any{"amount": 25000}))
	id = chain.Head(asked)
	return asked, m(ApproveUntil(ending, m(Approve(ending, asked, ana, id, t5)), ben, id, t5, t9)), id
}

// carryOf is a new file that goes on from log, the one open request of it with other ends; "" leaves them as they are.
func carryOf(t *testing.T, log []chain.Link, until any) []chain.Link {
	t.Helper()
	open := []any{}
	for _, q := range must2(t)(Requests(ending, log)) {
		row := q.Value()
		if until != "" {
			row["until"] = until
		}
		open = append(open, row)
	}
	r, err := record.Make("keeper", "carry", "carry", t9, map[string]any{"kind": "carry", "file": 1, "open": open, "ended": []any{}})
	if err != nil {
		t.Fatal(err)
	}
	return must(t)(record.Add(chain.Empty(), r))
}

func TestEndsSignedAndShared(t *testing.T) {
	signed := Rules{"wire-transfer": {Approval: true, Approvers: []string{ana, ben}, Keys: map[string]string{ana: pk}}}
	m := must(t)
	w1 := m(Request(signed, chain.Empty(), "agent:pay-1", "wire 9000 to ACME", "wire-transfer", "2026-11-22T10:00:00Z", map[string]any{"amount": 9000}))
	wire := chain.Head(w1)
	plain, _ := signature.Sign(ApprovalMessage("approval", wire, ana, t5), sk)
	until, _ := signature.Sign(ApprovalMessage("approval", wire, ana, t5, t9), sk)
	w5 := m(ApproveUntil(signed, w1, ana, wire, t5, t9, until))
	begun := m(Start(signed, w5, wire, t9))
	_, e3, _ := endingLog(t)
	for got, want := range map[string]string{until: "c50c073f41203c394d2992b0138593bfa99eb66150643a998465556729865caff58293bb39aaff2d53f40de28771b7f0f22be96af5728e80fb52dbe409b43209",
		chain.Head(w5): "a42dfc953b71046af7c4aed977d4fda4568887e527be9d76241b0fd6ae3d146f", chain.Head(begun): "069dd6a943fdf72906ac25ca745f5624c30e5d217f1155981fb1569484ee5690",
		chain.Head(e3): "6923c24145f1305c602e101deaadfb5f8fe00beb6af6088963347be539bb273d", chain.Head(carryOf(t, e3, "")): "b6e6a21b1eb50a8405806de5c0a1c3e00558ef4f082c5d561e688a7a80ecf8a0"} {
		if got != want {
			t.Errorf("shared vector: got %s, want %s", got, want)
		}
	}
	// good up to its end and not a second longer; what started in time may end later
	if s, _ := Status(signed, begun, wire); s != Started || !Audit(signed, m(Finish(signed, begun, wire, "2026-11-22T11:00:00Z"))).Ok {
		t.Error("a start at the end of the yes must be taken")
	}
	late := slip(t, w5, "agent:pay-1", "start", "wire-transfer", t9l, map[string]any{"kind": "start", "ref": wire})
	if c := Audit(signed, late); c != (record.Check{At: 2, Reason: "not allowed"}) {
		t.Errorf("a start after the end: %+v", c)
	}
	for name, c := range map[string][2]string{
		"start after the end": {why(Start(signed, w5, wire, t9l)), "gate: not allowed"}, "done after the end": {why(Finish(signed, w5, wire, t9l)), "gate: not allowed"},
		"an end that is not signed": {why(ApproveUntil(signed, w1, ana, wire, t5, t9, plain)), "gate: bad signature"}, "the end left out": {why(Approve(signed, w1, ana, wire, t5, until)), "gate: bad signature"},
		"another end": {why(ApproveUntil(signed, w1, ana, wire, t5, t9l, until)), "gate: bad signature"}} {
		if c[0] != c[1] {
			t.Errorf("%s: got %q, want %q", name, c[0], c[1])
		}
	}
}

func TestAnEndIsATime(t *testing.T) {
	e1, _, id := endingLog(t)
	for _, odd := range []any{"", "tomorrow", "2026-11-22", "2026-11-22T10:09:00z", 7, true, []any{}, map[string]any{}} {
		if c := Audit(ending, slip(t, e1, ana, "approve", "two", t5, map[string]any{"kind": "approval", "ref": id, "until": odd})); c != (record.Check{At: 1, Reason: "not a gate record"}) {
			t.Errorf("%v: %+v", odd, c)
		}
	}
	none := slip(t, e1, ana, "approve", "two", t5, map[string]any{"kind": "approval", "ref": id, "until": nil})
	if !Audit(ending, none).Ok || must2(t)(Requests(ending, none))[0].Until != nil {
		t.Error("null is no end")
	}
	if !Audit(ending, slip(t, e1, ana, "deny", "two", t5, map[string]any{"kind": "denial", "ref": id, "until": "tomorrow"})).Ok {
		t.Error("a no has no end")
	}
}

func TestAfterTheEndTheRequestWaits(t *testing.T) {
	_, e3, id := endingLog(t)
	now, then, late := must2(t)(Requests(ending, e3))[0], must2(t)(RequestsAt(ending, e3, t9))[0], must2(t)(RequestsAt(ending, e3, t9l))[0]
	if now.Status != Allowed || !reflect.DeepEqual(now, then) || !reflect.DeepEqual(now.Until, []string{"", t9}) {
		t.Fatalf("%+v %+v", now, then)
	}
	if late.Status != Waiting || !reflect.DeepEqual(late.Approvals, []string{ana}) || late.Until != nil {
		t.Fatalf("%+v", late)
	}
	if got := why(Approve(ending, e3, ben, id, t9)); got != "gate: already decided" {
		t.Error(got)
	}
	if got := why(Approve(ending, e3, ana, id, t9l)); got != "gate: already approved by this person" {
		t.Error(got)
	}
	again := must(t)(ApproveUntil(ending, e3, ben, id, t9l, t9l))
	if q := must2(t)(Requests(ending, again))[0]; q.Status != Allowed || !reflect.DeepEqual(q.Until, []string{"", t9l}) || why(Start(ending, again, id, t9l)) != "accepted" {
		t.Errorf("%+v", q)
	}
}

func TestACarryRecordHoldsTheEnds(t *testing.T) {
	_, e3, id := endingLog(t)
	next := carryOf(t, e3, "")
	if !Audit(ending, next).Ok || !reflect.DeepEqual(must2(t)(Requests(ending, next)), must2(t)(Requests(ending, e3))) {
		t.Fatalf("%+v", Audit(ending, next))
	}
	if why(Start(ending, next, id, t9)) != "accepted" || why(Start(ending, next, id, t9l)) != "gate: not allowed" {
		t.Error("the end must hold in the new file")
	}
	for _, odd := range []any{[]any{}, []any{t9}, []any{nil, nil}, []any{nil, t9, nil}, []any{nil, "tomorrow"}, []any{nil, ""}, []any{nil, 7}, map[string]any{ben: t9}, t9, 0, nil} {
		if c := Audit(ending, carryOf(t, e3, odd)); c != (record.Check{At: 0, Reason: "carry record is not well formed"}) {
			t.Errorf("%v: %+v", odd, c)
		}
	}
}

func TestANoTakesAYesBackUntilTheActionStarts(t *testing.T) {
	m := must(t)
	asked := m(Request(ending, chain.Empty(), bot, "x", "one", "2026-11-22T10:00:00Z", nil))
	id := chain.Head(asked)
	yes := m(Approve(ending, asked, ana, id, t5))
	for _, who := range []string{ana, ben} {
		no := m(Deny(ending, yes, who, id, t5))
		if s, _ := Status(ending, no, id); s != Denied || why(Start(ending, no, id, t5)) != "gate: not allowed" || why(Approve(ending, no, ana, id, t5)) != "gate: already decided" {
			t.Errorf("%s: %s", who, s)
		}
	}
	begun := m(Start(ending, yes, id, t5))
	for _, c := range [][2]string{{why(Deny(ending, yes, bot, id, t5)), "gate: self approval"}, {why(Deny(ending, begun, ana, id, t5)), "gate: already decided"},
		{why(Deny(ending, m(Finish(ending, begun, id, t5)), ana, id, t5)), "gate: already decided"}} {
		if c[0] != c[1] {
			t.Errorf("got %q, want %q", c[0], c[1])
		}
	}
}
