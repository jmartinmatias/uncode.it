package keptmachine

// Tests for a kept machine that signs its events (specs/level-3/gate/SPEC.md, "Signed requests
// (13 Dec 2026)"), as the Python kept machine has them in test_kept_machine_askers.py.

import (
	"path/filepath"
	"strings"
	"testing"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/signature"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper"
)

// Test keys, used nowhere else.
var (
	secretA, secretC = strings.Repeat("11", 32), strings.Repeat("33", 32)
	publicA, _       = signature.PublicKey(secretA)
)

const asker = "agent:a"

var askRules = gate.Rules{"steps": {Askers: map[string]string{asker: publicA}}}

func askConfig() Config {
	return Config{Initial: "planning", Context: Context{}, States: map[string]state{
		"planning": {On: map[string]arrow{"PROPOSE": {Target: "acting"}}},
		"acting":   {On: map[string]arrow{"NEXT": {Target: "planning"}}},
	}}
}

func askMachine(t *testing.T, p string, secret ...string) *Machine {
	t.Helper()
	m, err := New(p, askRules, asker, "run", askConfig(), "steps", secret...)
	if err != nil {
		t.Fatal(err)
	}
	return m
}

func TestWithItsKeyEachEventIsASignedRequest(t *testing.T) {
	p := fresh(t)
	m := askMachine(t, p, secretA)
	if !send(t, m, "PROPOSE", "") || !send(t, m, "NEXT", "") {
		t.Fatal("an event was refused")
	}
	if s, err := askMachine(t, p, secretA).State(); err != nil || s != "planning" {
		t.Errorf("state %s (%v)", s, err)
	}
	asks, seen := 0, map[string]bool{}
	for _, link := range logOf(t, p) {
		d, _ := link.Entry.(map[string]any)["detail"].(map[string]any)
		if d["kind"] == "request" {
			s, _ := d["sig"].(string)
			if asks++; s == "" || seen[s] {
				t.Errorf("request %d is not signed for its own place", asks)
			}
			seen[s] = true
		}
	}
	if v := keeper.Audit(p, askRules); asks != 2 || !v.Ok {
		t.Errorf("%d requests, audit %+v", asks, v)
	}
}

func TestWithoutAKeyOrWithAnotherKeyTheMachineDoesNotMove(t *testing.T) {
	p := fresh(t)
	for _, secret := range [][]string{nil, {secretC}} {
		if _, accepted, refused, err := askMachine(t, p, secret...).Send("PROPOSE", nil, ""); err == nil || err.Error() != "gate: bad signature" || accepted || refused != nil {
			t.Errorf("secret %v: accepted %v, refused %v, err %v", secret, accepted, refused, err)
		}
	}
	other, err := New(p, askRules, "agent:x", "run", askConfig(), "steps", secretA)
	if err != nil {
		t.Fatal(err)
	}
	if _, _, _, err := other.Send("PROPOSE", nil, ""); err == nil || err.Error() != "gate: no key for asker" {
		t.Errorf("an owner the rule does not list: %v", err)
	}
	if s, err := askMachine(t, p, secretA).State(); err != nil || s != "planning" || len(logOf(t, p)) != 0 {
		t.Errorf("state %s (%v), %d records", s, err, len(logOf(t, p)))
	}
}

func TestASecretThatIsNotAKeyIsRefusedWhenTheMachineIsMade(t *testing.T) {
	for _, secret := range []string{"not a key", ""} {
		if _, err := New(fresh(t), askRules, asker, "run", askConfig(), "steps", secret); err == nil || err.Error() != "kept-machine: that is not a signing key" {
			t.Errorf("secret %q: %v", secret, err)
		}
	}
}

func TestItGoesOnSigningInANewFile(t *testing.T) {
	p := filepath.Join(t.TempDir(), "log.json")
	if err := keeper.Init(p, 6); err != nil {
		t.Fatal(err)
	}
	m := askMachine(t, p, secretA)
	for i := 0; i < 6; i++ {
		if !send(t, m, "PROPOSE", "") || !send(t, m, "NEXT", "") {
			t.Fatalf("round %d: an event was refused", i)
		}
	}
	parts, err := keeper.Parts(p)
	if v := keeper.Audit(p, askRules); err != nil || len(parts) < 3 || !v.Ok {
		t.Fatalf("%d files (%v), audit %+v", len(parts), err, v)
	}
	if s, err := askMachine(t, p, secretA).State(); err != nil || s != "planning" {
		t.Errorf("state %s (%v)", s, err)
	}
	// after the rollover a machine without the key still does not move
	if _, _, _, err := askMachine(t, p).Send("PROPOSE", nil, ""); err == nil || err.Error() != "gate: bad signature" {
		t.Errorf("without the key after the rollover: %v", err)
	}
}

// A machine with a key under a rule without askers is the machine it was: the signature is kept
// beside each event's request and read by nobody.
func TestUnderARuleWithoutAskersAKeyChangesNothingElse(t *testing.T) {
	p, q := fresh(t), fresh(t)
	plain, err := New(p, rules, asker, "run", askConfig(), "free")
	if err != nil {
		t.Fatal(err)
	}
	keyed, err := New(q, rules, asker, "run", askConfig(), "free", secretA)
	if err != nil {
		t.Fatal(err)
	}
	if !send(t, plain, "PROPOSE", "", ts(1)) || !send(t, keyed, "PROPOSE", "", ts(1)) {
		t.Fatal("an event was refused")
	}
	a, _ := plain.State()
	b, _ := keyed.State()
	if a != "acting" || b != a || !keeper.Audit(p, rules).Ok || !keeper.Audit(q, rules).Ok || len(logOf(t, p)) != len(logOf(t, q)) {
		t.Errorf("states %s %s", a, b)
	}
}
