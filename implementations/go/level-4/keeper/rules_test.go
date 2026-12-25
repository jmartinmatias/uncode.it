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
