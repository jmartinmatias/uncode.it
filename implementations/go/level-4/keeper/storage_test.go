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
