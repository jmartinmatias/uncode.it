package gate

// Tests for signed requests (specs/level-3/gate/SPEC.md, "Signed requests (13 Dec 2026)").
// The rules these follow are proved in Lean on a model (gate_no_self_approval_by_key,
// gate_a_request_is_signed_for_one_place, gate_done_was_asked_and_approved_under_different_keys
// in proofs/lean/Uncode/Level3.lean); the code is tested against them here, as the Python gate
// is in test_gate_askers.py.

import (
	"reflect"
	"strings"
	"testing"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/signature"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-2/record"
)

// Test keys, used nowhere else.
var (
	secretA, secretB, secretC = strings.Repeat("11", 32), strings.Repeat("22", 32), strings.Repeat("33", 32)
	publicA, _                = signature.PublicKey(secretA)
	publicB, _                = signature.PublicKey(secretB)
)

const (
	asker, ana, bo = "agent:a", "person:ana", "person:bo"
	a0, a1, a2     = "2026-12-13T10:00:00Z", "2026-12-13T10:00:01Z", "2026-12-13T10:00:02Z"
)

var askRules = Rules{
	"money":  {Approval: true, Approvers: []string{ana, bo}, Keys: map[string]string{ana: publicB, bo: publicA}, Askers: map[string]string{asker: publicA}},
	"looked": {Check: true, Keys: map[string]string{ana: publicB, bo: publicA}, Askers: map[string]string{asker: publicA}},
	"free":   {},
}

var one = map[string]any{"n": 1}

func signed(t *testing.T, message []any, secret string) string {
	t.Helper()
	s, err := signature.Sign(message, secret)
	if err != nil {
		t.Fatal(err)
	}
	return s
}

// ask files a request signed with secret for the head of log; an empty secret files it unsigned.
func ask(t *testing.T, log []chain.Link, who, secret, rule, when string, data any) ([]chain.Link, error) {
	t.Helper()
	if secret == "" {
		return Request(askRules, log, who, "pay", rule, when, data)
	}
	return Request(askRules, log, who, "pay", rule, when, data, signed(t, RequestMessage(chain.Head(log), who, "pay", rule, when, data), secret))
}

func detailOf(link chain.Link) map[string]any {
	return link.Entry.(map[string]any)["detail"].(map[string]any)
}

func entryOf(t *testing.T, link chain.Link) record.Record {
	t.Helper()
	r, ok := record.FromValue(link.Entry)
	if !ok {
		t.Fatal("not a record")
	}
	return r
}

var clean = record.Check{Ok: true, At: -1}

func TestTheRequestMessageIsTheSharedOne(t *testing.T) {
	zeros := strings.Repeat("0", 64)
	want := []any{"uncode-gate", "request", zeros, asker, "pay", "money", a0, one}
	if got := RequestMessage(zeros, asker, "pay", "money", a0, one); !reflect.DeepEqual(got, want) {
		t.Errorf("message %v", got)
	}
	if chain.Head(nil) != zeros { // the place of the first record
		t.Error("the head of an empty log is the genesis value")
	}
}

// The same message signed with the same key is the same signature in every language: Ed25519
// is deterministic and the message is hashed from the canonical form the bricks share. The
// signature below was made by the Python signature brick, over the Python gate's request_message.
func TestTheSignatureOfARequestIsThePythonOne(t *testing.T) {
	const python = "ac021f135dbc3f1a2cb3a8c482ce9cef31a3810e4e64482dbafe06ff7cda8d803e3fcbe819f9af10287869198506fc1f6d06d170989ba39b9a7c144e54121d0b"
	message := RequestMessage(strings.Repeat("0", 64), "agent:a", "pay", "money", "2026-12-13T00:00:00Z", map[string]any{"n": 1})
	if got := signed(t, message, secretA); got != python {
		t.Errorf("signature %s, Python gives %s", got, python)
	}
	if publicA != "d04ab232742bb4ab3a1368bd4615e4e6d0224ab71a016baf8520a332c9778737" || !signature.Verify(message, python, publicA) {
		t.Error("the Python signature does not check out here")
	}
}

func TestASignedRequestIsTakenAndAuditsClean(t *testing.T) {
	log := must(t)(ask(t, nil, asker, secretA, "money", a0, one))
	id := chain.Head(log)
	if s, _ := Status(askRules, log, id); s != Waiting {
		t.Errorf("status %s", s)
	}
	if c := Audit(askRules, log); c != clean {
		t.Errorf("audit %+v", c)
	}
	if s, _ := detailOf(log[0])["sig"].(string); s == "" {
		t.Error("the signature is not in the record")
	}
}

func TestARequestWithoutASignatureOrWithAnotherKeyIsRefused(t *testing.T) {
	if got := why(ask(t, nil, asker, "", "money", a0, one)); got != "gate: bad signature" {
		t.Errorf("unsigned: %s", got)
	}
	if got := why(ask(t, nil, asker, secretC, "money", a0, one)); got != "gate: bad signature" {
		t.Errorf("another key: %s", got)
	}
	if got := why(ask(t, nil, asker, secretB, "money", a0, one)); got != "gate: bad signature" { // a listed approver's key is not the asker's
		t.Errorf("an approver's key: %s", got)
	}
}

func TestAnAskerTheRuleDoesNotListIsRefused(t *testing.T) {
	if got := why(ask(t, nil, "agent:x", secretA, "money", a0, one)); got != "gate: no key for asker" {
		t.Errorf("unlisted: %s", got)
	}
	if got := why(ask(t, nil, ana, secretB, "money", a0, one)); got != "gate: no key for asker" { // an approver may not ask under this rule
		t.Errorf("an approver: %s", got)
	}
}

func TestASignatureCoversEveryPartOfTheRequest(t *testing.T) {
	good := signed(t, RequestMessage(chain.Head(nil), asker, "pay", "money", a0, one), secretA)
	must(t)(Request(askRules, nil, asker, "pay", "money", a0, one, good))
	for name, got := range map[string]string{
		"what": why(Request(askRules, nil, asker, "pay more", "money", a0, one, good)),
		"when": why(Request(askRules, nil, asker, "pay", "money", a1, one, good)),
		"data": why(Request(askRules, nil, asker, "pay", "money", a0, map[string]any{"n": 2}, good)),
		"rule": why(Request(askRules, nil, asker, "pay", "looked", a0, one, good)),
	} {
		if got != "gate: bad signature" {
			t.Errorf("%s changed: %s", name, got)
		}
	}
}

func TestASignedRequestCannotBeCopiedToAnotherPlace(t *testing.T) {
	log := must(t)(ask(t, nil, asker, secretA, "money", a0, one))
	first := entryOf(t, log[0])
	copied := record.Check{Ok: false, At: 1, Reason: "bad signature"}
	twice := must(t)(record.Add(log, first)) // the very same record, signature and all, a second time
	if c := Audit(askRules, twice); c != copied {
		t.Errorf("added twice: %+v", c)
	}
	other := must(t)(Request(askRules, nil, "agent:z", "look", "free", a0, nil))
	elsewhere := must(t)(record.Add(other, first)) // or in another log
	if c := Audit(askRules, elsewhere); c != copied {
		t.Errorf("in another log: %+v", c)
	}
	// the same thing asked again is a new request with a new signature
	again := must(t)(ask(t, log, asker, secretA, "money", a1, one))
	rows, _ := Requests(askRules, again)
	if c := Audit(askRules, again); c != clean || len(rows) != 2 {
		t.Errorf("asked again: %+v, %d requests", c, len(rows))
	}
	if detailOf(again[0])["sig"] == detailOf(again[1])["sig"] {
		t.Error("two places, one signature")
	}
}

func TestASignatureMadeForAnOlderHeadIsRefused(t *testing.T) {
	log := must(t)(ask(t, nil, asker, secretA, "money", a0, one))
	stale := signed(t, RequestMessage(chain.Head(nil), asker, "pay", "money", a1, one), secretA)
	if got := why(Request(askRules, log, asker, "pay", "money", a1, one, stale)); got != "gate: bad signature" {
		t.Errorf("stale: %s", got)
	}
}

func TestWhoeverHoldsTheAskersKeyCannotApproveUnderAnotherName(t *testing.T) {
	log := must(t)(ask(t, nil, asker, secretA, "money", a0, one))
	id := chain.Head(log)
	own := signed(t, ApprovalMessage("approval", id, bo, a1), secretA) // bo is listed with the asker's own key
	if got := why(Approve(askRules, log, bo, id, a1, own)); got != "gate: self approval" {
		t.Errorf("approval: %s", got)
	}
	no := signed(t, ApprovalMessage("denial", id, bo, a1), secretA)
	if got := why(Deny(askRules, log, bo, id, a1, no)); got != "gate: self approval" {
		t.Errorf("denial: %s", got)
	}
	other := signed(t, ApprovalMessage("approval", id, ana, a1), secretB)
	done := must(t)(Finish(askRules, must(t)(Approve(askRules, log, ana, id, a1, other)), id, a2))
	if s, _ := Status(askRules, done, id); s != Done || Audit(askRules, done) != clean {
		t.Errorf("status %s, audit %+v", s, Audit(askRules, done))
	}
}

func TestWhoeverHoldsTheAskersKeyCannotCheckUnderAnotherName(t *testing.T) {
	log := must(t)(ask(t, nil, asker, secretA, "looked", a0, one))
	id := chain.Head(log)
	own := signed(t, CheckMessage(id, bo, a1, true, nil), secretA)
	if got := why(Checked(askRules, log, bo, id, a1, true, nil, own)); got != "gate: self check" {
		t.Errorf("check: %s", got)
	}
	other := signed(t, CheckMessage(id, ana, a1, true, nil), secretB)
	if s, _ := Status(askRules, must(t)(Checked(askRules, log, ana, id, a1, true, nil, other)), id); s != Allowed {
		t.Errorf("status %s", s)
	}
}

// 25 Dec 2026, gate_keyed_approvers_hold_different_keys in Level3.lean: ana and cy are listed with
// one key under a rule that wants two people.
func TestTwoNamesWithOneKeyCountAsOneApprover(t *testing.T) {
	const cy = "person:cy"
	publicC, _ := signature.PublicKey(secretC)
	rules := Rules{"money": {Approval: true, Needs: 2, Approvers: []string{ana, cy, bo},
		Keys: map[string]string{ana: publicB, cy: publicB, bo: publicC}, Askers: map[string]string{asker: publicA}}}
	log := must(t)(ask(t, nil, asker, secretA, "money", a0, one))
	id := chain.Head(log)
	once := must(t)(Approve(rules, log, ana, id, a1, signed(t, ApprovalMessage("approval", id, ana, a1), secretB)))
	again := signed(t, ApprovalMessage("approval", id, cy, a2), secretB)
	if got := why(Approve(rules, once, cy, id, a2, again)); got != "gate: already approved with this key" {
		t.Errorf("one key under a second name: %s", got)
	}
	if s, _ := Status(rules, once, id); s != Waiting {
		t.Errorf("status %s", s)
	}
	forged := slip(t, once, cy, "approve", "money", a2, map[string]any{"kind": "approval", "ref": id, "sig": again})
	if c := Audit(rules, forged); c != (record.Check{Ok: false, At: 2, Reason: "already approved with this key"}) {
		t.Errorf("forged: %+v", c)
	}
	twice := must(t)(Approve(rules, once, bo, id, a2, signed(t, ApprovalMessage("approval", id, bo, a2), secretC))) // a second key is a second person
	if s, _ := Status(rules, twice, id); s != Allowed || Audit(rules, twice) != clean {
		t.Errorf("two keys: %s, %+v", s, Audit(rules, twice))
	}
}

func TestAForgedLogWithASelfApprovalByKeyFailsTheAudit(t *testing.T) {
	log := must(t)(ask(t, nil, asker, secretA, "money", a0, one))
	id := chain.Head(log)
	own := signed(t, ApprovalMessage("approval", id, bo, a1), secretA)
	forged := slip(t, log, bo, "approve", "money", a1, map[string]any{"kind": "approval", "ref": id, "sig": own})
	if c := Audit(askRules, forged); c != (record.Check{Ok: false, At: 1, Reason: "self approval"}) {
		t.Errorf("audit %+v", c)
	}
}

func TestTheNameIsStillCompared(t *testing.T) {
	r := Rules{"m": {Approval: true, Keys: map[string]string{asker: publicB}, Askers: map[string]string{asker: publicA}}}
	log := must(t)(Request(r, nil, asker, "pay", "m", a0, nil, signed(t, RequestMessage(chain.Head(nil), asker, "pay", "m", a0, nil), secretA)))
	id := chain.Head(log)
	if got := why(Approve(r, log, asker, id, a1, signed(t, ApprovalMessage("approval", id, asker, a1), secretB))); got != "gate: self approval" {
		t.Errorf("same name, another key: %s", got)
	}
}

// A rule here is typed, so askers that is not a table of texts cannot be written at all: the
// keeper's ReadRules refuses it where rules are read from JSON (keeper, askers_test.go).
func TestAnEmptyTableIsNoTable(t *testing.T) {
	r := Rules{"m": {Askers: map[string]string{}}, "n": {}}
	log := must(t)(Request(r, must(t)(Request(r, nil, "anyone", "x", "m", a0, nil)), "anyone", "y", "n", a0, nil))
	if c := Audit(r, log); c != clean {
		t.Errorf("audit %+v", c)
	}
}

func TestARuleWithoutAskersIsAsBeforeAndKeepsASignatureUnread(t *testing.T) {
	plain := must(t)(Request(askRules, nil, "agent:z", "look", "free", a0, one))
	if d := detailOf(plain[0]); !reflect.DeepEqual(d, map[string]any{"kind": "request", "data": one}) { // no sig appears by itself
		t.Errorf("detail %v", d)
	}
	kept := must(t)(Request(askRules, nil, "agent:z", "look", "free", a0, one, "not even hex"))
	if detailOf(kept[0])["sig"] != "not even hex" || Audit(askRules, kept) != clean {
		t.Errorf("detail %v, audit %+v", detailOf(kept[0]), Audit(askRules, kept))
	}
	// and under such a rule the key of an approver is compared with nothing
	r := Rules{"m": {Approval: true, Keys: map[string]string{bo: publicA}}}
	log := must(t)(Request(r, nil, asker, "pay", "m", a0, nil))
	id := chain.Head(log)
	if s, _ := Status(r, must(t)(Approve(r, log, bo, id, a1, signed(t, ApprovalMessage("approval", id, bo, a1), secretA))), id); s != Allowed {
		t.Errorf("status %s", s)
	}
}

func TestABadKeyInTheTableRefusesEveryRequest(t *testing.T) {
	r := Rules{"m": {Askers: map[string]string{asker: "zz"}}}
	s := signed(t, RequestMessage(chain.Head(nil), asker, "pay", "m", a0, nil), secretA)
	if got := why(Request(r, nil, asker, "pay", "m", a0, nil, s)); got != "gate: bad signature" {
		t.Errorf("a key that is not hex: %s", got)
	}
}

// The reasons come in the order of the Python gate: the rule's own faults first, then the asker.
func TestTheApproversOfARuleAreCountedBeforeTheAskerIsLookedAt(t *testing.T) {
	r := Rules{"m": {Approval: true, Needs: 2, Approvers: []string{ana}, Askers: map[string]string{asker: publicA}}}
	if got := why(Request(r, nil, "agent:x", "pay", "m", a0, nil)); got != "gate: rule asks for more approvers than it lists" {
		t.Errorf("%s", got)
	}
	if got := why(Request(askRules, nil, "agent:x", "pay", "nowhere", a0, nil)); got != "gate: unknown rule" {
		t.Errorf("%s", got)
	}
}

func TestSignedRequestsAfterOtherRecordsUseTheHeadBeforeThem(t *testing.T) {
	log := must(t)(Request(askRules, nil, "agent:z", "look", "free", a0, nil))
	log = must(t)(ask(t, log, asker, secretA, "money", a1, one))
	log = must(t)(ask(t, log, asker, secretA, "money", a1, map[string]any{"n": 2}))
	if c := Audit(askRules, log); c != clean {
		t.Errorf("audit %+v", c)
	}
	// the two signed requests in the other order
	swapped := must(t)(record.Add(must(t)(record.Add(log[:1], entryOf(t, log[2]))), entryOf(t, log[1])))
	if c := Audit(askRules, swapped); c.Ok || c.Reason != "bad signature" {
		t.Errorf("swapped: %+v", c)
	}
}

// An open request carried into a new file keeps its asker, so the asker's key still decides
// nothing about it there (specs/level-3/gate/SPEC.md, "A log that starts with a carry record").
func TestTheAskersKeyDecidesNothingAfterACarryRecord(t *testing.T) {
	log := must(t)(ask(t, nil, asker, secretA, "money", a0, one))
	id := chain.Head(log)
	state, err := CarryState(askRules, log)
	if err != nil {
		t.Fatal(err)
	}
	state["kind"] = "carry"
	next := slip(t, nil, "keeper", "carry", "carry", a1, state)
	if c := Audit(askRules, next); c != clean {
		t.Fatalf("audit %+v", c)
	}
	if got := why(Approve(askRules, next, bo, id, a2, signed(t, ApprovalMessage("approval", id, bo, a2), secretA))); got != "gate: self approval" {
		t.Errorf("after the carry record: %s", got)
	}
	// a request signed in the new file is signed for the seal of the carry record
	more := must(t)(ask(t, next, asker, secretA, "money", a2, one))
	if c := Audit(askRules, more); c != clean {
		t.Errorf("audit %+v", c)
	}
}

// 25 Dec 2026: a signed approval sealed again as "deny" under another rule passed the audit.
func TestARecordWhoseWordsSaySomethingElseThanItsDetailIsRefused(t *testing.T) {
	log, err := ask(t, nil, asker, secretA, "money", a0, one)
	if err != nil {
		t.Fatal(err)
	}
	id := chain.Head(log)
	yes := map[string]any{"kind": "approval", "ref": id, "sig": signed(t, ApprovalMessage("approval", id, ana, a1), secretB)}
	for words, want := range map[[2]string]record.Check{
		{"approve", "money"}: clean,
		{"deny", "money"}:    {At: 1, Reason: "not a gate record"},
		{"approve", "free"}:  {At: 1, Reason: "not a gate record"},
	} {
		r, err := record.Make(ana, words[0], words[1], a1, yes)
		if err != nil {
			t.Fatal(err)
		}
		slipped, err := record.Add(log, r)
		if err != nil {
			t.Fatal(err)
		}
		if got := Audit(askRules, slipped); got != want {
			t.Errorf("%v: want %+v, got %+v", words, want, got)
		}
	}
}
