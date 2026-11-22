package gate

import (
	"testing"

	"github.com/jmartinmatias/uncode.it/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/go/level-2/record"
)

var rules = Rules{
	"refunds-over-50":  {Approval: true, Approvers: []string{"person:ana", "person:ben"}},
	"refunds-under-50": {},
	"delete-account":   {Approval: true},
}

const bot, t2, t6 = "agent:support-1", "2026-11-22T10:02:00Z", "2026-11-22T10:06:00Z"

func must(t *testing.T) func([]chain.Link, error) []chain.Link {
	return func(log []chain.Link, err error) []chain.Link {
		t.Helper()
		if err != nil {
			t.Fatal(err)
		}
		return log
	}
}

func why(_ []chain.Link, err error) string {
	if err == nil {
		return "accepted"
	}
	return err.Error()
}

func st(t *testing.T, log []chain.Link, id string) string {
	t.Helper()
	s, err := Status(rules, log, id)
	if err != nil {
		t.Fatal(err)
	}
	return s
}

// story builds the five steps: a[1] to a[5] are the logs after each, small and big the request ids.
func story(t *testing.T) (a [6][]chain.Link, small, big string) {
	t.Helper()
	m := must(t)
	a[1] = m(Request(rules, chain.Empty(), bot, "refund order 1042", "refunds-under-50", "2026-11-22T10:00:00Z", map[string]any{"amount": 12.5}))
	small = chain.Head(a[1])
	a[2] = m(Finish(rules, a[1], small, "2026-11-22T10:00:01Z"))
	a[3] = m(Request(rules, a[2], bot, "refund order 1043", "refunds-over-50", "2026-11-22T10:01:00Z", map[string]any{"amount": 80}))
	big = chain.Head(a[3])
	a[4] = m(Approve(rules, a[3], "person:ana", big, "2026-11-22T10:05:00Z"))
	a[5] = m(Finish(rules, a[4], big, "2026-11-22T10:05:01Z"))
	return
}

func slip(t *testing.T, log []chain.Link, who, what, rule, when string, detail any) []chain.Link {
	t.Helper()
	r, err := record.Make(who, what, rule, when, detail)
	if err != nil {
		t.Fatal(err)
	}
	return must(t)(record.Add(log, r))
}

func TestSharedVectors(t *testing.T) {
	a, _, big := story(t)
	if chain.Head(a[5]) != "4e139733498607a455f33d558511f1a1ba323b8a644c81357a4c01a017d3864f" || big != "38e7b62611f954362340a647867974ff795a649109b0a707194483be7ac10898" {
		t.Fatalf("head %s, big %s", chain.Head(a[5]), big)
	}
}

func TestStatusesAndAudit(t *testing.T) {
	a, small, big := story(t)
	if c := Audit(rules, a[5]); c != (record.Check{Ok: true, At: -1}) || !Audit(rules, chain.Empty()).Ok {
		t.Fatalf("audit = %+v", c)
	}
	if st(t, a[1], small) != Allowed || st(t, a[2], small) != Done || st(t, a[3], big) != Waiting ||
		st(t, a[4], big) != Allowed || st(t, a[5], big) != Done || st(t, a[3], "nope") != Unknown {
		t.Fatal("wrong status along the way")
	}
}

func TestRefusals(t *testing.T) {
	a, small, big := story(t)
	denied := must(t)(Deny(rules, a[3], "person:ben", big, t2))
	del := must(t)(Request(rules, chain.Empty(), bot, "delete account 7", "delete-account", "2026-11-22T10:00:00Z", nil))
	cases := []struct{ name, got, want string }{
		{"waiting cannot run", why(Finish(rules, a[3], big, t2)), "gate: not allowed"},
		{"self approval", why(Approve(rules, a[3], bot, big, t2)), "gate: self approval"},
		{"not listed", why(Approve(rules, a[3], "person:eve", big, t2)), "gate: not an approver"},
		{"empty list, self", why(Approve(rules, del, bot, chain.Head(del), t2)), "gate: self approval"},
		{"empty list, anyone else", why(Approve(rules, del, "person:eve", chain.Head(del), t2)), "accepted"},
		{"denied cannot run", why(Finish(rules, denied, big, t6)), "gate: not allowed"},
		{"denied is final", why(Approve(rules, denied, "person:ana", big, t6)), "gate: already decided"},
		{"runs once", why(Finish(rules, a[5], big, t6)), "gate: not allowed"},
		{"free rule runs once", why(Finish(rules, a[2], small, t6)), "gate: not allowed"},
		{"approved once", why(Approve(rules, a[4], "person:ben", big, t6)), "gate: already decided"},
		{"unknown rule", why(Request(rules, chain.Empty(), bot, "x", "made-up-rule", t2, nil)), "gate: unknown rule"},
		{"unknown request", why(Approve(rules, a[3], "person:ana", small+"x", t2)), "gate: no such request"},
		{"needless approval", why(Approve(rules, a[1], "person:ana", small, "2026-11-22T10:00:01Z")), "gate: no approval needed"},
		{"back in time", why(Approve(rules, a[3], "person:ana", big, "2026-11-22T09:00:00Z")), "record: time goes backwards"},
	}
	for _, c := range cases {
		if c.got != c.want {
			t.Errorf("%s: got %q, want %q", c.name, c.got, c.want)
		}
	}
	if st(t, denied, big) != Denied {
		t.Error("a denied request must read denied")
	}
}

func TestAuditFindsWhatWentAroundTheGate(t *testing.T) {
	a, _, big := story(t)
	over := "refunds-over-50"
	forged := append([]chain.Link{}, a[5]...)
	ben, _ := record.FromValue(forged[3].Entry)
	ben.Who = "person:ben"
	forged[3].Entry = ben.Value()
	strict := Rules{"refunds-over-50": {Approval: true, Approvers: []string{"person:ben"}}, "refunds-under-50": {}}
	cases := []struct {
		name string
		got  record.Check
		want record.Check
	}{
		{"done past the gate", Audit(rules, slip(t, a[3], bot, "done", over, t2, map[string]any{"kind": "done", "ref": big})), record.Check{At: 3, Reason: "not allowed"}},
		{"self approval", Audit(rules, slip(t, a[3], bot, "approve", over, t2, map[string]any{"kind": "approval", "ref": big})), record.Check{At: 3, Reason: "self approval"}},
		{"wrong actor", Audit(rules, slip(t, a[4], "person:eve", "done", over, t6, map[string]any{"kind": "done", "ref": big})), record.Check{At: 4, Reason: "wrong actor"}},
		{"plain record", Audit(rules, slip(t, a[5], bot, "note", "none", t6, nil)), record.Check{At: 5, Reason: "not a gate record"}},
		{"ref not text", Audit(rules, slip(t, a[5], bot, "done", over, t6, map[string]any{"kind": "done", "ref": 7})), record.Check{At: 5, Reason: "no such request"}},
		{"edited approver", Audit(rules, forged), record.Check{At: 3, Reason: "broken link"}},
		{"stricter rules", Audit(strict, a[5]), record.Check{At: 3, Reason: "not an approver"}},
	}
	for _, c := range cases {
		if c.got != c.want {
			t.Errorf("%s: got %+v, want %+v", c.name, c.got, c.want)
		}
	}
}

func TestBadLogAndPurity(t *testing.T) {
	a, _, big := story(t)
	bad, _ := chain.Append(a[5], "free text")
	if got := why(Request(rules, bad, bot, "x", "refunds-under-50", "2026-11-22T10:07:00Z", nil)); got != "gate: the log does not check out" {
		t.Errorf("bad log: %q", got)
	}
	if _, err := Status(rules, bad, big); err == nil {
		t.Error("status of a bad log must be an error")
	}
	before := chain.Head(a[3])
	must(t)(Approve(rules, a[3], "person:ana", big, "2026-11-22T10:05:00Z"))
	if len(a[3]) != 3 || chain.Head(a[3]) != before || st(t, a[3], big) != Waiting {
		t.Error("the gate changed the log it was given")
	}
}
