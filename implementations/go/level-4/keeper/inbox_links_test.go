// Added 29 Nov 2026: an inbox writer (an agent) who put a link at the name of a refused note, or of a
// slip about to be written, had the keeper's owner's file it pointed to overwritten.
package keeper

import (
	"os"
	"path/filepath"
	"testing"
)

func TestLinksInTheInboxAreNotWrittenThroughOrRead(t *testing.T) {
	dir := t.TempDir()
	victim := filepath.Join(dir, "victim.txt")
	os.WriteFile(victim, []byte("the owner's file\n"), 0o644)
	inbox := filepath.Join(dir, "inbox")
	os.Mkdir(inbox, 0o755)
	p := filepath.Join(dir, "log.json")
	if err := Init(p); err != nil {
		t.Fatal(err)
	}
	os.WriteFile(filepath.Join(inbox, "aaaa.json"), []byte("not a slip"), 0o644)
	os.Symlink(victim, filepath.Join(inbox, "aaaa.refused.json"))
	os.Symlink(victim, filepath.Join(inbox, "bbbb.json"))
	report, err := Ingest(p, rules(t), inbox, nil)
	if err != nil {
		t.Fatal(err)
	}
	untouched := func() bool { b, _ := os.ReadFile(victim); return string(b) == "the owner's file\n" }
	isLink := func(f string) bool { fi, err := os.Lstat(f); return err == nil && fi.Mode()&os.ModeSymlink != 0 }
	if !untouched() || isLink(filepath.Join(inbox, "aaaa.refused.json")) || len(report.Refused) != 1 {
		t.Fatalf("refused note: victim untouched %v, note a link %v, refused %d", untouched(), isLink(filepath.Join(inbox, "aaaa.refused.json")), len(report.Refused))
	}
	sid, err := Submit(filepath.Join(dir, "probe"), "agent:a", "write a note", "notes", map[string]any{"text": "hi"}, ts(0))
	if err != nil {
		t.Fatal(err)
	}
	target := filepath.Join(inbox, sid[:16]+".json")
	os.Symlink(victim, target)
	if again, err := Submit(inbox, "agent:a", "write a note", "notes", map[string]any{"text": "hi"}, ts(0)); err != nil || again != sid {
		t.Fatalf("submit: %v %v", again, err)
	}
	if !untouched() || isLink(target) {
		t.Fatalf("submit wrote through the link: victim untouched %v, target a link %v", untouched(), isLink(target))
	}
}

// Added 29 Nov 2026: the save went through a fixed <log>.tmp, so a link put there by someone who
// could write to the log's folder had the file it pointed to overwritten.
func TestASaveDoesNotWriteThroughALink(t *testing.T) {
	p := fresh(t)
	victim := filepath.Join(t.TempDir(), "victim.txt")
	os.WriteFile(victim, []byte("the owner's file\n"), 0o644)
	os.Symlink(victim, p+".tmp")
	if _, err := Request(p, rules(t), "agent:a", "write a note", "notes", nil, ts(0)); err != nil {
		t.Fatal(err)
	}
	if b, _ := os.ReadFile(victim); string(b) != "the owner's file\n" {
		t.Fatalf("the save wrote through the link: %q", b)
	}
}
