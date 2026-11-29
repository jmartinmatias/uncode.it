// Package keeper keeps a gate's log in a file, so that programs and people can share one gate
// across runs: load and save with the head checked, one writer at a time, the clock, and the
// pattern for acting on the outside world at most once (specs/level-4/keeper/SPEC.md).
// The file is the same in every language: {"log": [...], "head": "..."}.
package keeper

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"sort"
	"strconv"
	"strings"
	"syscall"
	"time"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/signature"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
)

type storedLink struct {
	Entry any    `json:"entry"`
	Prev  string `json:"prev"`
	Seal  string `json:"seal"`
}

type stored struct {
	Log  []storedLink `json:"log"`
	Head *string      `json:"head"`
}

func writeTo(file string, log []chain.Link) error {
	out := stored{Log: make([]storedLink, len(log))}
	for i, l := range log {
		out.Log[i] = storedLink{l.Entry, l.Prev, l.Seal}
	}
	head := chain.Head(log)
	out.Head = &head
	data, err := json.MarshalIndent(out, "", " ")
	if err != nil {
		return err
	}
	return writeFile(file, append(data, '\n'))
}

func writeFile(file string, data []byte) error {
	f, err := os.OpenFile(file, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0o644) // a new file, never through a link
	if err != nil {
		return err
	}
	if _, err = f.Write(data); err == nil {
		err = f.Sync()
	}
	if cerr := f.Close(); err == nil {
		err = cerr
	}
	return err
}

func write(path string, log []chain.Link) error {
	// Until 29 Nov 2026 the save went through a fixed <log>.tmp, opened for writing, so a link put at that name by someone who could write to the log's folder had a file of the keeper's owner overwritten. Now a new file of this writer's own, created exclusively; one left by a writer that died is swept.
	tmp := fmt.Sprintf("%s.tmp.%d.%08x", path, os.Getpid(), uint32(time.Now().UnixNano()))
	if err := writeTo(tmp, log); err != nil {
		os.Remove(tmp)
		return err
	}
	return os.Rename(tmp, path) // the file is the old log or the new one, never half of each
}

// create puts an empty log at path only if nothing is there; true when this call made it. The
// log appears whole or not at all, and a log that exists is never replaced, however many
// programs start at the same moment. Until 25 Nov 2026 Init checked and then wrote, through the
// file the writers use: programs starting together could fail, or replace a log that held records.
func create(path string) (bool, error) {
	mine := fmt.Sprintf("%s.new.%d.%d", path, os.Getpid(), time.Now().UnixNano())
	if err := writeTo(mine, chain.Empty()); err != nil {
		return false, fmt.Errorf("keeper: cannot create a log at %s: %v", path, err)
	}
	defer os.Remove(mine)
	if err := os.Link(mine, path); err != nil { // fails when path exists; never replaces it
		if errors.Is(err, os.ErrExist) {
			return false, nil
		}
		return false, fmt.Errorf("keeper: cannot create a log at %s: %v", path, err)
	}
	return true, nil
}

// Init creates an empty log. Refused when the file exists: a log is never started over.
func Init(path string) error {
	made, err := create(path)
	if err == nil && !made {
		err = fmt.Errorf("keeper: %s exists; a log is never started over", path)
	}
	return err
}

// OpenLog makes sure there is a log at path: it creates an empty one if nothing is there, and
// otherwise checks that what is there is a log. Safe from any number of programs at once.
// The first result is true when this call created it.
func OpenLog(path string) (bool, error) {
	made, err := create(path)
	if err != nil {
		return false, err
	}
	_, err = Load(path)
	return made, err
}

// Load reads the log and checks it against its recorded head.
func Load(path string) ([]chain.Link, error) {
	data, err := os.ReadFile(path)
	var s stored
	if err != nil || json.Unmarshal(data, &s) != nil || s.Head == nil || s.Log == nil {
		return nil, fmt.Errorf("keeper: cannot read a log from %s", path)
	}
	log := make([]chain.Link, len(s.Log))
	for i, l := range s.Log {
		log[i] = chain.Link{Entry: l.Entry, Prev: l.Prev, Seal: l.Seal}
	}
	if chain.Head(log) != *s.Head {
		return nil, fmt.Errorf("keeper: %s: the log was cut or its head changed", path)
	}
	return log, nil
}

// Save writes the log and its head.
func Save(path string, log []chain.Link) error { return write(path, log) }

// Wait is how long Update waits for another writer before giving up.
var Wait = 5 * time.Second

// Owner is who holds a lock. Alive is true or false for a process on this machine, and nil for a
// lock taken on another machine or where this system cannot tell.
type Owner struct {
	Pid   int
	Host  string
	At    string
	Alive *bool
}

// zombie says whether a process has ended but its parent has not collected it yet: it answers a
// signal, but runs nothing and holds nothing. Until 29 Nov 2026 its lock counted as held by a live
// writer, and every other writer waited for ever. Read from Linux /proc; elsewhere not known: false.
func zombie(pid int) bool {
	data, err := os.ReadFile(fmt.Sprintf("/proc/%d/stat", pid))
	if err != nil {
		return false
	}
	s := string(data)
	i := strings.LastIndex(s, ")")
	if i < 0 {
		return false
	}
	fields := strings.Fields(s[i+1:])
	return len(fields) > 0 && fields[0] == "Z"
}

// LockOwner says who holds the lock of the log at path, or nil when there is no lock or it does not say.
func LockOwner(path string) *Owner { return ownerOf(path + ".lock") }

// take creates file holding who takes it, only if it is not there; true when this call made it.
// The owner is written to a file of this writer's own and linked into place, so the file appears
// with its owner in it or not at all (the same words the Python and TypeScript keepers write and
// read). Until 29 Nov 2026 the lock was made empty and the owner written after: a writer killed
// in between left a lock that said nobody. A writer killed between the link and the removal of
// its own file leaves `<file>.<pid>.<hex>`; ClearDeadLock removes it.
func take(file string) (bool, error) {
	mine := fmt.Sprintf("%s.%d.%08x", file, os.Getpid(), uint32(time.Now().UnixNano()))
	host, _ := os.Hostname()
	owner, _ := json.Marshal(map[string]any{"pid": os.Getpid(), "host": host, "at": time.Now().UTC().Format("2006-01-02T15:04:05Z")})
	f, err := os.OpenFile(mine, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0o600)
	if err != nil {
		return false, err
	}
	_, err = f.Write(owner)
	if cerr := f.Close(); err == nil {
		err = cerr
	}
	defer os.Remove(mine)
	if err != nil {
		return false, err
	}
	if err := os.Link(mine, file); err != nil { // fails when file is there; never replaces it
		if errors.Is(err, os.ErrExist) {
			return false, nil
		}
		return false, err
	}
	return true, nil
}

func pidAlive(pid int) bool {
	p, err := os.FindProcess(pid)
	if err == nil {
		err = p.Signal(syscall.Signal(0))
	}
	if err != nil && !errors.Is(err, syscall.EPERM) {
		return false
	}
	return !zombie(pid)
}

func runningFile(path, id string) string {
	if len(id) > 16 {
		id = id[:16]
	}
	return path + ".running." + id
}

// Running says whether the request is being carried out right now by a live process: true when a
// process on this machine that is still running started it, false when none is (it died, or nothing
// runs it), nil when it was started on another machine. Added 29 Nov 2026: until then a call another
// live program was running looked exactly like one left by a dead program.
func Running(path, id string) *bool {
	no := false
	marker := runningFile(path, id)
	owner := ownerOf(marker)
	if owner == nil {
		return &no
	}
	if owner.Alive != nil && !*owner.Alive {
		os.Remove(marker)
	}
	return owner.Alive
}

// sweep removes what killed writers left of their own files, when that process is gone.
func sweep(path string) {
	dir, base := filepath.Split(path)
	if dir == "" {
		dir = "."
	}
	entries, err := os.ReadDir(dir)
	if err != nil {
		return
	}
	for _, e := range entries {
		for _, prefix := range []string{base + ".lock.", base + ".lock.clearing.", base + ".running.", base + ".tmp."} {
			if !strings.HasPrefix(e.Name(), prefix) {
				continue
			}
			rest := strings.Split(e.Name()[len(prefix):], ".")
			if strings.HasSuffix(prefix, ".running.") {
				if len(rest) == 1 && len(rest[0]) == 16 { // a marker itself, left by a process that died after its outcome
					if o := ownerOf(filepath.Join(dir, e.Name())); o != nil && o.Alive != nil && !*o.Alive {
						os.Remove(filepath.Join(dir, e.Name()))
					}
					continue
				}
				rest = rest[1:] // <log>.running.<id>.<pid>.<hex>: a marker's own file
			}
			if pid, err := strconv.Atoi(rest[0]); len(rest) == 2 && err == nil && len(rest[1]) == 8 && !pidAlive(pid) {
				os.Remove(filepath.Join(dir, e.Name()))
			}
		}
	}
}

func ownerOf(file string) *Owner {
	data, err := os.ReadFile(file)
	var o struct {
		Pid  *int    `json:"pid"`
		Host *string `json:"host"`
		At   string  `json:"at"`
	}
	if err != nil || json.Unmarshal(data, &o) != nil || o.Pid == nil || *o.Pid <= 0 || o.Host == nil {
		return nil
	}
	owner := &Owner{Pid: *o.Pid, Host: *o.Host, At: o.At}
	if host, _ := os.Hostname(); host == owner.Host {
		alive := pidAlive(owner.Pid)
		owner.Alive = &alive
	}
	return owner
}

// ClearDeadLock removes the lock of the log at path, only when it says it was taken by a process
// on this machine that is no longer running. True when a lock was removed. Any other lock is left alone.
func ClearDeadLock(path string) bool {
	lock, clearing := path+".lock", path+".lock.clearing"
	sweep(path)
	took, err := take(clearing) // one clearer at a time
	if err != nil {
		return false
	}
	if !took { // a clearer that was killed left its file
		mate := ownerOf(clearing)
		if mate == nil || mate.Alive == nil || *mate.Alive {
			return false
		}
		os.Remove(clearing)
		if took, err = take(clearing); !took || err != nil {
			return false
		}
	}
	defer os.Remove(clearing)
	owner := LockOwner(path)
	if owner == nil || owner.Alive == nil || *owner.Alive {
		return false
	}
	return os.Remove(lock) == nil
}

// Update loads, changes and saves, with one writer at a time. Nothing is saved when change fails.
func Update(path string, change func([]chain.Link) ([]chain.Link, error)) ([]chain.Link, error) {
	lock, deadline := path+".lock", time.Now().Add(Wait)
	for {
		took, err := take(lock)
		if took {
			break
		}
		if err == nil {
			err = os.ErrExist
		}
		// Only a lock that exists is worth waiting for. A missing folder, or one that may not
		// be written, will not get better by waiting.
		if !errors.Is(err, os.ErrExist) {
			return nil, fmt.Errorf("keeper: cannot take the lock for %s: %v", path, err)
		}
		if owner := LockOwner(path); owner != nil && owner.Alive != nil && !*owner.Alive {
			return nil, fmt.Errorf("keeper: %s is locked by another writer, process %d on this machine, which is no longer running; call ClearDeadLock or delete %s", path, owner.Pid, lock)
		}
		if time.Now().After(deadline) {
			return nil, fmt.Errorf("keeper: %s is locked by another writer; if none is running, delete %s", path, lock)
		}
		time.Sleep(50 * time.Millisecond)
	}
	defer os.Remove(lock)
	log, err := Load(path)
	if err != nil {
		return nil, err
	}
	if log, err = change(log); err != nil {
		return nil, err
	}
	return log, write(path, log)
}

// Now is the time for the next record: the clock in UTC (or at, when given), never earlier than the last record.
func Now(log []chain.Link, at ...string) string {
	t := time.Now().UTC().Format("2006-01-02T15:04:05Z")
	if len(at) > 0 && at[0] != "" {
		t = at[0]
	}
	if len(log) > 0 {
		if e, ok := log[len(log)-1].Entry.(map[string]any); ok {
			if last, _ := e["when"].(string); last > t {
				return last
			}
		}
	}
	return t
}

// Requests lists every request in the stored log.
func Requests(path string, rules gate.Rules) ([]gate.RequestInfo, error) {
	log, err := Load(path)
	if err != nil {
		return nil, err
	}
	return gate.Requests(rules, log)
}

// Pending lists the requests that still need something: an approval, to be run, or a person to resolve them.
func Pending(path string, rules gate.Rules) ([]gate.RequestInfo, error) {
	all, err := Requests(path, rules)
	out := []gate.RequestInfo{}
	for _, q := range all {
		if q.Status == gate.Waiting || q.Status == gate.Allowed || q.Status == gate.Started {
			out = append(out, q)
		}
	}
	return out, err
}

func findIn(rules gate.Rules, log []chain.Link, prefix string) (gate.RequestInfo, error) {
	all, err := gate.Requests(rules, log)
	if err != nil {
		return gate.RequestInfo{}, err
	}
	hits := []gate.RequestInfo{}
	for _, q := range all {
		if len(prefix) >= 6 && strings.HasPrefix(q.ID, prefix) {
			hits = append(hits, q)
		}
	}
	if len(hits) != 1 {
		n := "no"
		if len(hits) > 1 {
			n = "more than one"
		}
		return gate.RequestInfo{}, fmt.Errorf("keeper: %s request starts with %q (give at least 6 characters)", n, prefix)
	}
	return hits[0], nil
}

// Find returns the one request whose id starts with prefix (at least 6 characters).
func Find(path string, rules gate.Rules, prefix string) (gate.RequestInfo, error) {
	log, err := Load(path)
	if err != nil {
		return gate.RequestInfo{}, err
	}
	return findIn(rules, log, prefix)
}

// Verdict is the result of an audit.
type Verdict struct {
	Ok     bool
	At     int
	Reason string
}

// Audit checks the head, every link, every rule and every signature again.
func Audit(path string, rules gate.Rules) Verdict {
	log, err := Load(path)
	if err != nil {
		return Verdict{false, 0, err.Error()}
	}
	c := gate.Audit(rules, log)
	return Verdict{c.Ok, c.At, c.Reason}
}

// Request records a request and returns its id.
func Request(path string, rules gate.Rules, who, what, rule string, data any, at ...string) (string, error) {
	log, err := Update(path, func(log []chain.Link) ([]chain.Link, error) {
		return gate.Request(rules, log, who, what, rule, Now(log, at...), data)
	})
	return chain.Head(log), err
}

// Answer approves or denies (kind "approve" or "deny"). With a secret key the answer is signed.
func Answer(path string, rules gate.Rules, kind, prefix, who, secret string, at ...string) (gate.RequestInfo, error) {
	if kind != "approve" && kind != "deny" {
		return gate.RequestInfo{}, errors.New(`keeper: an answer is "approve" or "deny"`)
	}
	log, err := Update(path, func(log []chain.Link) ([]chain.Link, error) {
		q, err := findIn(rules, log, prefix)
		if err != nil {
			return nil, err
		}
		when, word, sig := Now(log, at...), "approval", []string{}
		if kind == "deny" {
			word = "denial"
		}
		if secret != "" {
			s, err := signature.Sign(gate.ApprovalMessage(word, q.ID, who, when), secret)
			if err != nil {
				return nil, errors.New("keeper: that is not a signing key")
			}
			sig = []string{s}
		}
		if kind == "approve" {
			return gate.Approve(rules, log, who, q.ID, when, sig...)
		}
		return gate.Deny(rules, log, who, q.ID, when, sig...)
	})
	if err != nil {
		return gate.RequestInfo{}, err
	}
	return findIn(rules, log, prefix)
}

// Check runs a request's check and records what was seen: run gets the request and returns
// whether it passed and the evidence. With a secret key the record is signed. The check runs
// outside the lock.
func Check(path string, rules gate.Rules, prefix, who string, run func(gate.RequestInfo) (bool, any), secret string, at ...string) (gate.RequestInfo, error) {
	q, err := Find(path, rules, prefix)
	if err != nil {
		return gate.RequestInfo{}, err
	}
	passed, evidence := run(q)
	log, err := Update(path, func(log []chain.Link) ([]chain.Link, error) {
		when, sig := Now(log, at...), []string{}
		if secret != "" {
			s, err := signature.Sign(gate.CheckMessage(q.ID, who, when, passed, evidence), secret)
			if err != nil {
				return nil, errors.New("keeper: that is not a signing key")
			}
			sig = []string{s}
		}
		return gate.Checked(rules, log, who, q.ID, when, passed, evidence, sig...)
	})
	if err != nil {
		return gate.RequestInfo{}, err
	}
	return findIn(rules, log, prefix)
}

// Outcome is what Act reports: the result of the effect, or why it failed.
type Outcome struct {
	Ok     bool
	Result any
	Reason string
	// Attempts is how many times the effect was tried, when more than one try was asked for.
	Attempts int
}

// Tries says how often ActWith may try the effect: up to Attempts in all (below 1 means 1),
// waiting Wait between them. Ask for more than one only when a failed attempt leaves the outside
// world as it was: the keeper cannot check it.
type Tries struct {
	Attempts int
	Wait     time.Duration
}

// Act carries out an allowed request, at most once. "start" is saved to the file before effect
// runs; effect gets the request and returns the result, or an error to report a failure. A
// request found started, with no outcome, is not run: a person has to find out what happened and
// call Resolve.
func Act(path string, rules gate.Rules, prefix string, effect func(gate.RequestInfo) (any, error), at ...string) (Outcome, error) {
	return ActWith(path, rules, prefix, effect, Tries{}, at...)
}

// ActWith is Act with several tries: when the effect fails it is tried again, up to
// tries.Attempts times, inside the one "start". A process that dies during the tries leaves the
// request started, and it is not tried again.
func ActWith(path string, rules gate.Rules, prefix string, effect func(gate.RequestInfo) (any, error), tries Tries, at ...string) (Outcome, error) {
	var q gate.RequestInfo
	// The marker says, while the effect runs, which process is carrying it out (see Running). It is
	// made inside the update, before "start" is saved, so nobody can see the request started with no
	// marker. Until 29 Nov 2026 it was made after: in between, another program saw a started request
	// that no live process was running, and Stuck called a person.
	marker, marked := "", false
	_, err := Update(path, func(log []chain.Link) ([]chain.Link, error) {
		found, err := findIn(rules, log, prefix)
		if err != nil {
			return nil, err
		}
		if found.Status == gate.Started {
			return nil, errors.New("keeper: that request was started and its outcome was never recorded; it will not be run again: resolve it")
		}
		if found.Status != gate.Allowed {
			return nil, fmt.Errorf("keeper: that request is %s, not allowed", found.Status)
		}
		q = found
		if !marked {
			marker = runningFile(path, found.ID)
			marked, _ = take(marker)
		}
		return gate.Start(rules, log, found.ID, Now(log, at...))
	})
	if marked {
		defer os.Remove(marker)
	}
	if err != nil {
		return Outcome{}, err
	}
	// An effect that panics has failed: that is an outcome to record, not the end of the program.
	once := func() (result any, failure error) {
		defer func() {
			if p := recover(); p != nil {
				result, failure = nil, fmt.Errorf("the effect panicked: %v", p)
			}
		}()
		return effect(q)
	}
	limit, made := tries.Attempts, 0
	if limit < 1 {
		limit = 1
	}
	var result any
	var failure error
	for {
		made++
		if result, failure = once(); failure == nil || made >= limit {
			break
		}
		if tries.Wait > 0 {
			time.Sleep(tries.Wait)
		}
	}
	reported := 0
	if limit > 1 {
		reported = made
	}
	if failure != nil {
		reason := failure.Error()
		if len(reason) > 300 {
			reason = reason[:300]
		}
		if made > 1 {
			if len(reason) > 270 {
				reason = reason[:270]
			}
			reason = fmt.Sprintf("%s (after %d attempts)", reason, made)
		}
		_, err = Update(path, func(log []chain.Link) ([]chain.Link, error) {
			return gate.Fail(rules, log, q.ID, Now(log, at...), reason)
		})
		return Outcome{Ok: false, Reason: reason, Attempts: reported}, err
	}
	// The effect ran. If what it gave cannot be written to the log, the log still says done, with
	// a note in place of the result: "started" is kept for a process that died.
	recorded := result
	if _, bad := hash.Hash(result); bad != nil {
		recorded = map[string]any{"result_not_recorded": fmt.Sprintf("a %T is not plain data", result)}
	}
	_, err = Update(path, func(log []chain.Link) ([]chain.Link, error) {
		return gate.Finish(rules, log, q.ID, Now(log, at...), recorded)
	})
	return Outcome{Ok: true, Result: result, Attempts: reported}, err
}

// Resolve lets a person record how a started request ended, after checking the outside world.
// Pass found for "done", or a non-empty failed for "failed".
func Resolve(path string, rules gate.Rules, prefix, who string, found any, failed string, at ...string) (gate.RequestInfo, error) {
	log, err := Update(path, func(log []chain.Link) ([]chain.Link, error) {
		q, err := findIn(rules, log, prefix)
		if err != nil {
			return nil, err
		}
		if q.Status != gate.Started {
			return nil, fmt.Errorf("keeper: that request is %s; only a started one with no outcome is resolved", q.Status)
		}
		if q.Who == who {
			return nil, errors.New("keeper: self resolve: whoever asked cannot say how it ended; someone else checks the outside world")
		}
		if failed != "" {
			return gate.Fail(rules, log, q.ID, Now(log, at...), "resolved by "+who+": "+failed)
		}
		return gate.Finish(rules, log, q.ID, Now(log, at...), map[string]any{"resolved_by": who, "found": found})
	})
	if err != nil {
		return gate.RequestInfo{}, err
	}
	return findIn(rules, log, prefix)
}

// Slip is a request written by a party that does not hold the log.
type Slip struct {
	Who     string
	What    string
	Rule    string
	Data    any
	AskedAt string
}

func (s Slip) value() map[string]any {
	return map[string]any{"who": s.Who, "what": s.What, "rule": s.Rule, "data": s.Data, "asked_at": s.AskedAt}
}

// SlipFile is one file found in an inbox: a slip with its id, or a problem.
type SlipFile struct {
	ID      string
	File    string
	Slip    Slip
	Problem string
}

// Submit writes a request slip into the inbox folder and returns its id. A slip is one small
// file named after its own content, so two parties writing slips never touch the same file. The
// keeper of the log takes slips in with Ingest. Pass at to fix the time asked; otherwise the clock.
func Submit(inbox, who, what, rule string, data any, at ...string) (string, error) {
	slip := Slip{who, what, rule, data, time.Now().UTC().Format("2006-01-02T15:04:05Z")}
	if len(at) > 0 && at[0] != "" {
		slip.AskedAt = at[0]
	}
	for name, v := range map[string]string{"who": who, "what": what, "rule": rule} {
		if v == "" {
			return "", fmt.Errorf("keeper: a slip needs %s", name)
		}
	}
	id, err := hash.Hash(slip.value())
	if err != nil {
		return "", errors.New("keeper: the data of a slip must be plain data")
	}
	if err := os.MkdirAll(inbox, 0o755); err != nil {
		return "", err
	}
	body, err := json.MarshalIndent(slip.value(), "", " ")
	if err != nil {
		return "", errors.New("keeper: the data of a slip must be plain data")
	}
	target := filepath.Join(inbox, id[:16]+".json")
	return id, writeNew(target, append(body, '\n')) // not through a link (29 Nov 2026)
}

// Slips lists the slips waiting in the inbox, in name order.
func Slips(inbox string) []SlipFile {
	entries, err := os.ReadDir(inbox)
	if err != nil {
		return nil
	}
	names := []string{}
	for _, e := range entries {
		if n := e.Name(); e.Type().IsRegular() && strings.HasSuffix(n, ".json") && !strings.HasSuffix(n, ".refused.json") { // a link is not read
			names = append(names, n)
		}
	}
	sort.Strings(names)
	out := []SlipFile{}
	for _, name := range names {
		file := filepath.Join(inbox, name)
		var v map[string]any
		data, _ := os.ReadFile(file)
		who, a := "", false
		what, b := "", false
		rule, c := "", false
		asked, d := "", false
		if json.Unmarshal(data, &v) == nil && len(v) == 5 {
			who, a = v["who"].(string)
			what, b = v["what"].(string)
			rule, c = v["rule"].(string)
			asked, d = v["asked_at"].(string)
		}
		_, hasData := v["data"]
		if !(a && b && c && d && hasData) {
			out = append(out, SlipFile{File: file, Problem: "not a slip"})
			continue
		}
		slip := Slip{who, what, rule, v["data"], asked}
		id, err := hash.Hash(slip.value())
		if err != nil || id[:16]+".json" != name {
			out = append(out, SlipFile{File: file, Problem: "the name does not match the content: the slip was edited"})
			continue
		}
		out = append(out, SlipFile{ID: id, File: file, Slip: slip})
	}
	return out
}

// IngestReport says what Ingest did with each slip.
type IngestReport struct {
	Taken   []Taken
	Refused []Refusal
	Known   int
}

// Taken pairs a slip with the request it became.
type Taken struct{ Slip, ID string }

// Refusal names the file a refused slip was renamed to, and why.
type Refusal struct{ File, Reason string }

func hasSlip(log []chain.Link, id string) bool {
	for _, l := range log {
		e, _ := l.Entry.(map[string]any)
		d, _ := e["detail"].(map[string]any)
		data, _ := d["data"].(map[string]any)
		if d["kind"] == "request" && data["slip"] == id {
			return true
		}
	}
	return false
}

// Ingest takes every slip in the inbox into the log, one request each, and removes its file.
// Only the keeper of the log calls this, so the log has one writer however many parties ask. The
// request's data is {slip, asked_at, payload}. A slip already in the log is not taken twice.
// accept may return a reason to refuse a slip (pass nil to accept all); a refused slip is renamed
// <name>.refused.json with the reason inside.
func Ingest(path string, rules gate.Rules, inbox string, accept func(Slip) string, at ...string) (IngestReport, error) {
	report := IngestReport{}
	for _, item := range Slips(inbox) {
		reason := item.Problem
		if reason == "" {
			log, err := Load(path)
			if err != nil {
				return report, err
			}
			if hasSlip(log, item.ID) { // it came round again: drop it quietly, before judging it
				report.Known++
				os.Remove(item.File)
				continue
			}
		}
		if reason == "" && accept != nil {
			reason = accept(item.Slip)
		}
		if reason == "" {
			before, err := Load(path)
			if err != nil {
				return report, err
			}
			log, err := Update(path, func(log []chain.Link) ([]chain.Link, error) {
				for _, l := range log {
					e, _ := l.Entry.(map[string]any)
					d, _ := e["detail"].(map[string]any)
					data, _ := d["data"].(map[string]any)
					if d["kind"] == "request" && data["slip"] == item.ID {
						return log, nil
					}
				}
				data := map[string]any{"slip": item.ID, "asked_at": item.Slip.AskedAt, "payload": item.Slip.Data}
				return gate.Request(rules, log, item.Slip.Who, item.Slip.What, item.Slip.Rule, Now(log, at...), data)
			})
			if err == nil {
				if len(log) == len(before) {
					report.Known++
				} else {
					report.Taken = append(report.Taken, Taken{item.ID, chain.Head(log)})
				}
				os.Remove(item.File)
				continue
			}
			if msg := err.Error(); strings.Contains(msg, "locked by another writer") || strings.Contains(msg, "cannot read a log") || strings.Contains(msg, "was cut") {
				return report, err
			}
			reason = err.Error()
		}
		refused := strings.TrimSuffix(item.File, ".json") + ".refused.json"
		var slip any
		if item.Problem == "" {
			slip = item.Slip.value()
		}
		body, _ := json.MarshalIndent(map[string]any{"reason": reason, "slip": slip}, "", " ")
		// Until 29 Nov 2026 the refused note was written through whatever stood at its name: an inbox writer (an agent) who put a link there, to a file of the keeper's owner, had that file overwritten. Now it is written to a new file of its own and renamed into place, which replaces a link instead of following it; and a link in the inbox is not read as a slip.
		_ = writeNew(refused, append(body, '\n'))
		os.Remove(item.File)
		report.Refused = append(report.Refused, Refusal{refused, reason})
	}
	return report, nil
}

// ReadRules reads gate rules from a JSON file: {rule: {approval, approvers, needs, keys}}.
func ReadRules(path string) (gate.Rules, error) {
	var raw map[string]struct {
		Approval  bool              `json:"approval"`
		Approvers []string          `json:"approvers"`
		Needs     int               `json:"needs"`
		Keys      map[string]string `json:"keys"`
		Check     bool              `json:"check"`
		Checkers  []string          `json:"checkers"`
	}
	data, err := os.ReadFile(path)
	if err != nil || json.Unmarshal(data, &raw) != nil {
		return nil, fmt.Errorf("keeper: cannot read rules from %s", path)
	}
	rules := gate.Rules{}
	for name, r := range raw {
		rules[name] = gate.Rule{Approval: r.Approval, Approvers: r.Approvers, Needs: r.Needs, Keys: r.Keys, Check: r.Check, Checkers: r.Checkers}
	}
	return rules, nil
}

// writeNew writes data to target without following what stands at its name: to a new file of its
// own, then renamed into place (see Ingest).
func writeNew(target string, data []byte) error {
	tmp := fmt.Sprintf("%s.%d.%08x.tmp", target, os.Getpid(), uint32(time.Now().UnixNano()))
	f, err := os.OpenFile(tmp, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0o644)
	if err != nil {
		return err
	}
	_, werr := f.Write(data)
	if cerr := f.Close(); werr == nil && cerr == nil {
		return os.Rename(tmp, target)
	}
	os.Remove(tmp)
	if werr != nil {
		return werr
	}
	return errors.New("keeper: could not write " + target)
}
