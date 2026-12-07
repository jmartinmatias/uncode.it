package keeper

// The keeper's save against the storage contract of level -2 (specs/level-neg2/STORAGE.md,
// proofs/lean/Uncode/LevelNeg2.lean). Added 7 Dec 2026.
//
// A real child process (this test program, started again) saves to a log and is killed while it
// saves: at each of the four moments between the steps of a save, and at moments chosen from
// outside. After each kill the log must be readable, hold the old content or the new content, and
// hold every save that had returned.
//
// A killed process loses nothing the system already holds, so these runs try the rename (old or
// new, never a mix) and the order of the steps, as storage_crash_old_or_new states them. They do
// not try a power cut: that synced data is on the disk is the contract's assumption.
// scripts/mixed_writers.py kills writers of three languages on one log and checks the acknowledged
// requests at the end; it does not look at the file after each kill, and not between the steps.

import (
	"bufio"
	"bytes"
	"fmt"
	"math/rand"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
	"syscall"
	"testing"
	"time"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
)

var storageRules = gate.Rules{"notes": gate.Rule{Approval: false}}

func killSelf() {
	if p, err := os.FindProcess(os.Getpid()); err == nil {
		_ = p.Kill()
	}
	time.Sleep(time.Minute) // never reached: the kill ends the process
}

// TestStorageChild is the child, and does nothing when the test program is run as usual. It saves
// `count` requests named save-<n> from `first` on, says TRY <n> before each and ACK <n> after each
// save has returned. With a moment 0..3 it kills itself during save number `die`: 0 before the
// temporary file is synced, 1 after it (before the rename), 2 after the rename (before the folder
// is synced), 3 after the folder is synced (before the save returns).
func TestStorageChild(t *testing.T) {
	spec := strings.Split(os.Getenv("KEEPER_STORAGE_CHILD"), ",")
	if len(spec) != 5 {
		return
	}
	log := spec[0]
	first, _ := strconv.Atoi(spec[1])
	count, _ := strconv.Atoi(spec[2])
	die, _ := strconv.Atoi(spec[3])
	moment, _ := strconv.Atoi(spec[4])
	now, real := first, syncFile
	syncFile = func(f *os.File) error {
		at := 0
		if st, err := f.Stat(); err == nil && st.IsDir() {
			at = 2
		}
		if now == die && moment == at {
			killSelf()
		}
		err := real(f)
		if now == die && moment == at+1 {
			killSelf()
		}
		return err
	}
	out := bufio.NewWriter(os.Stdout)
	for n := first; n < first+count; n++ {
		now = n
		fmt.Fprintln(out, "TRY", n)
		out.Flush()
		if _, err := Request(log, storageRules, "agent:a", "save-"+strconv.Itoa(n), "notes", nil); err != nil {
			fmt.Fprintln(out, "ERR", err)
			out.Flush()
			os.Exit(3)
		}
		fmt.Fprintln(out, "ACK", n)
		out.Flush()
	}
	os.Exit(0)
}

func storageChild(t *testing.T, log string, first, count, die, moment int) (*exec.Cmd, *bufio.Reader) {
	t.Helper()
	c := exec.Command(os.Args[0], "-test.run=^TestStorageChild$")
	c.Env = append(os.Environ(), fmt.Sprintf("KEEPER_STORAGE_CHILD=%s,%d,%d,%d,%d", log, first, count, die, moment))
	pipe, err := c.StdoutPipe()
	if err != nil {
		t.Fatal(err)
	}
	if err := c.Start(); err != nil {
		t.Fatal(err)
	}
	return c, bufio.NewReader(pipe)
}

// said reads what the child said until it ended: the saves it began and those that returned.
func said(t *testing.T, r *bufio.Reader) (tried, acked []int) {
	t.Helper()
	for {
		line, err := r.ReadString('\n')
		if f := strings.Fields(line); len(f) == 2 && strings.HasSuffix(line, "\n") {
			n, _ := strconv.Atoi(f[1])
			switch f[0] {
			case "TRY":
				tried = append(tried, n)
			case "ACK":
				acked = append(acked, n)
			}
		} else if strings.HasPrefix(line, "ERR") {
			t.Fatalf("the child could not save: %s", line)
		}
		if err != nil {
			return tried, acked
		}
	}
}

// afterKill checks the log after a kill. held is what it held before this child; the result is
// what it holds now. expect is "old" or "new" where the moment of the kill decides it.
func afterKill(t *testing.T, log string, held, tried, acked []int, expect string) []int {
	t.Helper()
	if len(tried)-len(acked) > 1 || len(tried) < len(acked) || fmt.Sprint(tried[:len(acked)]) != fmt.Sprint(acked) {
		t.Fatalf("the child said it tried %v and saved %v", tried, acked)
	}
	before, err := os.ReadFile(log)
	if err != nil {
		t.Fatal(err)
	}
	ClearDeadLock(log) // removes the dead writer's lock, and its temporary file
	if after, _ := os.ReadFile(log); !bytes.Equal(before, after) {
		t.Fatal("removing a leftover changed the log")
	}
	if entries, _ := os.ReadDir(filepath.Dir(log)); len(entries) != 1 {
		t.Fatalf("left beside the log: %v", entries)
	}
	if v := Audit(log, storageRules); !v.Ok { // readable, and every seal holds: no mix of two saves
		t.Fatalf("the log does not check out: %+v", v)
	}
	reqs, err := Requests(log, storageRules)
	if err != nil {
		t.Fatal(err)
	}
	got := []int{}
	for _, q := range reqs {
		n, _ := strconv.Atoi(strings.TrimPrefix(q.What, "save-"))
		got = append(got, n)
	}
	old := append(append([]int{}, held...), acked...)
	fresh := append(append([]int{}, held...), tried...)
	isOld, isNew := fmt.Sprint(got) == fmt.Sprint(old), fmt.Sprint(got) == fmt.Sprint(fresh)
	if !isOld && !isNew {
		t.Fatalf("neither the old content nor the new: the log holds %v, saved %v, tried %v", got, old, fresh)
	}
	if (expect == "old" && !isOld) || (expect == "new" && !isNew) {
		t.Fatalf("expected the %s content: the log holds %v, saved %v, tried %v", expect, got, old, fresh)
	}
	return got
}

// storage_crash_old_or_new, storage_saved_survives. Before the rename the log is the old one,
// after it the new one; every save that had returned is there; the next writer goes on.
func TestAWriterKilledBetweenTheStepsOfASaveLeavesTheOldLogOrTheNew(t *testing.T) {
	log := fresh(t)
	held, rng := []int{}, rand.New(rand.NewSource(20261207))
	for moment := 0; moment < 4; moment++ {
		for _, die := range []int{0, 1 + rng.Intn(4)} { // the first save of a writer, and a later one
			first := len(held)
			c, r := storageChild(t, log, first, die+1, first+die, moment)
			tried, acked := said(t, r)
			if err := c.Wait(); err == nil || c.ProcessState.ExitCode() != -1 {
				t.Fatalf("moment %d: the child was not killed: %v", moment, err)
			}
			if len(tried) != die+1 || len(acked) != die {
				t.Fatalf("moment %d: the child tried %v and saved %v", moment, tried, acked)
			}
			expect := "old"
			if moment >= 2 {
				expect = "new"
			}
			held = afterKill(t, log, held, tried, acked, expect)
		}
	}
	if _, err := Request(log, storageRules, "agent:a", "save-"+strconv.Itoa(len(held)), "notes", nil); err != nil {
		t.Fatal(err) // and the log goes on
	}
	if reqs, _ := Requests(log, storageRules); len(reqs) != len(held)+1 || !Audit(log, storageRules).Ok {
		t.Fatal("the log did not go on after the kills")
	}
}

// The same, with the kill sent from outside while the writer saves without pause.
func TestAWriterKilledAtAMomentNobodyChoseLeavesTheOldLogOrTheNew(t *testing.T) {
	log := fresh(t)
	held, rng := []int{}, rand.New(rand.NewSource(20261207))
	for i := 0; i < 12; i++ {
		c, r := storageChild(t, log, len(held), 400, -1, -1)
		line, _ := r.ReadString('\n') // it has started its first save
		if strings.TrimSpace(line) != "TRY "+strconv.Itoa(len(held)) {
			t.Fatalf("the child began with %q", line)
		}
		time.Sleep(time.Duration(rng.Intn(30000)) * time.Microsecond)
		_ = c.Process.Kill()
		tried, acked := said(t, r)
		if err := c.Wait(); err == nil || c.ProcessState.ExitCode() != -1 {
			t.Fatalf("the child was not killed: %v", err)
		}
		held = afterKill(t, log, held, append([]int{len(held)}, tried...), acked, "")
	}
}

// ---- a folder sync that fails (8 Dec 2026) ----
// The rule (specs/level-neg2/STORAGE.md): a failure of the sync of a folder is an error and the
// save does not return as done; only a system that cannot sync a folder at all (the sync answers
// EINVAL, EBADF, ENOTSUP or EOPNOTSUPP) is passed in silence.

// folderSyncAnswers makes the sync of a folder answer code until the test ends (only the calls
// whose number, from 0, is in only, when given). The sync of a file is the real one. The count of
// folder syncs asked is behind the pointer it gives back; calling stop puts the real sync back.
func folderSyncAnswers(t *testing.T, code syscall.Errno, only ...int) (calls *int, stop func()) {
	t.Helper()
	real, n := syncFile, 0
	syncFile = func(f *os.File) error {
		if st, err := f.Stat(); err == nil && st.IsDir() {
			at := n
			n++
			hit := len(only) == 0
			for _, o := range only {
				hit = hit || o == at
			}
			if hit {
				return &os.PathError{Op: "sync", Path: f.Name(), Err: code}
			}
		}
		return real(f)
	}
	stop = func() { syncFile = real }
	t.Cleanup(stop)
	return &n, stop
}

func inPlaceSaid(err error) bool {
	return err != nil && isInPlace(err) && strings.Contains(err.Error(), "is in place") && strings.Contains(err.Error(), "not known to survive")
}

func whats(t *testing.T, log string) string {
	t.Helper()
	reqs, err := Requests(log, storageRules)
	if err != nil {
		t.Fatal(err)
	}
	var out []string
	for _, q := range reqs {
		out = append(out, q.What)
	}
	return strings.Join(out, ",")
}

func TestAFolderSyncThatFailsIsAnErrorAndTheSaveIsInPlace(t *testing.T) {
	for _, code := range []syscall.Errno{syscall.EIO, syscall.ENOSPC, syscall.EDQUOT, syscall.EROFS, syscall.EACCES} {
		log := fresh(t)
		inbox := filepath.Join(filepath.Dir(log), "inbox")
		if err := os.Mkdir(inbox, 0o755); err != nil {
			t.Fatal(err)
		}
		if _, err := Request(log, storageRules, "agent:a", "save-0", "notes", nil); err != nil {
			t.Fatal(err)
		}
		_, stop := folderSyncAnswers(t, code)
		_, err := Request(log, storageRules, "agent:a", "save-1", "notes", nil)
		if !inPlaceSaid(err) || !strings.Contains(err.Error(), code.Error()) {
			t.Fatalf("%v: a save: %v", code, err)
		}
		// in place: a reader sees the new log, whole; the lock is given back; nothing is left over
		if got := whats(t, log); got != "save-0,save-1" || !Audit(log, storageRules).Ok || beside(t, log) != "inbox,log.json" {
			t.Fatalf("%v: the log holds %s, beside it %s", code, got, beside(t, log))
		}
		if err := Init(log + ".second"); !inPlaceSaid(err) {
			t.Fatalf("%v: a new log: %v", code, err)
		}
		if links, err := Load(log + ".second"); err != nil || len(links) != 0 {
			t.Fatalf("%v: the new log is not in place: %v", code, err)
		}
		if _, err := Submit(inbox, "agent:a", "note", "notes", nil); !inPlaceSaid(err) {
			t.Fatalf("%v: a slip: %v", code, err)
		}
		if entries, _ := os.ReadDir(inbox); len(entries) != 1 || len(Slips(inbox)) != 1 {
			t.Fatalf("%v: the slip is not in place, alone", code)
		}
		stop()
		if _, err := Request(log, storageRules, "agent:a", "save-2", "notes", nil); err != nil || whats(t, log) != "save-0,save-1,save-2" {
			t.Fatalf("%v: the log does not go on: %v", code, err) // and the log goes on
		}
	}
}

func TestASystemThatCannotSyncAFolderIsPassedInSilence(t *testing.T) {
	for _, code := range []syscall.Errno{syscall.EINVAL, syscall.EBADF, syscall.ENOTSUP, syscall.EOPNOTSUPP} {
		dir := t.TempDir()
		log, inbox := filepath.Join(dir, "log.json"), filepath.Join(dir, "inbox")
		if err := os.Mkdir(inbox, 0o755); err != nil {
			t.Fatal(err)
		}
		calls, stop := folderSyncAnswers(t, code)
		if err := Init(log); err != nil {
			t.Fatalf("%v: %v", code, err)
		}
		if _, err := Request(log, storageRules, "agent:a", "save-0", "notes", nil); err != nil {
			t.Fatalf("%v: %v", code, err)
		}
		if _, err := Submit(inbox, "agent:a", "note", "notes", nil); err != nil {
			t.Fatalf("%v: %v", code, err)
		}
		report, err := Ingest(log, storageRules, inbox, nil)
		stop()
		if err != nil || len(report.Taken) != 1 || whats(t, log) != "save-0,note" {
			t.Fatalf("%v: %v %+v", code, err, report)
		}
		if *calls != 4 { // the sync was asked for each time, and its answer was passed
			t.Fatalf("%v: %d folder syncs", code, *calls)
		}
	}
}

// The slip's file is what the asker is answered with: it goes only after the save returned.
func TestASlipIsNotRemovedWhenTheSaveThatTookItIsNotKnownToSurvive(t *testing.T) {
	log := fresh(t)
	inbox := filepath.Join(filepath.Dir(log), "inbox")
	id, err := Submit(inbox, "agent:a", "note", "notes", nil)
	if err != nil {
		t.Fatal(err)
	}
	_, stop := folderSyncAnswers(t, syscall.EIO)
	_, err = Ingest(log, storageRules, inbox, nil)
	if got := Slips(inbox); !inPlaceSaid(err) || len(got) != 1 || got[0].ID != id {
		t.Fatalf("%v %+v", err, got)
	}
	stop()
	report, err := Ingest(log, storageRules, inbox, nil) // it is in the log, once
	if err != nil || report.Known != 1 || len(report.Taken)+len(report.Refused)+len(report.Skipped) != 0 || len(Slips(inbox)) != 0 || whats(t, log) != "note" {
		t.Fatalf("%v %+v", err, report)
	}
}

// Until 7 Dec 2026 the error of a failed folder sync was returned once: the next Ingest found the
// slip in the log, counted it as known and removed it, and nothing had ever synced the folder.
func TestASlipFoundInTheLogIsRemovedOnlyAfterTheFolderOfTheLogWasSynced(t *testing.T) {
	log := fresh(t)
	inbox := filepath.Join(filepath.Dir(log), "inbox")
	const asked = "2026-12-07T00:00:00Z"
	id, err := Submit(inbox, "agent:a", "note", "notes", nil, asked)
	if err != nil {
		t.Fatal(err)
	}
	file := Slips(inbox)[0].File
	_, stop := folderSyncAnswers(t, syscall.EIO)
	if _, err = Ingest(log, storageRules, inbox, nil); !inPlaceSaid(err) {
		t.Fatal(err)
	}
	for round := 0; round < 2; round++ { // the request is in the log; while its folder cannot be synced the slip stays
		report, err := Ingest(log, storageRules, inbox, nil)
		got := Slips(inbox)
		if err != nil || report.Known != 0 || len(report.Taken)+len(report.Refused) != 0 || len(report.Skipped) != 1 || len(got) != 1 || got[0].ID != id {
			t.Fatalf("round %d: %v %+v %+v", round, err, report, got)
		}
		reason := report.Skipped[0].Reason
		for _, part := range []string{"is in the log", "could not be synced", syscall.EIO.Error(), "not known to survive a power cut", "left in place"} {
			if report.Skipped[0].File != file || !strings.Contains(reason, part) {
				t.Fatalf("round %d: %q is not in %+v", round, part, report.Skipped[0])
			}
		}
	}
	stop()
	if whats(t, log) != "note" {
		t.Fatal(whats(t, log))
	}
	store, _ := os.Stat(filepath.Dir(log))
	real, synced := syncFile, []string{}
	syncFile = func(f *os.File) error {
		if st, err := f.Stat(); err == nil && st.IsDir() {
			_, gone := os.Stat(file)
			synced = append(synced, fmt.Sprintf("%v %v", os.SameFile(st, store), gone == nil))
		}
		return real(f)
	}
	report, err := Ingest(log, storageRules, inbox, nil)
	syncFile = real
	if err != nil || report.Known != 1 || len(report.Taken)+len(report.Refused)+len(report.Skipped) != 0 || len(Slips(inbox)) != 0 || whats(t, log) != "note" {
		t.Fatalf("%v %+v", err, report)
	}
	if strings.Join(synced, ",") != "true true" { // the folder of the log, and the slip was still there
		t.Fatalf("synced: %v", synced)
	}
	if again, err := Submit(inbox, "agent:a", "note", "notes", nil, asked); err != nil || again != id { // it comes round again
		t.Fatal(err, again)
	}
	calls, stop := folderSyncAnswers(t, syscall.EINVAL) // a system that cannot sync a folder: silence
	report, err = Ingest(log, storageRules, inbox, nil)
	stop()
	if err != nil || report.Known != 1 || len(report.Skipped) != 0 || *calls != 1 || len(Slips(inbox)) != 0 {
		t.Fatalf("%v %+v %d", err, report, *calls)
	}
}

func TestARefusedSlipStaysWhenItsNoteIsNotKnownToSurvive(t *testing.T) {
	log := fresh(t)
	inbox := filepath.Join(filepath.Dir(log), "inbox")
	if _, err := Submit(inbox, "agent:a", "note", "notes", nil); err != nil {
		t.Fatal(err)
	}
	no := func(Slip) string { return "not today" }
	_, stop := folderSyncAnswers(t, syscall.EIO)
	report, err := Ingest(log, storageRules, inbox, no)
	if err != nil || len(report.Refused) != 0 || len(report.Skipped) != 1 || len(Slips(inbox)) != 1 ||
		!strings.Contains(report.Skipped[0].Reason, "is in place") || !strings.Contains(report.Skipped[0].Reason, "not today") {
		t.Fatalf("%v %+v", err, report)
	}
	stop()
	report, err = Ingest(log, storageRules, inbox, no)
	if err != nil || len(report.Refused) != 1 || len(report.Skipped) != 0 || len(Slips(inbox)) != 0 {
		t.Fatalf("%v %+v", err, report)
	}
}

// At most once: with "start" not known to be on disk, a power cut could bring "allowed" back, and
// the effect would run a second time.
func TestAnEffectIsNotRunWhenItsStartIsNotKnownToSurvive(t *testing.T) {
	log, ran := fresh(t), 0
	effect := func(gate.RequestInfo) (any, error) { ran++; return "sent", nil }
	rid, err := Request(log, storageRules, "agent:a", "write a note", "notes", nil)
	if err != nil {
		t.Fatal(err)
	}
	_, stop := folderSyncAnswers(t, syscall.EIO)
	_, err = Act(log, storageRules, rid, effect)
	stop()
	if !inPlaceSaid(err) || !strings.Contains(err.Error(), "The effect was not run") || ran != 0 {
		t.Fatalf("ran %d: %v", ran, err)
	}
	if q, err := Find(log, storageRules, rid); err != nil || q.Status != gate.Started || beside(t, log) != "log.json" { // the marker of the run is gone
		t.Fatalf("%v %v %s", err, q.Status, beside(t, log))
	}
	if _, err := Act(log, storageRules, rid, effect); err == nil || !strings.Contains(err.Error(), "will not be run again") || ran != 0 {
		t.Fatalf("ran %d: %v", ran, err)
	}
}

func TestAnOutcomeThatIsNotKnownToSurviveIsSaidSo(t *testing.T) {
	log, ran := fresh(t), 0
	rid, err := Request(log, storageRules, "agent:a", "write a note", "notes", nil)
	if err != nil {
		t.Fatal(err)
	}
	_, stop := folderSyncAnswers(t, syscall.EIO, 1) // the save of "start" holds, the save of the outcome does not
	_, err = Act(log, storageRules, rid, func(gate.RequestInfo) (any, error) { ran++; return "sent", nil })
	stop()
	if !inPlaceSaid(err) || !strings.Contains(err.Error(), "the effect ran and its outcome is in the log") || strings.Contains(err.Error(), "not recorded") || ran != 1 {
		t.Fatalf("ran %d: %v", ran, err)
	}
	if q, err := Find(log, storageRules, rid); err != nil || q.Status != gate.Done || beside(t, log) != "log.json" {
		t.Fatalf("%v %v", err, q.Status)
	}
}

// ---- a new inbox (8 Dec 2026) ----
// Until then Submit made a missing inbox and did not sync the folder above it: a power cut could
// take a first slip together with its inbox.
func TestSubmitSyncsTheFolderAboveEachFolderItMakesBeforeItWritesTheSlip(t *testing.T) {
	dir := t.TempDir()
	inbox := filepath.Join(dir, "a", "b", "inbox")
	folders := []string{dir, filepath.Join(dir, "a"), filepath.Join(dir, "a", "b"), inbox}
	var synced []string
	real := syncFile
	syncFile = func(f *os.File) error {
		st, err := f.Stat()
		if err != nil {
			return err
		}
		if st.IsDir() {
			for _, name := range folders {
				if other, err := os.Stat(name); err == nil && os.SameFile(st, other) {
					synced = append(synced, "."+strings.TrimPrefix(name, dir))
				}
			}
		} else {
			entries, _ := os.ReadDir(inbox)
			synced = append(synced, fmt.Sprintf("file %d", len(entries))) // how many names the inbox holds when the slip is synced
		}
		return real(f)
	}
	defer func() { syncFile = real }()
	if _, err := Submit(inbox, "agent:a", "note", "notes", nil); err != nil {
		t.Fatal(err)
	}
	if got := strings.Join(synced, ","); got != ".,./a,./a/b,file 1,./a/b/inbox" {
		t.Fatalf("a new inbox: synced %s", got)
	}
	synced = nil
	if _, err := Submit(inbox, "agent:a", "another", "notes", nil); err != nil { // the inbox is there: nothing above it is synced
		t.Fatal(err)
	}
	if got := strings.Join(synced, ","); got != "file 2,./a/b/inbox" || len(Slips(inbox)) != 2 {
		t.Fatalf("an inbox that is there: synced %s", got)
	}
}

func TestWhenTheFolderAboveANewInboxCannotBeSyncedSubmitSaysSoAndWritesNoSlip(t *testing.T) {
	inbox := filepath.Join(t.TempDir(), "inbox")
	_, stop := folderSyncAnswers(t, syscall.EIO)
	_, err := Submit(inbox, "agent:a", "note", "notes", nil)
	stop()
	if entries, _ := os.ReadDir(inbox); !inPlaceSaid(err) || !strings.Contains(err.Error(), "the new folder") || len(entries) != 0 {
		t.Fatalf("%v, %d names in the inbox", err, len(entries))
	}
	if err := os.Remove(inbox); err != nil {
		t.Fatal(err)
	}
	calls, stop := folderSyncAnswers(t, syscall.EINVAL) // a system that cannot sync a folder: silence
	_, err = Submit(inbox, "agent:a", "note", "notes", nil)
	stop()
	if err != nil || *calls != 2 || len(Slips(inbox)) != 1 {
		t.Fatalf("%v, %d folder syncs", err, *calls)
	}
}
