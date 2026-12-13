package toolbox

// Tests for a toolbox that signs its requests (specs/level-3/gate/SPEC.md, "Signed requests
// (13 Dec 2026)"), as the Python toolbox has them in test_toolbox_askers.py.

import (
	"errors"
	"fmt"
	"path/filepath"
	"reflect"
	"strings"
	"testing"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/signature"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper"
)

// Test keys, used nowhere else.
var (
	secretA, secretB, secretC = strings.Repeat("11", 32), strings.Repeat("22", 32), strings.Repeat("33", 32)
	publicA, _                = signature.PublicKey(secretA)
	publicB, _                = signature.PublicKey(secretB)
)

const asker, ana, bo = "agent:a", "person:ana", "person:bo"

var askRules = gate.Rules{
	"free":  {Askers: map[string]string{asker: publicA}},
	"money": {Approval: true, Approvers: []string{ana, bo}, Keys: map[string]string{ana: publicB, bo: publicA}, Askers: map[string]string{asker: publicA}},
}

func askLog(t *testing.T, limit ...int) string {
	t.Helper()
	p := filepath.Join(t.TempDir(), "log.json")
	if err := keeper.Init(p, limit...); err != nil {
		t.Fatal(err)
	}
	return p
}

// askBox gives a toolbox under the rules with askers whose tools note what they ran with and
// fail the first failTimes times. Without a secret the toolbox holds no key.
func askBox(t *testing.T, p string, ran *[]any, failTimes int, repeatable bool, secret ...string) *Toolbox {
	t.Helper()
	note := func(args any) (any, error) {
		*ran = append(*ran, args)
		if len(*ran) <= failTimes {
			return nil, errors.New("not yet")
		}
		return map[string]any{"did": args}, nil
	}
	box, err := New(p, askRules, asker, map[string]Tool{"note": {Fn: note, Rule: "free", Repeatable: repeatable}, "pay": {Fn: note, Rule: "money"}}, secret...)
	if err != nil {
		t.Fatal(err)
	}
	return box
}

// sigs gives the signature of every request in the newest file of the log, "" where there is none.
func sigs(t *testing.T, p string) []string {
	t.Helper()
	log, err := keeper.LoadRolled(p)
	if err != nil {
		t.Fatal(err)
	}
	out := []string{}
	for _, link := range log {
		d, _ := link.Entry.(map[string]any)["detail"].(map[string]any)
		if d["kind"] == "request" {
			s, _ := d["sig"].(string)
			out = append(out, s)
		}
	}
	return out
}

func n(i int) map[string]any { return map[string]any{"n": float64(i)} }

func TestWithItsKeyTheToolboxAsksAndRuns(t *testing.T) {
	p, ran := askLog(t), []any{}
	b := askBox(t, p, &ran, 0, false, secretA)
	if s, err := b.Call("note", n(1), "a"); err != nil || s.Status != gate.Done || len(ran) != 1 {
		t.Fatalf("%v, status %s, ran %v", err, s.Status, ran)
	}
	story, err := b.Call("pay", n(2), "b")
	if err != nil || story.Status != gate.Waiting {
		t.Fatalf("%v, status %s", err, story.Status)
	}
	// the toolbox's own key under another name
	if _, err := keeper.Answer(p, askRules, "approve", story.ID, bo, secretA); err == nil || err.Error() != "gate: self approval" {
		t.Errorf("the asker's key under another name: %v", err)
	}
	if _, err := keeper.Answer(p, askRules, "approve", story.ID, ana, secretB); err != nil {
		t.Fatal(err)
	}
	if s, err := b.Call("pay", n(2), "b"); err != nil || s.Status != gate.Done || !reflect.DeepEqual(ran, []any{n(1), n(2)}) {
		t.Errorf("%v, status %s, ran %v", err, s.Status, ran)
	}
	if v := keeper.Audit(p, askRules); !v.Ok {
		t.Errorf("audit %+v", v)
	}
	for _, s := range sigs(t, p) {
		if s == "" {
			t.Error("a request of the toolbox is not signed")
		}
	}
}

func TestWithoutAKeyOrWithAnotherKeyNothingIsAskedOrRun(t *testing.T) {
	p := askLog(t)
	for _, secret := range [][]string{nil, {secretC}} {
		ran := []any{}
		if _, err := askBox(t, p, &ran, 0, false, secret...).Call("note", n(1), "a"); err == nil || err.Error() != "gate: bad signature" || len(ran) != 0 {
			t.Errorf("secret %v: %v, ran %v", secret, err, ran)
		}
	}
	ran := []any{}
	other, err := New(p, askRules, "agent:x", map[string]Tool{"note": {Fn: func(any) (any, error) { ran = append(ran, 1); return nil, nil }, Rule: "free"}}, secretA)
	if err != nil {
		t.Fatal(err)
	}
	if _, err := other.Call("note", n(1), "a"); err == nil || err.Error() != "gate: no key for asker" || len(ran) != 0 {
		t.Errorf("an asker the rule does not list: %v", err)
	}
	if log := mustLoad(t, p); len(log) != 0 {
		t.Errorf("%d records written", len(log))
	}
}

func TestASecretThatIsNotAKeyIsRefusedWhenTheToolboxIsMade(t *testing.T) {
	for _, secret := range []string{"not a key", ""} {
		if _, err := New(askLog(t), askRules, asker, map[string]Tool{}, secret); err == nil || err.Error() != "toolbox: that is not a signing key" {
			t.Errorf("secret %q: %v", secret, err)
		}
	}
}

func TestTheSameKeyTwiceIsOneSignedRequest(t *testing.T) {
	p, ran := askLog(t), []any{}
	b := askBox(t, p, &ran, 0, false, secretA)
	first, err := b.Call("note", n(1), "a")
	if err != nil {
		t.Fatal(err)
	}
	again, err := b.Call("note", n(1), "a")
	rows, _ := keeper.Requests(p, askRules)
	if err != nil || again.ID != first.ID || len(ran) != 1 || len(rows) != 1 {
		t.Errorf("%v, ids %s %s, ran %d, %d requests", err, first.ID, again.ID, len(ran), len(rows))
	}
}

func TestARetryAfterAFailureIsANewSignedRequest(t *testing.T) {
	p, ran := askLog(t), []any{}
	b := askBox(t, p, &ran, 1, true, secretA)
	if s, err := b.Call("note", n(1), "a"); err != nil || s.Status != gate.Failed {
		t.Fatalf("%v, status %s", err, s.Status)
	}
	again, err := b.Retry("a")
	if err != nil || again.Status != gate.Allowed {
		t.Fatalf("%v, status %s", err, again.Status)
	}
	if out, err := b.Run(again.ID); err != nil || !out.Ok || len(ran) != 2 {
		t.Fatalf("%v, %+v, ran %d", err, out, len(ran))
	}
	asks := sigs(t, p)
	if len(asks) != 2 || asks[0] == "" || asks[1] == "" || asks[0] == asks[1] || !keeper.Audit(p, askRules).Ok {
		t.Errorf("signatures %v, audit %+v", asks, keeper.Audit(p, askRules))
	}
	// without the key the retry is refused, and nothing is written
	ran = []any{}
	p2 := askLog(t)
	if s, err := askBox(t, p2, &ran, 1, true, secretA).Call("note", n(1), "a"); err != nil || s.Status != gate.Failed {
		t.Fatalf("%v, status %s", err, s.Status)
	}
	before := len(mustLoad(t, p2))
	if _, err := askBox(t, p2, &ran, 1, true).Retry("a"); err == nil || err.Error() != "gate: bad signature" || len(mustLoad(t, p2)) != before {
		t.Errorf("a retry without the key: %v", err)
	}
}

// A call of a repeatable tool left started is closed and asked again in one write: the new
// request is signed for the head after the record that closes the old one.
func TestACallLeftStartedIsAskedAgainWithASignature(t *testing.T) {
	p, ran := askLog(t), []any{}
	b := askBox(t, p, &ran, 0, true, secretA)
	old, err := b.Ask("note", n(7), "k")
	if err != nil {
		t.Fatal(err)
	}
	leaveStarted(t, p, askRules, old)
	// without the key the call cannot be asked again: nothing is written, nothing runs
	before := len(mustLoad(t, p))
	if _, err := askBox(t, p, &ran, 0, true).Call("note", n(7), "k"); err == nil || err.Error() != "gate: bad signature" || len(ran) != 0 || len(mustLoad(t, p)) != before {
		t.Fatalf("without the key: %v, ran %d", err, len(ran))
	}
	s, err := b.Call("note", n(7), "k")
	if err != nil || s.Status != gate.Done || s.ID == old || len(ran) != 1 || statuses(t, b) != "failed,done" {
		t.Fatalf("%v, status %s, ran %d, stories %s", err, s.Status, len(ran), statuses(t, b))
	}
	asks := sigs(t, p)
	if len(asks) != 2 || asks[1] == "" || asks[0] == asks[1] || !keeper.Audit(p, askRules).Ok {
		t.Errorf("signatures %v, audit %+v", asks, keeper.Audit(p, askRules))
	}
}

func TestItGoesOnSigningInANewFile(t *testing.T) {
	p, ran := askLog(t, 4), []any{}
	b := askBox(t, p, &ran, 0, false, secretA)
	for i := 0; i < 8; i++ {
		if s, err := b.Call("note", n(i), fmt.Sprintf("k%d", i)); err != nil || s.Status != gate.Done {
			t.Fatalf("call %d: %v, status %s", i, err, s.Status)
		}
	}
	parts, err := keeper.Parts(p)
	if err != nil || len(parts) < 3 || !keeper.Audit(p, askRules).Ok || len(ran) != 8 {
		t.Fatalf("%d files (%v), audit %+v, ran %d", len(parts), err, keeper.Audit(p, askRules), len(ran))
	}
	// found again, not run again
	if s, err := askBox(t, p, &ran, 0, false, secretA).Call("note", n(0), "k0"); err != nil || s.Status != gate.Done || len(ran) != 8 {
		t.Errorf("%v, status %s, ran %d", err, s.Status, len(ran))
	}
	// a call waiting for its approval is carried into the newest file, and after the rollover the
	// toolbox's own key under another name still decides nothing about it
	waiting, err := b.Call("pay", n(9), "p")
	if err != nil || waiting.Status != gate.Waiting {
		t.Fatalf("%v, status %s", err, waiting.Status)
	}
	files := len(parts)
	for i := 8; i < 12; i++ {
		if _, err := b.Call("note", n(i), fmt.Sprintf("k%d", i)); err != nil {
			t.Fatal(err)
		}
	}
	if parts, _ = keeper.Parts(p); len(parts) <= files {
		t.Fatalf("the log did not go on in a new file: %d files", len(parts))
	}
	if _, err := keeper.Answer(p, askRules, "approve", waiting.ID, bo, secretA); err == nil || err.Error() != "gate: self approval" {
		t.Errorf("after the rollover: %v", err)
	}
	if _, err := keeper.Answer(p, askRules, "approve", waiting.ID, ana, secretB); err != nil {
		t.Fatal(err)
	}
	if s, err := b.Call("pay", n(9), "p"); err != nil || s.Status != gate.Done || !keeper.Audit(p, askRules).Ok {
		t.Errorf("%v, status %s, audit %+v", err, s.Status, keeper.Audit(p, askRules))
	}
}

// A toolbox with a key under rules without askers writes what it wrote before, with the
// signature kept beside it and read by nobody.
func TestUnderRulesWithoutAskersAKeyChangesNothingElse(t *testing.T) {
	plain := gate.Rules{"free": {}, "money": {Approval: true}}
	stories := map[bool]Story{}
	for _, withKey := range []bool{false, true} {
		p, secret := askLog(t), []string{}
		if withKey {
			secret = []string{secretA}
		}
		b, err := New(p, plain, asker, map[string]Tool{"note": {Fn: func(a any) (any, error) { return a, nil }, Rule: "free"}}, secret...)
		if err != nil {
			t.Fatal(err)
		}
		s, err := b.Call("note", n(1), "a", ts(1))
		if err != nil || s.Status != gate.Done || !keeper.Audit(p, plain).Ok {
			t.Fatalf("%v, status %s", err, s.Status)
		}
		if got := sigs(t, p); len(got) != 1 || (got[0] != "") != withKey {
			t.Errorf("with a key %v: signatures %v", withKey, got)
		}
		s.ID = ""
		stories[withKey] = s
	}
	if !reflect.DeepEqual(stories[false], stories[true]) {
		t.Errorf("stories differ: %+v, %+v", stories[false], stories[true])
	}
}
