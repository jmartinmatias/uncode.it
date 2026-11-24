package gate

import (
	"testing"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/signature"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-2/record"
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

// Signed approvals. The key pair is the public test key of RFC 8032, test 1, not a secret.
const (
	sk  = "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60"
	pk  = "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
	pk2 = "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c"
	t5  = "2026-11-22T10:05:00Z"
)

func TestSignedApprovals(t *testing.T) {
	signed := Rules{"wire-transfer": {Approval: true, Approvers: []string{"person:ana", "person:ben"}, Keys: map[string]string{"person:ana": pk}}}
	m := must(t)
	w1 := m(Request(signed, chain.Empty(), "agent:pay-1", "wire 9000 to ACME", "wire-transfer", "2026-11-22T10:00:00Z", map[string]any{"amount": 9000}))
	wire := chain.Head(w1)
	yes, _ := signature.Sign(ApprovalMessage("approval", wire, "person:ana", t5), sk)
	no, _ := signature.Sign(ApprovalMessage("denial", wire, "person:ana", t5), sk)
	w2 := m(Approve(signed, w1, "person:ana", wire, t5, yes))
	w3 := m(Finish(signed, w2, wire, "2026-11-22T10:05:01Z"))
	if wire != "6f21277d2e49547860a93afb92c53e1643a8c980620893855db4f2e28381a059" || yes != "a6836100ff1a95f867dda3c40023fb2415d1d7926c1201444394b23d51fe55b6a9259d6a77af7a227536110ff4243891089a3eeb1f60e0c0bf0647d5be2e130c" || no != "5cc91a699c5a08cd6b4e1d65a367ad5034ac9e76915b1db6862eb975c2b605be895845344e368a006187f2a9273baf346126adaec893ee75bd77986c712c8807" || chain.Head(w3) != "cc8baa5187f197c76e4027343830fb1250d3c7c5c203d9c7f24a539bc6dc7e38" {
		t.Fatalf("shared vectors differ: %s %s %s %s", wire, yes, no, chain.Head(w3))
	}
	if s, _ := Status(signed, w2, wire); s != Allowed || !Audit(signed, w3).Ok {
		t.Fatal("a signed approval must be accepted and pass the audit")
	}
	other := m(Request(signed, w3, "agent:pay-1", "wire 9000 to ACME", "wire-transfer", "2026-11-22T11:00:00Z", map[string]any{"amount": 9000}))
	cases := []struct{ name, got, want string }{
		{"no signature", why(Approve(signed, w1, "person:ana", wire, t5)), "gate: bad signature"},
		{"empty signature", why(Approve(signed, w1, "person:ana", wire, t5, "")), "gate: bad signature"},
		{"a no used as a yes", why(Approve(signed, w1, "person:ana", wire, t5, no)), "gate: bad signature"},
		{"a no as a no", why(Deny(signed, w1, "person:ana", wire, t5, no)), "accepted"},
		{"another time", why(Approve(signed, w1, "person:ana", wire, "2026-11-22T10:05:01Z", yes)), "gate: bad signature"},
		{"another person", why(Approve(signed, w1, "person:ben", wire, t5, yes)), "gate: no key for approver"},
		{"another request", why(Approve(signed, other, "person:ana", chain.Head(other), "2026-11-22T11:05:00Z", yes)), "gate: bad signature"},
	}
	for _, c := range cases {
		if c.got != c.want {
			t.Errorf("%s: got %q, want %q", c.name, c.got, c.want)
		}
	}
	swapped := Rules{"wire-transfer": {Approval: true, Approvers: []string{"person:ana"}, Keys: map[string]string{"person:ana": pk2}}}
	if c := Audit(swapped, w3); c != (record.Check{At: 1, Reason: "bad signature"}) {
		t.Errorf("swapped key: %+v", c)
	}
	unsigned := slip(t, w1, "person:ana", "approve", "wire-transfer", t5, map[string]any{"kind": "approval", "ref": wire})
	if c := Audit(signed, unsigned); c != (record.Check{At: 1, Reason: "bad signature"}) {
		t.Errorf("unsigned approval slipped in: %+v", c)
	}
}

func TestTwoApprovers(t *testing.T) {
	two := Rules{"wire-over-10000": {Approval: true, Approvers: []string{"person:ana", "person:ben", "person:cho"}, Needs: 2}}
	m := must(t)
	x1 := m(Request(two, chain.Empty(), "agent:pay-1", "wire 25000 to ACME", "wire-over-10000", "2026-11-22T10:00:00Z", map[string]any{"amount": 25000}))
	id := chain.Head(x1)
	x2 := m(Approve(two, x1, "person:ana", id, "2026-11-22T10:05:00Z"))
	x3 := m(Approve(two, x2, "person:ben", id, "2026-11-22T10:06:00Z"))
	x4 := m(Finish(two, x3, id, "2026-11-22T10:06:01Z"))
	if id != "364223e09513d6fdb68c5c23dfcff1db35308b5eac3960a3c9edad01985bac3d" || chain.Head(x4) != "b1c5ea8b3ec321a90c946c468ff7d2197a20c053a6166fc86454b4f926b03f1a" {
		t.Fatalf("shared vectors differ: %s %s", id, chain.Head(x4))
	}
	s2, _ := Status(two, x2, id)
	s3, _ := Status(two, x3, id)
	a2, _ := Approvals(two, x2, id)
	a3, _ := Approvals(two, x3, id)
	if s2 != Waiting || s3 != Allowed || len(a2) != 1 || len(a3) != 2 || a3[1] != "person:ben" || !Audit(two, x4).Ok {
		t.Fatalf("statuses %s %s, approvals %v %v", s2, s3, a2, a3)
	}
	denied := m(Deny(two, x2, "person:cho", id, "2026-11-22T10:06:00Z"))
	impossible := Rules{"x": {Approval: true, Approvers: []string{"person:ana", "agent:pay-1"}, Needs: 2}}
	cases := []struct{ name, got, want string }{
		{"one is not enough", why(Finish(two, x2, id, "2026-11-22T10:06:00Z")), "gate: not allowed"},
		{"same person twice", why(Approve(two, x2, "person:ana", id, "2026-11-22T10:06:00Z")), "gate: already approved by this person"},
		{"a third is not needed", why(Approve(two, x3, "person:cho", id, "2026-11-22T10:07:00Z")), "gate: already decided"},
		{"one no outweighs one yes", why(Approve(two, denied, "person:ben", id, "2026-11-22T10:07:00Z")), "gate: already decided"},
		{"a rule that cannot be met", why(Request(impossible, chain.Empty(), "agent:pay-1", "w", "x", "2026-11-22T10:00:00Z", nil)), "gate: rule asks for more approvers than it lists"},
	}
	for _, c := range cases {
		if c.got != c.want {
			t.Errorf("%s: got %q, want %q", c.name, c.got, c.want)
		}
	}
	three := Rules{"wire-over-10000": {Approval: true, Approvers: []string{"person:ana", "person:ben", "person:cho"}, Needs: 3}}
	if c := Audit(three, x4); c != (record.Check{At: 3, Reason: "not allowed"}) {
		t.Errorf("audit against three: %+v", c)
	}
}

func TestEffects(t *testing.T) {
	fx := Rules{"send-email": {}, "wire": {Approval: true, Approvers: []string{"person:ana"}}}
	m := must(t)
	e1 := m(Request(fx, chain.Empty(), "agent:mail-1", "email customer 7", "send-email", "2026-11-22T10:00:00Z", map[string]any{"to": "c7"}))
	mail := chain.Head(e1)
	e2 := m(Start(fx, e1, mail, "2026-11-22T10:00:01Z"))
	e3 := m(Finish(fx, e2, mail, "2026-11-22T10:00:02Z", map[string]any{"sent": true, "id": "m-1"}))
	f3 := m(Fail(fx, e2, mail, "2026-11-22T10:00:05Z", "timed out: outcome unknown"))
	if mail != "84c77e46d73d3e4c19589d381b0cbff6ba90b90fb5185093cd8305841cbbd54b" || chain.Head(e3) != "4322ac71ed0cea19a113611a1c326d600fc8b9be3c2fc014e7a1a888c65f0bab" || chain.Head(f3) != "3c8716298cca775530210772a78ee1feb32c5a2416c9341c51afcb1349b8d4a7" {
		t.Fatalf("shared vectors differ: %s %s %s", mail, chain.Head(e3), chain.Head(f3))
	}
	for i, c := range []struct {
		log  []chain.Link
		want string
	}{{e1, Allowed}, {e2, Started}, {e3, Done}, {f3, Failed}} {
		if s, _ := Status(fx, c.log, mail); s != c.want || !Audit(fx, c.log).Ok {
			t.Errorf("step %d: status %s, want %s", i, s, c.want)
		}
	}
	w := m(Request(fx, chain.Empty(), "agent:pay-1", "wire 1", "wire", "2026-11-22T10:00:00Z", nil))
	cases := []struct{ name, got, want string }{
		{"start twice", why(Start(fx, e2, mail, "2026-11-22T10:00:06Z")), "gate: not allowed"},
		{"start after done", why(Start(fx, e3, mail, "2026-11-22T10:00:06Z")), "gate: not allowed"},
		{"start after failure", why(Start(fx, f3, mail, "2026-11-22T10:00:06Z")), "gate: not allowed"},
		{"done after failure", why(Finish(fx, f3, mail, "2026-11-22T10:00:06Z")), "gate: not allowed"},
		{"fail twice", why(Fail(fx, f3, mail, "2026-11-22T10:00:06Z", "again")), "gate: not started"},
		{"fail before start", why(Fail(fx, e1, mail, "2026-11-22T10:00:01Z", "x")), "gate: not started"},
		{"start while waiting", why(Start(fx, w, chain.Head(w), "2026-11-22T10:00:01Z")), "gate: not allowed"},
	}
	for _, c := range cases {
		if c.got != c.want {
			t.Errorf("%s: got %q, want %q", c.name, c.got, c.want)
		}
	}
	again := slip(t, e3, "agent:mail-1", "start", "send-email", "2026-11-22T10:00:03Z", map[string]any{"kind": "start", "ref": mail})
	if c := Audit(fx, again); c != (record.Check{At: 3, Reason: "not allowed"}) {
		t.Errorf("second start slipped in: %+v", c)
	}
}

func TestRequests(t *testing.T) {
	rq := Rules{"wire-over-10000": {Approval: true, Approvers: []string{"person:ana", "person:ben", "person:cho"}, Needs: 2}, "lookups": {}}
	m := must(t)
	q1 := m(Request(rq, chain.Empty(), "agent:pay-1", "wire 25000 to ACME", "wire-over-10000", "2026-11-22T10:00:00Z", map[string]any{"amount": 25000}))
	q2 := m(Approve(rq, q1, "person:ana", chain.Head(q1), "2026-11-22T10:05:00Z"))
	q3 := m(Request(rq, q2, "agent:pay-1", "look up INV-7", "lookups", "2026-11-22T10:05:30Z", nil))
	q4 := m(Start(rq, q3, chain.Head(q3), "2026-11-22T10:05:31Z"))
	rs, err := Requests(rq, q4)
	if err != nil || len(rs) != 2 || rs[0].Status != Waiting || len(rs[0].Approvals) != 1 || rs[1].Status != Started || rs[1].ID != chain.Head(q3) {
		t.Fatalf("requests = %+v, %v", rs, err)
	}
	plain := make([]any, len(rs))
	for i, q := range rs {
		plain[i] = q.Value()
	}
	if h, _ := hash.Hash(plain); h != "44e88d951d3868d3d41518de23beecd8bc9e7e2cfb4212af62093ca5a1d50a75" {
		t.Errorf("shared vector differs: %s", h)
	}
	if none, _ := Requests(rq, chain.Empty()); len(none) != 0 {
		t.Error("an empty log has no requests")
	}
}

func TestChecks(t *testing.T) {
	ck := Rules{
		"close-checked": {Approval: true, Approvers: []string{"person:ana"}, Check: true, Checkers: []string{"person:ana"}, Keys: map[string]string{"person:ana": pk}},
		"tidy":          {Check: true},
	}
	m := must(t)
	c1 := m(Request(ck, chain.Empty(), "agent:wo-1", "close: push the commits", "close-checked", "2026-11-22T10:00:00Z", map[string]any{"check": "git status"}))
	cid := chain.Head(c1)
	bad, good := map[string]any{"exit": 1, "output": "13 lines"}, map[string]any{"exit": 0, "output": "0 lines"}
	sigFail, _ := signature.Sign(CheckMessage(cid, "person:ana", "2026-11-22T10:01:00Z", false, bad), sk)
	sigPass, _ := signature.Sign(CheckMessage(cid, "person:ana", "2026-11-22T10:02:00Z", true, good), sk)
	sigYes, _ := signature.Sign(ApprovalMessage("approval", cid, "person:ana", "2026-11-22T10:03:00Z"), sk)
	c2 := m(Checked(ck, c1, "person:ana", cid, "2026-11-22T10:01:00Z", false, bad, sigFail))
	c3 := m(Checked(ck, c2, "person:ana", cid, "2026-11-22T10:02:00Z", true, good, sigPass))
	c4 := m(Approve(ck, c3, "person:ana", cid, "2026-11-22T10:03:00Z", sigYes))
	if cid != "d11045c8647814bd45d5105b50b74296c55b07c7054bcf1e482ee291f30f502f" || sigFail != "25c4190e3b830e950495bf6be96f56c4149732467a6e69bf677f80e34f28792c5ddddafe85861a3d95a8c8568b08f939f5b2cd8cab0dac5336abae6b7799b40a" || sigPass != "4179b49060deaa0378dc456e3ede13a1a0ccf975b1b53d784ed368473b1b623ff95de12839f3cf87df147ef10ac47cb7aba1b62ff0acb282fcdc551ff1599909" || chain.Head(c4) != "1a2eb407f6a26f55f2f070ae0dcc7ab0fdfc9fc98fc827176026360e2768bb5e" {
		t.Fatalf("shared vectors differ: %s %s", cid, chain.Head(c4))
	}
	r1, _ := Requests(ck, c1)
	r2, _ := Requests(ck, c2)
	r3, _ := Requests(ck, c3)
	s3, _ := Status(ck, c3, cid)
	s4, _ := Status(ck, c4, cid)
	if r1[0].Checked != nil || r2[0].Checked == nil || *r2[0].Checked || r3[0].Checked == nil || !*r3[0].Checked || s3 != Waiting || s4 != Allowed || !Audit(ck, c4).Ok {
		t.Fatal("nothing, then failed, then passed, then approved")
	}
	t1 := m(Request(ck, chain.Empty(), "agent:wo-1", "tidy up", "tidy", "2026-11-22T10:00:00Z", nil))
	tid := chain.Head(t1)
	t2 := m(Checked(ck, t1, "person:bob", tid, "2026-11-22T10:01:00Z", true, nil))
	if a, _ := Status(ck, t1, tid); a != Waiting {
		t.Errorf("a check-only request must wait, got %s", a)
	}
	if b, _ := Status(ck, t2, tid); b != Allowed || chain.Head(t2) != "d769d983dcc469bb08cf6561f9507b2ed901cac3fad8e6012b794d49be82f5cb" {
		t.Errorf("a check-only request opens on the first pass: %s %s", b, chain.Head(t2))
	}
	cases := []struct{ name, got, want string }{
		{"approve unchecked", why(Approve(ck, c1, "person:ana", cid, "2026-11-22T10:03:00Z", sigYes)), "gate: not checked"},
		{"approve after a fail", why(Approve(ck, c2, "person:ana", cid, "2026-11-22T10:03:00Z", sigYes)), "gate: not checked"},
		{"self check", why(Checked(ck, c1, "agent:wo-1", cid, "2026-11-22T10:01:00Z", true, good)), "gate: self check"},
		{"not a checker", why(Checked(ck, c1, "person:eve", cid, "2026-11-22T10:01:00Z", true, good)), "gate: not a checker"},
		{"unsigned", why(Checked(ck, c1, "person:ana", cid, "2026-11-22T10:02:00Z", true, good)), "gate: bad signature"},
		{"a fail flipped to a pass", why(Checked(ck, c1, "person:ana", cid, "2026-11-22T10:01:00Z", true, bad, sigFail)), "gate: bad signature"},
		{"evidence swapped", why(Checked(ck, c1, "person:ana", cid, "2026-11-22T10:02:00Z", true, bad, sigPass)), "gate: bad signature"},
		{"after it opened", why(Checked(ck, t2, "person:bob", tid, "2026-11-22T10:02:00Z", false, nil)), "gate: already decided"},
	}
	for _, c := range cases {
		if c.got != c.want {
			t.Errorf("%s: got %q, want %q", c.name, c.got, c.want)
		}
	}
	slipped := slip(t, c2, "person:ana", "approve", "close-checked", "2026-11-22T10:03:00Z", map[string]any{"kind": "approval", "ref": cid, "sig": sigYes})
	if c := Audit(ck, slipped); c != (record.Check{At: 2, Reason: "not checked"}) {
		t.Errorf("approval before the check passed: %+v", c)
	}
}
