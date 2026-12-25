package gate

// Tests for a rule that names the log it is for (specs/level-3/gate/SPEC.md, "A rule names its log
// (25 Dec 2026)"). The rule that a log asked under one name is refused under another is proved in
// Lean on a model (gate_named_log_is_refused_under_another_name in proofs/lean/Uncode/Level3.lean).
// The normal form, the hash and "one table, one log" are not in that model: they are tested here,
// as the Python gate is in test_gate_log.py.

import (
	"strings"
	"testing"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-2/record"
)

const (
	l0, l1, l2 = "2026-12-25T00:00:00Z", "2026-12-25T00:00:01Z", "2026-12-25T00:00:02Z"
	ours       = "payments-2026"
	theirs     = "payments-2027"
	unstamped  = "rule does not match its stamp"
)

// named is the rule of the worked example in the spec, for the log of this name; "" names none.
func named(name string) Rule {
	return Rule{Approval: true, Approvers: []string{ana}, Keys: map[string]string{ana: publicB}, Askers: map[string]string{asker: publicA}, Stamped: true, Log: name}
}

func namedRules(name string) Rules { return Rules{"money": named(name), "free": {}} }

// asked adds a request under money signed by its asker, and approved adds the answer ana signs.
func asked(t *testing.T, rules Rules, log []chain.Link) []chain.Link {
	t.Helper()
	message := RequestMessage(chain.Head(log), asker, "pay", "money", l0, one)
	if stamp := StampFor(rules, "money"); stamp != "" {
		message = append(message, stamp)
	}
	return must(t)(Request(rules, log, asker, "pay", "money", l0, one, signed(t, message, secretA)))
}

func approved(t *testing.T, rules Rules, log []chain.Link) []chain.Link {
	t.Helper()
	id := chain.Head(log)
	return must(t)(Approve(rules, log, ana, id, l1, signed(t, ApprovalMessage("approval", id, ana, l1), secretB)))
}

// copied puts records into a new empty log, every seal computed again. change, when given, may
// alter the detail of a record before it is added.
func copied(t *testing.T, links []chain.Link, change ...func(at int, detail map[string]any, before []chain.Link)) []chain.Link {
	t.Helper()
	log := chain.Empty()
	for at, link := range links {
		r := entryOf(t, link)
		detail := map[string]any{}
		for k, v := range detailOf(link) {
			detail[k] = v
		}
		for _, f := range change {
			f(at, detail, log)
		}
		r.Detail = detail
		log = must(t)(record.Add(log, r))
	}
	return log
}

func refused(t *testing.T, what string, got record.Check, at int, reason string) {
	t.Helper()
	if want := (record.Check{Ok: false, At: at, Reason: reason}); got != want {
		t.Errorf("%s: %+v, want %+v", what, got, want)
	}
}

func accepted(t *testing.T, what string, got record.Check) {
	t.Helper()
	if got != clean {
		t.Errorf("%s: %+v, want it accepted", what, got)
	}
}

func TestStampOfAFixedRuleThatNamesItsLogIsTheSameInEveryLanguage(t *testing.T) {
	fixed := Rule{Approval: true, Approvers: []string{"person:ana", "person:bo"}, Needs: 2, Check: true, Checkers: []string{"person:cy"},
		Keys: map[string]string{"person:ana": "aa", "person:bo": "bb"}, Askers: map[string]string{"agent:a": "cc"}, Stamped: true}
	if got := RuleStamp(fixed); got != "76603c5a0483ce189063299550e8455425a2ab7d1ea288bb6584d2783fa674ae" {
		t.Errorf("without a name the stamp is not the one it was: %s", got)
	}
	fixed.Log = ours
	if got := RuleStamp(fixed); got != "a28fcbff59169693a67b09ee112693392621195eaff5c3f1cfb6d03a679c83ae" {
		t.Errorf("with a name: %s", got)
	}
}

func TestNamesAreComparedCharacterForCharacter(t *testing.T) {
	seen := map[string]string{}
	for _, name := range []string{"", ours, theirs, " " + ours, ours + " ", "Payments-2026", " "} {
		stamp := RuleStamp(named(name))
		if other, twice := seen[stamp]; twice {
			t.Errorf("%q and %q have one stamp", name, other)
		}
		seen[stamp] = name
	}
}

func TestTheWorkedExampleOfTheSpec(t *testing.T) {
	rules := namedRules(ours)
	for name, want := range map[string]string{
		ours:   "c7a45ef433b0c0fbbd6186c464563c0746b470cffb9ecd9bafaca1740a50b8e8",
		theirs: "593262f80026c4f1a8ad58cf8f8e4c7b8eccc4f3c31d94708e116c2c9aba28ba",
		"":     "af9ed3a35358a400819b09b476d64cdc56b995902f570d4f72b99b79e6518f3f",
	} {
		if got := StampFor(namedRules(name), "money"); got != want {
			t.Errorf("stamp for %q: %s", name, got)
		}
	}
	log := asked(t, rules, nil)
	id := chain.Head(log)
	if id != "7d99112fd98a4e3a03291681ab88b05be7ffc2db6f5665217344c2bc8d6a8b64" {
		t.Errorf("id %s", id)
	}
	if got := detailOf(log[0])["sig"]; got != "5d2e20f280d2db86aa300d2571149e14e1d8cecb8b62f8c67b36b42d204224fc3b18f9e05dcc35bd3be9459060c7c9fd8c906f97b00575250f135c45bc80c401" {
		t.Errorf("the asker's signature is %v", got)
	}
	log = approved(t, rules, log)
	if got := detailOf(log[1])["sig"]; got != "f7fa48eaaebe446406ea20ab63a82855154cea9ca37edf3a41120fc3f217c300124ab98654ea7f2a8d206494b77ad9cbdfd2fa39c0db1e61c63980776c3ded0b" {
		t.Errorf("the approver's signature is %v", got)
	}
	if got := chain.Head(log); got != "5a92c96d686a0d7dad00b369029980ffbab297d57f5d3bd936029ea080d5b1de" {
		t.Errorf("head %s", got)
	}
	accepted(t, "the example", Audit(rules, log))
	if status, err := Status(rules, log, id); err != nil || status != Allowed {
		t.Errorf("status %s (%v)", status, err)
	}
	refused(t, "the same two records under "+theirs, Audit(namedRules(theirs), log), 0, unstamped)
}

// The start of a log copied into a new empty one: the first place of every log is the same, so the
// signatures check out there. The name in the rules is what refuses it.
func TestTheStartOfALogIsRefusedInALogOfAnotherName(t *testing.T) {
	a, b := namedRules(ours), namedRules(theirs)
	log := approved(t, a, asked(t, a, nil))
	id := chain.Head(log[:1])
	refused(t, "the first request alone", Audit(b, copied(t, log[:1])), 0, unstamped)
	refused(t, "the first request and its approval", Audit(b, copied(t, log)), 0, unstamped)
	if status, err := Status(b, copied(t, log), id); err == nil {
		t.Errorf("the copied request reads %s in the other log", status)
	}
	// with a first record that nobody signed before it, copied as well
	log = must(t)(Request(a, nil, "agent:z", "look", "free", l0, nil))
	log = approved(t, a, asked(t, a, log))
	refused(t, "a first record and then the signed request and its approval", Audit(b, copied(t, log)), 1, unstamped)
	// the whole log, done, handed over with the rules of the other
	whole := must(t)(Finish(a, log, chain.Head(log[:2]), l2, "paid"))
	accepted(t, "the whole log under its own name", Audit(a, whole))
	refused(t, "the whole log under the rules of the other", Audit(b, whole), 1, unstamped)
}

func TestTheStampOfTheOtherLogWrittenIntoACopiedRequestFailsTheAskersSignature(t *testing.T) {
	a, b := namedRules(ours), namedRules(theirs)
	log := approved(t, a, asked(t, a, nil))
	restamp := func(at int, detail map[string]any, before []chain.Link) {
		if detail["kind"] == "request" {
			detail["stamp"] = StampFor(b, "money")
		} else {
			detail["ref"] = chain.Head(before[:1])
		}
	}
	refused(t, "the request alone", Audit(b, copied(t, log[:1], restamp)), 0, "bad signature")
	refused(t, "the request and its approval", Audit(b, copied(t, log, restamp)), 0, "bad signature")
}

// A rule with keys and no askers: nobody signed the request, so its stamp can be written again. The
// request then has another id, and the approver signed the old one.
func TestWithoutAskersTheApproversSignatureHoldsTheName(t *testing.T) {
	keyed := func(name string) Rules {
		rule := named(name)
		rule.Askers = nil
		return Rules{"money": rule}
	}
	a, b := keyed(ours), keyed(theirs)
	log := approved(t, a, must(t)(Request(a, nil, asker, "pay", "money", l0, one)))
	accepted(t, "under its own name", Audit(a, log))
	refused(t, "copied as it is", Audit(b, copied(t, log)), 0, unstamped)
	restamp := func(at int, detail map[string]any, before []chain.Link) {
		if detail["kind"] == "request" {
			detail["stamp"] = StampFor(b, "money")
		}
	}
	point := func(at int, detail map[string]any, before []chain.Link) {
		if detail["kind"] == "approval" {
			detail["ref"] = chain.Head(before)
		}
	}
	refused(t, "restamped, the approval pointed at the new id", Audit(b, copied(t, log, restamp, point)), 1, "bad signature")
	refused(t, "restamped, the approval as it was", Audit(b, copied(t, log, restamp)), 1, "no such request")
}

func TestANameCannotBeTakenOffOrPutOnWhileTheLogRuns(t *testing.T) {
	with, without := namedRules(ours), namedRules("")
	refused(t, "asked under a name, judged without one", Audit(without, approved(t, with, asked(t, with, nil))), 0, unstamped)
	refused(t, "asked without a name, judged with one", Audit(with, approved(t, without, asked(t, without, nil))), 0, unstamped)
	plain := named("")
	plain.Stamped = false
	old := Rules{"money": plain, "free": {}}
	refused(t, "a log with no stamps", Audit(with, approved(t, old, asked(t, old, nil))), 0, "no rule stamp")
}

func TestOneTableOfRulesIsForOneLog(t *testing.T) {
	a := namedRules(ours)
	log := approved(t, a, asked(t, a, nil))
	both := Rules{"money": named(ours), "free": {}, "other": named(theirs)}
	refused(t, "a table that names both logs", Audit(both, log), 0, "rules name more than one log")
	sig := signed(t, RequestMessage(chain.Head(nil), asker, "pay", "money", l0, one, StampFor(both, "money")), secretA)
	if got := why(Request(both, nil, asker, "pay", "money", l0, one, sig)); got != "gate: rules name more than one log" {
		t.Errorf("asked under a table that names both logs: %s", got)
	}
	// rules that name no log, stamped or not, may stand beside it, and so may a second rule of the same name
	mixed := Rules{"money": named(ours), "free": {}, "other": named(""), "more": {Stamped: true, Log: ours}}
	accepted(t, "rules without a name beside a named one", Audit(mixed, log))
	// a request under a rule that names no log is not touched by the check
	accepted(t, "a request under a rule that names none", Audit(both, must(t)(Request(both, nil, "agent:z", "look", "free", l0, nil))))
}

// In Go an empty Log means the rule names none, as the other fields have a zero value; the keeper's
// ReadRules refuses an empty name where rules are read from JSON (keeper, log_test.go).
func TestANameNeedsAStamp(t *testing.T) {
	loose := named(ours)
	loose.Stamped = false
	rules := Rules{"money": loose}
	const notWell = "rule is not well formed"
	if got := why(Request(rules, nil, asker, "pay", "money", l0, one)); got != "gate: "+notWell {
		t.Errorf("asked: %s", got)
	}
	if got := StampFor(rules, "money"); got != "" {
		t.Errorf("a rule that asks for no stamp gives one: %s", got)
	}
	a := namedRules(ours)
	refused(t, "a stamped log under it", Audit(rules, asked(t, a, nil)), 0, notWell)
	refused(t, "a request with no stamp under it", Audit(rules, oneRecord(t, "money", map[string]any{"kind": "request", "data": nil})), 0, notWell)
	// it comes before the approvers are counted and before a second name is looked for
	loose.Needs = 2
	refused(t, "with too many approvers asked for and a second name", Audit(Rules{"money": loose, "other": named(theirs)}, asked(t, a, nil)), 0, notWell)
	// a rule nobody asks under is refused when it is used, not before
	accepted(t, "a rule nobody asks under", Audit(Rules{"money": named(ours), "loose": {Log: ours}}, asked(t, a, nil)))
}

// The hash reads a byte that is not UTF-8 as U+FFFD, and Go's JSON reader makes U+FFFD of a lone
// surrogate: two such names could have one stamp, so a text that holds one is not a name.
func TestATextThatIsNotValidIsNotAName(t *testing.T) {
	a := namedRules(ours)
	log := asked(t, a, nil)
	for _, name := range []string{"a\xff", "a\xfe", "a\ufffd", "\xed\xa0\x80", "caf\xc3"} {
		rules := namedRules(name)
		if got := StampFor(rules, "money"); got != "" {
			t.Errorf("%q has the stamp %s", name, got)
		}
		if got := why(Request(rules, nil, asker, "pay", "money", l0, one)); got != "gate: rule is not well formed" {
			t.Errorf("%q asked: %s", name, got)
		}
		refused(t, name, Audit(rules, log), 0, "rule is not well formed")
		accepted(t, "not a name, so not a second one", Audit(Rules{"money": named(ours), "other": named(name)}, log))
	}
	for _, name := range []string{"\U0001f600", "\ufffc", "\ue000", "a\x00"} { // valid text, and a name
		accepted(t, name, Audit(namedRules(name), asked(t, namedRules(name), nil)))
	}
}

func TestTheOrderOfTheChecksOnARequest(t *testing.T) {
	greedy := named(ours)
	greedy.Needs = 2 // ana alone is listed
	bare := oneRecord(t, "money", map[string]any{"kind": "request", "data": nil})
	refused(t, "too many approvers asked for, two names, no stamp", Audit(Rules{"money": greedy, "other": named(theirs)}, bare), 0, "rule asks for more approvers than it lists")
	refused(t, "two names, no stamp", Audit(Rules{"money": named(ours), "other": named(theirs)}, bare), 0, "rules name more than one log")
	refused(t, "no stamp", Audit(Rules{"money": named(ours)}, bare), 0, "no rule stamp")
	wrong := oneRecord(t, "money", map[string]any{"kind": "request", "data": nil, "stamp": strings.Repeat("0", 64)})
	refused(t, "two names, another stamp", Audit(Rules{"money": named(ours), "other": named(theirs)}, wrong), 0, "rules name more than one log")
}

// The known limit, on purpose (the spec, "What this leaves open"): under the same name a copy of the
// start of a log is, value for value, the log as it once was. The gate sees only the rules and the
// log, so it accepts it. Only the head kept elsewhere tells the two apart, and only once the first log
// has gone on.
func TestACopyOfTheStartOfALogPassesUnderTheSameName(t *testing.T) {
	a := namedRules(ours)
	log := approved(t, a, asked(t, a, nil))
	start := copied(t, log)
	whole := must(t)(Finish(a, log, chain.Head(log[:1]), l2, "paid"))
	accepted(t, "the copy under the same name", Audit(a, start))
	if status, err := Status(a, start, chain.Head(log[:1])); err != nil || status != Allowed {
		t.Errorf("the copied request reads %s (%v)", status, err)
	}
	if chain.Head(start) != chain.Head(log) || chain.Head(start) == chain.Head(whole) {
		t.Error("the head kept elsewhere does not tell the copy from the log")
	}
}
