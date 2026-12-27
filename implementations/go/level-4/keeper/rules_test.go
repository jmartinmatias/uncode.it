package keeper

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
)

// 25 Dec 2026: a rules file with "approval" forgotten or misspelled was read as "no approval".
func TestARuleThatNamesApproversAndNotWhetherTheyAreWantedIsRefused(t *testing.T) {
	path := filepath.Join(t.TempDir(), "rules.json")
	read := func(rule string) error {
		if err := os.WriteFile(path, []byte(`{"m": `+rule+`}`), 0o600); err != nil {
			t.Fatal(err)
		}
		_, err := ReadRules(path)
		return err
	}
	for _, bad := range []string{`{"approvers": ["person:ana"]}`, `{"aproval": true, "approvers": ["person:ana"]}`, `{"approval": null, "approvers": ["person:ana"]}`, `{"needs": 2}`, `{"check": null, "checkers": ["ci"]}`, `{"approval": false, "checkers": ["ci"]}`} {
		if err := read(bad); err == nil || !strings.HasSuffix(err.Error(), `rule "m" is not well formed`) {
			t.Errorf("%s: %v", bad, err)
		}
	}
	for _, fine := range []string{`{}`, `{"approval": false, "approvers": ["person:ana"]}`, `{"approvers": null}`, `{"keys": {"ci": "ab"}}`} {
		if err := read(fine); err != nil {
			t.Errorf("%s: %v", fine, err)
		}
	}
}

// json.Unmarshal keeps the last of two rules of one name and says nothing, and until 27 Dec 2026 so did ReadRules:
// under the first of these files "pay" ran at once, while its first rule asks for two people.
func TestARulesFileThatGivesANameTwiceIsRefused(t *testing.T) {
	path := filepath.Join(t.TempDir(), "rules.json")
	said := func(text string) string {
		if err := os.WriteFile(path, []byte(text), 0o600); err != nil {
			t.Fatal(err)
		}
		if _, err := ReadRules(path); err != nil {
			return err.Error()
		}
		return "accepted"
	}
	const two, none = `{"approval": true, "needs": 2, "approvers": ["person:ana", "person:bo"]}`, `{"approval": false}`
	for text, name := range map[string]string{
		`{"pay": ` + two + `, "pay": ` + none + `}`:                                                                  `"pay"`,
		`{"pay": ` + two + `, "p\u0061y": ` + none + `}`:                                                             `"pay"`, // one name, written in two ways
		`{"pay": {"approval": true, "needs": 2, "needs": 1, "approvers": ["person:ana", "person:bo"]}}`:              `"needs"`,
		`{"pay": {"approval": true, "approvers": ["person:ana"], "keys": {"person:ana": "aa", "person:ana": "bb"}}}`: `"person:ana"`,
	} {
		if got := said(text); got != "keeper: cannot read rules from "+path+": it gives a name twice in one object, "+name+", so two readers can read two rules in it" {
			t.Errorf("%s: %s", text, got)
		}
	}
	// the same names in two objects are not twice in one
	if got := said(`{"pay": ` + two + `, "read": ` + none + `}`); got != "accepted" {
		t.Error(got)
	}
}
