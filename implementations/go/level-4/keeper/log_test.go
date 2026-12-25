package keeper

// Tests for a rule that names the log it is for, on keeper logs (specs/level-3/gate/SPEC.md, "A rule
// names its log (25 Dec 2026)"), as the Python keeper has them in test_keeper_log.py. The rules are
// read from JSON here, as the checker of verify/ reads them.

import (
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
)

// forLog is the rules of the worked example in the spec, for the log of this name.
func forLog(t *testing.T, name string) gate.Rules {
	t.Helper()
	return must(rulesFile(t, fmt.Sprintf(`{"money": {"approval": true, "approvers": [%q], "keys": {%q: %q}, "askers": {%q: %q}, "stamped": true, "log": %q},
 "notes": {"approval": false}}`, ana, ana, publicB, asker, publicA, name)))(t)
}

func TestALogNameReadFromAFile(t *testing.T) {
	r, err := rulesFile(t, `{"named": {"stamped": true, "log": "payments-2026"}, "null": {"stamped": true, "log": null}, "absent": {"stamped": true}, "plain": {"log": null}}`)
	if err != nil {
		t.Fatal(err)
	}
	if r["named"].Log != "payments-2026" || r["null"].Log != "" || r["absent"].Log != "" || r["plain"].Log != "" {
		t.Errorf("names %q %q %q %q", r["named"].Log, r["null"].Log, r["absent"].Log, r["plain"].Log)
	}
	// null is the same as none, down to the stamp; a name is part of it
	if none := gate.RuleStamp(r["absent"]); gate.RuleStamp(r["null"]) != none || gate.RuleStamp(r["named"]) == none {
		t.Error("the stamps of the rules read are not what their names say")
	}
	if got := gate.RuleStamp(forLog(t, "payments-2026")["money"]); got != "c7a45ef433b0c0fbbd6186c464563c0746b470cffb9ecd9bafaca1740a50b8e8" {
		t.Errorf("the rule of the worked example, read from a file, has the stamp %s", got)
	}
}

// A rule in Go is typed, and an empty Log there means none, so a name that is not one is refused
// where the rules are read: every rule in the file, used or not, as for askers.
func TestALogThatIsNotANameOrHasNoStampIsRefusedWhenTheRulesAreRead(t *testing.T) {
	for _, rule := range []string{`"stamped": true, "log": ""`, `"stamped": false, "log": "payments-2026"`, `"log": "payments-2026"`, `"stamped": null, "log": "payments-2026"`, `"log": ""`,
		`"stamped": true, "log": "a\ud800"`, `"stamped": true, "log": "a\ufffd"`, `"stamped": true, "log": 5`, `"stamped": true, "log": true`, `"stamped": true, "log": false`,
		`"stamped": true, "log": ["payments-2026"]`, `"stamped": true, "log": []`, `"stamped": true, "log": {}`} {
		_, err := rulesFile(t, `{"good": {}, "m": {"approval": false, `+rule+`}}`)
		if err == nil || !strings.HasSuffix(err.Error(), `rule "m" is not well formed`) || !strings.HasPrefix(err.Error(), "keeper: cannot read rules from ") {
			t.Errorf("{%s}: %s", rule, why(err))
		}
	}
}

// Go's JSON reader matches a field whatever its case, and Python and TypeScript do not. All refuse the
// name in other letters, as they do the other names of the gate, so none reads another log than the rest.
func TestALogIsReadByItsExactName(t *testing.T) {
	for _, rule := range []string{`{"approval": true, "Log": "kept by ana"}`, `{"LOG": 5}`, `{"stamped": true, "Log": "payments-2026"}`,
		`{"stamped": true, "log": "payments-2027", "Log": "payments-2026"}`, `{"stamped": true, "LOG": 5, "log": "payments-2027"}`,
		`{"stamped": true, "log": "payments-2027", "Log": null}`} {
		if _, err := rulesFile(t, `{"m": `+rule+`}`); err == nil || !strings.HasSuffix(err.Error(), `rule "m" is not well formed`) {
			t.Errorf("%s: %s", rule, why(err))
		}
	}
	if r, err := rulesFile(t, `{"m": {"stamped": true, "log": "payments-2027"}}`); err != nil || r["m"].Log != "payments-2027" {
		t.Errorf("%q, %v", r["m"].Log, err)
	}
}

// The first signed request of a log and its approval, copied into a new empty log: the first place of
// every log is the same, so both signatures check out there. The action must run once, not twice.
func TestTheStartOfALogCopiedIntoALogOfAnotherNameRunsNothing(t *testing.T) {
	a, b := forLog(t, "payments-2026"), forLog(t, "payments-2027")
	effects := 0
	pay := func(gate.RequestInfo) (any, error) { effects++; return "paid", nil }
	first, second := fresh(t), fresh(t)
	id := must(RequestSigned(first, a, asker, "pay", "money", n(1), secretA))(t)
	if q := must(Answer(first, a, "approve", id, ana, secretB))(t); q.Status != gate.Allowed {
		t.Fatalf("status %s", q.Status)
	}
	start := mustLoad(t, first)
	if out, err := Act(first, a, id, pay); err != nil || !out.Ok || effects != 1 || !Audit(first, a).Ok {
		t.Fatalf("%v, %+v, %d effects, audit %+v", err, out, effects, Audit(first, a))
	}
	if err := Save(second, start); err != nil {
		t.Fatal(err)
	}
	if v := Audit(second, b); v != (Verdict{false, 0, "rule does not match its stamp"}) {
		t.Errorf("the copy: audit %+v", v)
	}
	if _, err := Act(second, b, id, pay); err == nil {
		t.Error("the copied request was carried out")
	}
	if effects != 1 {
		t.Errorf("%d effects, want 1", effects)
	}
	if got := len(mustLoad(t, second)); got != len(start) {
		t.Errorf("%d records in the other log, want the %d copied", got, len(start))
	}
	// and nothing can be asked there while the copy stands
	if _, err := RequestSigned(second, b, asker, "pay", "money", n(2), secretA); err == nil {
		t.Error("a request was added after the copy")
	}
}

// A log in several files put whole in the place of another, with an approved request open across the
// roll-over. The carry record holds the stamp of the open request, so the newest file alone shows it;
// Audit reads the older files first, and refuses at the first of them.
func TestALogInSeveralFilesIsRefusedUnderAnotherName(t *testing.T) {
	a, b := forLog(t, "payments-2026"), forLog(t, "payments-2027")
	p := rollLog(t, 4)
	id := must(RequestSigned(p, a, asker, "pay", "money", n(1), secretA))(t)
	must(Answer(p, a, "approve", id, ana, secretB))(t)
	for i := 0; i < 3; i++ {
		must(Request(p, a, "agent:z", "look", "notes", n(i)))(t)
	}
	if files := len(must(Parts(p))(t)); files != 2 || statusOf(t, p, a, id) != gate.Allowed {
		t.Fatalf("%d files, status %s", files, statusOf(t, p, a, id))
	}
	if v := Audit(p, a); !v.Ok {
		t.Fatalf("under its own name: %+v", v)
	}
	// the files as they are, under the name another log has
	moved := filepath.Join(t.TempDir(), "log.json")
	for _, end := range []string{"", ".1"} {
		if err := os.WriteFile(moved+end, bytesOf(t, p+end), 0o600); err != nil {
			t.Fatal(err)
		}
	}
	v := Audit(moved, b)
	if v.Ok || v.At != 0 || !strings.HasPrefix(v.Reason, "rule does not match its stamp (in ") || !strings.HasSuffix(v.Reason, "log.json.1)") {
		t.Errorf("audit %+v", v)
	}
	if c := gate.Audit(b, must(LoadRolled(moved))(t)); c.Ok || c.At != 0 || c.Reason != "rule does not match its stamp" {
		t.Errorf("the newest file alone: %+v", c)
	}
	if _, err := Act(moved, b, id, func(gate.RequestInfo) (any, error) { t.Error("the request was carried out"); return nil, nil }); err == nil {
		t.Error("Act took the file")
	}
}
