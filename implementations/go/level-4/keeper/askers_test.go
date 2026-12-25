package keeper

// Tests for signed requests on a keeper log (specs/level-3/gate/SPEC.md, "Signed requests
// (13 Dec 2026)"), as the Python keeper has them in test_keeper_askers.py.

import (
	"os"
	"path/filepath"
	"strings"
	"testing"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/signature"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-2/record"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
)

// Test keys, used nowhere else.
var (
	secretA, secretB, secretC = strings.Repeat("11", 32), strings.Repeat("22", 32), strings.Repeat("33", 32)
	publicA, _                = signature.PublicKey(secretA)
	publicB, _                = signature.PublicKey(secretB)
)

const asker, ana, bo = "agent:a", "person:ana", "person:bo"

var askRules = gate.Rules{
	"money": {Approval: true, Approvers: []string{ana, bo}, Keys: map[string]string{ana: publicB, bo: publicA}, Askers: map[string]string{asker: publicA}},
	"free":  {},
}

func n(i int) map[string]any { return map[string]any{"n": i} }

func sigOf(link chain.Link) string {
	d, _ := link.Entry.(map[string]any)["detail"].(map[string]any)
	s, _ := d["sig"].(string)
	return s
}

func paid(gate.RequestInfo) (any, error) { return "paid", nil }

func TestARequestWithTheAskersKeyIsSignedAndTaken(t *testing.T) {
	p := fresh(t)
	id, err := RequestSigned(p, askRules, asker, "pay", "money", n(1), secretA)
	if err != nil {
		t.Fatal(err)
	}
	if statusOf(t, p, askRules, id) != gate.Waiting || !Audit(p, askRules).Ok {
		t.Errorf("status %s, audit %+v", statusOf(t, p, askRules, id), Audit(p, askRules))
	}
	if sigOf(mustLoad(t, p)[0]) == "" {
		t.Error("the signature is not in the record")
	}
}

func TestWithoutAKeyOrWithAnotherKeyItIsRefusedAndNothingIsWritten(t *testing.T) {
	p := fresh(t)
	_, plain := Request(p, askRules, asker, "pay", "money", n(1))
	_, empty := RequestSigned(p, askRules, asker, "pay", "money", n(1), "")
	_, other := RequestSigned(p, askRules, asker, "pay", "money", n(1), secretC)
	_, unlisted := RequestSigned(p, askRules, "agent:x", "pay", "money", n(1), secretA)
	_, notKey := RequestSigned(p, askRules, asker, "pay", "money", n(1), "not a key")
	for name, c := range map[string][2]string{
		"no key":      {why(plain), "gate: bad signature"},
		"empty key":   {why(empty), "gate: bad signature"},
		"another key": {why(other), "gate: bad signature"},
		"unlisted":    {why(unlisted), "gate: no key for asker"},
		"not a key":   {why(notKey), "keeper: that is not a signing key"},
	} {
		if c[0] != c[1] {
			t.Errorf("%s: %s, want %s", name, c[0], c[1])
		}
	}
	if got := len(mustLoad(t, p)); got != 0 {
		t.Errorf("%d records written", got)
	}
}

func TestEachRequestIsSignedForTheHeadItIsAddedTo(t *testing.T) {
	p := fresh(t)
	if _, err := Request(p, askRules, "agent:z", "look", "free", nil); err != nil {
		t.Fatal(err)
	}
	a, errA := RequestSigned(p, askRules, asker, "pay", "money", n(1), secretA, ts(1))
	b, errB := RequestSigned(p, askRules, asker, "pay", "money", n(1), secretA, ts(1)) // the same thing asked again: a new signature
	if errA != nil || errB != nil {
		t.Fatal(errA, errB)
	}
	log := mustLoad(t, p)
	if a == b || sigOf(log[1]) == sigOf(log[2]) || !Audit(p, askRules).Ok {
		t.Errorf("ids %s %s, audit %+v", a, b, Audit(p, askRules))
	}
	// SignRequest is that signature: of the head before the record, with the when the record got
	when, _ := log[1].Entry.(map[string]any)["when"].(string)
	want, err := SignRequest(log[:1], asker, "pay", "money", when, n(1), secretA)
	if err != nil || len(want) != 1 || want[0] != sigOf(log[1]) {
		t.Errorf("SignRequest gives %v (%v), the record holds %s", want, err, sigOf(log[1]))
	}
	if none, err := SignRequest(log, asker, "pay", "money", ts(1), n(1), ""); err != nil || len(none) != 0 {
		t.Errorf("without a key: %v, %v", none, err)
	}
	if _, err := SignRequest(log, asker, "pay", "money", ts(1), n(1), "not a key"); why(err) != "keeper: that is not a signing key" {
		t.Errorf("not a key: %s", why(err))
	}
}

// A stamped rule on a keeper log (gate SPEC, "A request names its rule (24 Dec 2026)"), as the
// Python keeper has it in test_keeper_stamp.py: each request carries the stamp of its rule, signed
// or not, taken from a slip or not, and in the next file too; a log is refused under a changed rule.
func TestRequestsUnderAStampedRuleCarryItsStamp(t *testing.T) {
	stamped := func(change func(*gate.Rule)) gate.Rules {
		money := gate.Rule{Approval: true, Approvers: []string{ana}, Keys: map[string]string{ana: publicB}, Askers: map[string]string{asker: publicA}, Stamped: true}
		if change != nil {
			change(&money)
		}
		return gate.Rules{"money": money, "notes": {Stamped: true}, "free": {}}
	}
	r := stamped(nil)
	p := rollLog(t, 6)
	id, err := RequestSigned(p, r, asker, "pay", "money", n(1), secretA)
	if err != nil {
		t.Fatal(err)
	}
	must(Request(p, r, asker, "look", "free", nil))(t)
	inbox := filepath.Join(t.TempDir(), "inbox")
	must(Submit(inbox, asker, "note", "notes", n(1)))(t)
	if report := must(Ingest(p, r, inbox, nil))(t); len(report.Taken) != 1 {
		t.Fatalf("%+v", report)
	}
	for at, rule := range []string{"money", "free", "notes"} {
		d, _ := mustLoad(t, p)[at].Entry.(map[string]any)["detail"].(map[string]any)
		if got, _ := d["stamp"].(string); got != gate.StampFor(r, rule) {
			t.Fatalf("%s: stamp %q, want %q", rule, got, gate.StampFor(r, rule))
		}
	}
	for i := 2; i < 6; i++ { // the log goes on in new files
		must(RequestSigned(p, r, asker, "pay", "money", n(i), secretA))(t)
	}
	if files := len(must(Parts(p))(t)); files < 2 || !Audit(p, r).Ok {
		t.Fatalf("%d files, audit %+v", files, Audit(p, r))
	}
	before, _ := os.ReadFile(p)
	other := stamped(func(m *gate.Rule) {
		m.Approvers = []string{ana, bo}
		m.Keys = map[string]string{ana: publicB, bo: publicA}
	})
	if _, err := Answer(p, other, "approve", id, bo, secretA); err == nil || Audit(p, other).Ok {
		t.Fatalf("under a changed rule: %v, audit %+v", err, Audit(p, other))
	}
	if after, _ := os.ReadFile(p); string(after) != string(before) {
		t.Fatal("something was written under a changed rule")
	}
	if q, err := Answer(p, r, "approve", id, ana, secretB); err != nil || q.Status != gate.Allowed || !Audit(p, r).Ok {
		t.Fatal(q, err, Audit(p, r))
	}
}

func TestTheHolderOfTheAskersKeyCannotApproveUnderAnotherName(t *testing.T) {
	p := fresh(t)
	id, err := RequestSigned(p, askRules, asker, "pay", "money", n(1), secretA)
	if err != nil {
		t.Fatal(err)
	}
	if _, err := Answer(p, askRules, "approve", id, bo, secretA); why(err) != "gate: self approval" {
		t.Errorf("the asker's key under another name: %s", why(err))
	}
	if _, err := Answer(p, askRules, "deny", id, bo, secretA); why(err) != "gate: self approval" {
		t.Errorf("a denial with the asker's key: %s", why(err))
	}
	if q, err := Answer(p, askRules, "approve", id, ana, secretB); err != nil || q.Status != gate.Allowed {
		t.Fatal(err, q.Status)
	}
	if out, err := Act(p, askRules, id, paid); err != nil || !out.Ok {
		t.Fatal(err, out)
	}
	if statusOf(t, p, askRules, id) != gate.Done || !Audit(p, askRules).Ok {
		t.Errorf("status %s, audit %+v", statusOf(t, p, askRules, id), Audit(p, askRules))
	}
}

func TestTheHolderOfTheAskersKeyCannotCheckUnderAnotherName(t *testing.T) {
	r := gate.Rules{"looked": {Check: true, Keys: map[string]string{ana: publicB, bo: publicA}, Askers: map[string]string{asker: publicA}}}
	p := fresh(t)
	id, err := RequestSigned(p, r, asker, "pay", "looked", n(1), secretA)
	if err != nil {
		t.Fatal(err)
	}
	pass := func(gate.RequestInfo) (bool, any) { return true, nil }
	if _, err := Check(p, r, id, bo, pass, secretA); why(err) != "gate: self check" {
		t.Errorf("the asker's key under another name: %s", why(err))
	}
	if q, err := Check(p, r, id, ana, pass, secretB); err != nil || q.Status != gate.Allowed {
		t.Errorf("%v, status %s", err, q.Status)
	}
}

func TestASignedRequestCopiedIntoTheFileFailsTheAudit(t *testing.T) {
	p := fresh(t)
	if _, err := RequestSigned(p, askRules, asker, "pay", "money", n(1), secretA); err != nil {
		t.Fatal(err)
	}
	log := mustLoad(t, p)
	first, _ := record.FromValue(log[0].Entry)
	twice, err := record.Add(log, first)
	if err != nil {
		t.Fatal(err)
	}
	if err := Save(p, twice); err != nil {
		t.Fatal(err)
	}
	if v := Audit(p, askRules); v != (Verdict{false, 1, "bad signature"}) {
		t.Errorf("audit %+v", v)
	}
}

func TestASlipUnderARuleWithAskersIsRefused(t *testing.T) {
	p, inbox := fresh(t), filepath.Join(t.TempDir(), "inbox")
	if _, err := Submit(inbox, asker, "pay", "money", n(1)); err != nil {
		t.Fatal(err)
	}
	report, err := Ingest(p, askRules, inbox, nil)
	if err != nil {
		t.Fatal(err)
	}
	if len(report.Taken) != 0 || len(report.Refused) != 1 || report.Refused[0].Reason != "gate: bad signature" {
		t.Errorf("report %+v", report)
	}
	if got := len(mustLoad(t, p)); got != 0 {
		t.Errorf("%d records written", got)
	}
}

func TestSignedRequestsLiveThroughANewFile(t *testing.T) {
	p := filepath.Join(t.TempDir(), "log.json")
	if err := Init(p, 4); err != nil {
		t.Fatal(err)
	}
	first, err := RequestSigned(p, askRules, asker, "pay", "money", n(0), secretA)
	if err != nil {
		t.Fatal(err)
	}
	for i := 1; i < 7; i++ {
		id, err := RequestSigned(p, askRules, asker, "pay", "money", n(i), secretA)
		if err != nil {
			t.Fatal(err)
		}
		if _, err := Answer(p, askRules, "approve", id, ana, secretB); err != nil {
			t.Fatal(err)
		}
		if out, err := Act(p, askRules, id, paid); err != nil || !out.Ok {
			t.Fatal(err, out)
		}
		if statusOf(t, p, askRules, id) != gate.Done {
			t.Fatalf("request %d is %s", i, statusOf(t, p, askRules, id))
		}
	}
	parts, err := Parts(p)
	if err != nil || len(parts) < 3 || !Audit(p, askRules).Ok {
		t.Fatalf("%d files (%v), audit %+v", len(parts), err, Audit(p, askRules))
	}
	// the first request is still open, carried into the newest file: the asker's key still decides nothing
	if _, err := Answer(p, askRules, "approve", first, bo, secretA); why(err) != "gate: self approval" {
		t.Errorf("after the rollover: %s", why(err))
	}
	if q, err := Answer(p, askRules, "approve", first, ana, secretB); err != nil || q.Status != gate.Allowed || !Audit(p, askRules).Ok {
		t.Errorf("%v, status %s, audit %+v", err, q.Status, Audit(p, askRules))
	}
	// a signed request copied into the newest file fails the audit there as well
	if _, err := RequestSigned(p, askRules, asker, "pay", "money", n(7), secretA); err != nil {
		t.Fatal(err)
	}
	log, err := LoadRolled(p)
	if err != nil {
		t.Fatal(err)
	}
	last, _ := record.FromValue(log[len(log)-1].Entry)
	twice, err := record.Add(log, last)
	if err != nil {
		t.Fatal(err)
	}
	if c := gate.Audit(askRules, twice); c.Ok || c.At != len(log) || c.Reason != "bad signature" {
		t.Errorf("copied in the newest file: %+v", c)
	}
}

func rulesFile(t *testing.T, text string) (gate.Rules, error) {
	t.Helper()
	file := filepath.Join(t.TempDir(), "rules.json")
	if err := os.WriteFile(file, []byte(text), 0o600); err != nil {
		t.Fatal(err)
	}
	return ReadRules(file)
}

// A rule in Go is typed, so what the Python gate refuses at the request ("rule is not well
// formed") is refused here when the rules are read.
func TestAskersThatIsNotATableOfTextsIsRefusedWhenTheRulesAreRead(t *testing.T) {
	for _, askers := range []string{`[]`, `["agent:a"]`, `"x"`, `3`, `true`, `{"agent:a": 3}`, `{"agent:a": null}`, `{"agent:a": ["` + publicA + `"]}`} {
		_, err := rulesFile(t, `{"m": {"approval": false, "askers": `+askers+`}}`)
		if err == nil || !strings.HasSuffix(err.Error(), `rule "m" is not well formed`) || !strings.HasPrefix(err.Error(), "keeper: cannot read rules from ") {
			t.Errorf("askers %s: %s", askers, why(err))
		}
	}
}

func TestAskersReadFromAFileAndAnEmptyTableIsNoTable(t *testing.T) {
	r, err := rulesFile(t, `{"m": {"askers": {}}, "n": {"askers": null}, "o": {}, "money": {"approval": true, "askers": {"agent:a": "`+publicA+`"}}, "bad": {"askers": {"agent:a": "zz"}}}`)
	if err != nil {
		t.Fatal(err)
	}
	p := fresh(t)
	for _, rule := range []string{"m", "n", "o"} {
		if _, err := Request(p, r, "anyone", "x", rule, nil); err != nil {
			t.Errorf("rule %s: %v", rule, err)
		}
	}
	if _, err := Request(p, r, asker, "pay", "money", nil); why(err) != "gate: bad signature" {
		t.Errorf("unsigned: %s", why(err))
	}
	if _, err := RequestSigned(p, r, asker, "pay", "money", nil, secretA); err != nil {
		t.Error(err)
	}
	if _, err := RequestSigned(p, r, asker, "pay", "bad", nil, secretA); why(err) != "gate: bad signature" { // a key in the table that is not hex
		t.Errorf("a bad key in the table: %s", why(err))
	}
	if !Audit(p, r).Ok {
		t.Errorf("audit %+v", Audit(p, r))
	}
}

// (24 Dec 2026) Go's JSON reader takes null for false and a name in any letters. So a rule whose
// approval was null, or that was null itself, asked for no approval, and a second "Approval": false
// opened a rule that wanted one. Python and TypeScript answer "rule is not well formed" to the
// first two and do not read the third.
func TestARuleThatCannotBeReadIsNotReadAsOpen(t *testing.T) {
	for _, rule := range []string{`null`, `{"approval": null}`, `{"approval": true, "check": null}`, `{"stamped": null}`, `{"approval": 1}`, `{"approval": "true"}`,
		`{"approval": true, "Approval": false}`, `{"Approval": true}`, `{"approval": true, "approvers": ["person:ana"], "APPROVERS": ["agent:x"]}`, `{"approval": true, "\u212aeys": {}}`} {
		_, err := rulesFile(t, `{"m": `+rule+`}`)
		if err == nil || !strings.HasSuffix(err.Error(), `rule "m" is not well formed`) {
			t.Errorf("rule %s: %s", rule, why(err))
		}
	}
	for _, rule := range []string{`[]`, `3`, `{"approvers": "person:ana"}`, `{"needs": "2"}`, `{"keys": []}`} {
		if _, err := rulesFile(t, `{"m": `+rule+`}`); err == nil || !strings.HasPrefix(err.Error(), "keeper: cannot read rules from ") {
			t.Errorf("rule %s: %s", rule, why(err))
		}
	}
	n, err := rulesFile(t, `{"m": {"approval": true, "needs": 2.0}, "n": {"approval": true, "needs": 1.5}, "o": {"approval": true, "needs": 2e0}}`)
	if err != nil || n["m"].Needs != 2 || n["n"].Needs != 1 || n["o"].Needs != 2 {
		t.Errorf("counts: %+v, %v", n, err)
	}
	for _, rule := range []string{`{"approval": true, "needs": 9007199254740992}`, `{"approval": true, "approvers": [null]}`, `{"approval": true, "keys": {"person:ana": null}}`} {
		if r, err := rulesFile(t, `{"m": `+rule+`}`); err == nil {
			t.Errorf("rule %s was read as %+v", rule, r["m"])
		}
	}
	r, err := rulesFile(t, `{"m":  {"approval"  :
 true  , "approvers": ["person:ana"], "needs": null, "keys": null, "checkers": null, "check": false, "note": "a remark"}}`)
	if err != nil || !r["m"].Approval || len(r["m"].Approvers) != 1 || r["m"].Check {
		t.Errorf("a good rule: %+v, %v", r["m"], err)
	}
}
