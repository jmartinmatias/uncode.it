// Package keeper keeps a gate's log in a file, so that programs and people can share one gate
// across runs: load and save with the head checked, one writer at a time, the clock, and the
// pattern for acting on the outside world at most once (specs/level-4/keeper/SPEC.md).
// The file is the same in every language: {"log": [...], "head": "..."}. A log whose file names a
// limit goes on in a new file once it holds that many records: see rolled.go.
package keeper

import (
	"bytes"
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"io/fs"
	"maps"
	"math"
	"os"
	"os/exec"
	"path/filepath"
	"reflect"
	"runtime"
	"slices"
	"sort"
	"strconv"
	"strings"
	"sync"
	"syscall"
	"time"
	"unicode/utf8"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/validtext"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/signature"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-2/record"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
)

// What a log may hold.
// (6 Dec 2026: until this day Python wrote NaN, Infinity and whole numbers beyond 2^53 - 1 into the
// log, which TypeScript and Go then could not read, and TypeScript and Go wrote data nested deeper
// than Python can read. One such request made the log unreadable for the other keepers. Now the
// three refuse the same values, with the same words, before anything is written.)
const (
	maxWhole     = 1<<53 - 1 // the largest whole number every language reads back as it was written
	maxDepth     = 100       // how deep lists and objects may be nested in what a caller hands over
	maxSlipBytes = 1024 * 1024
	notFinite    = "a number that is NaN or infinite cannot be kept in a log"
	tooBig       = "a whole number beyond 9007199254740991 (2^53 - 1) cannot be kept in a log: write it as text"
	tooDeep      = "data nested more than 100 levels deep cannot be kept in a log"
	tooLarge     = "a slip larger than 1 MB is not taken"
	notText      = "text that is not valid Unicode cannot be kept in a log"
	linkDepth    = maxDepth + 10 // a stored record wraps the caller's data in a few levels of its own
)

// unkept says why v cannot be kept in a log, or "" when it can. Only numbers and nesting are
// judged here; what is not plain data at all is refused by the bricks below, as before.
func unkept(v any, room int) string {
	float := func(x float64) string {
		if math.IsNaN(x) || math.IsInf(x, 0) {
			return notFinite
		}
		if math.Abs(x) > maxWhole { // a number that large has no fraction
			return tooBig
		}
		return ""
	}
	whole := func(beyond bool) string {
		if beyond {
			return tooBig
		}
		return ""
	}
	switch x := v.(type) {
	case float64:
		return float(x)
	case float32:
		return float(float64(x))
	case int:
		return whole(int64(x) > maxWhole || int64(x) < -maxWhole)
	case int64:
		return whole(x > maxWhole || x < -maxWhole)
	case uint:
		return whole(uint64(x) > maxWhole)
	case uint64:
		return whole(x > maxWhole)
	case []any:
		if room <= 0 {
			return tooDeep
		}
		for _, item := range x {
			if reason := unkept(item, room-1); reason != "" {
				return reason
			}
		}
	case map[string]any:
		if room <= 0 {
			return tooDeep
		}
		for _, item := range x {
			if reason := unkept(item, room-1); reason != "" {
				return reason
			}
		}
	}
	return ""
}

func keep(v any) error {
	if reason := unkept(v, maxDepth); reason != "" {
		return errors.New("keeper: " + reason)
	}
	return nil
}

// Plain gives plain data as a reader of the file will find it: what JSON writes of it, read
// again. A nil []any or a nil map[string]any is null, and a float32 is the number JSON writes for
// it. A value no log may hold, or that is not plain data, is refused. Everything that is sealed
// goes through here first. Text that is not valid UTF-8 is left as it is, for the record brick to
// refuse: JSON would change it without a word.
// (24 Dec 2026: the seal was made over the value as handed in and the file held what JSON wrote. A
// tool that gave back a nil slice was answered as done, and the log never checked out again: every
// later call on it was refused.)
func Plain(v any) (any, error) {
	if err := keep(v); err != nil {
		return nil, err
	}
	if _, err := hash.Hash(v); err != nil {
		return nil, err
	}
	if !validtext.ValidValue(v) {
		return v, nil
	}
	data, err := json.Marshal(v)
	if err != nil {
		return nil, err
	}
	var back any
	return back, json.Unmarshal(data, &back)
}

const notReadBack = "a nil list, a nil map or a float32 such as 0.1 cannot be kept in a log as it is: hand it through keeper.Plain first"

// readsBack says whether a value is, to its seal, what the file will give back.
func readsBack(v any) bool {
	switch x := v.(type) {
	case float32: // 0.5 comes back as it was, 0.1 as another number
		data, err := json.Marshal(x)
		back, bad := strconv.ParseFloat(string(data), 64)
		return err == nil && bad == nil && back == float64(x)
	case []any:
		if x == nil {
			return false
		}
		for _, item := range x {
			if !readsBack(item) {
				return false
			}
		}
	case map[string]any:
		if x == nil {
			return false
		}
		for _, item := range x {
			if !readsBack(item) {
				return false
			}
		}
	}
	return true
}

func keepLinks(links []chain.Link) error {
	for _, l := range links {
		if reason := unkept(l.Entry, linkDepth-1); reason != "" {
			return errors.New("keeper: " + reason)
		}
		if !readsBack(l.Entry) {
			return errors.New("keeper: " + notReadBack)
		}
	}
	return nil
}

// lockedError says the lock was the trouble, not the log and not what was asked: the caller may
// try again (see recordOutcome).
type lockedError struct{ msg string }

func (e *lockedError) Error() string { return e.msg }

func isLocked(err error) bool {
	var le *lockedError
	return errors.As(err, &le)
}

// inPlaceError says a save was made and is not known to be on disk: the file is in place, a reader
// sees it, and a power cut may still take it back.
type inPlaceError struct{ msg string }

func (e *inPlaceError) Error() string { return e.msg }

func isInPlace(err error) bool {
	var ie *inPlaceError
	return errors.As(err, &ie)
}

// These stand between the keeper and the system, so that a test can watch what is put on disk and
// can move the clock itself.
var (
	syncFile   = func(f *os.File) error { return f.Sync() }
	linkFile   = os.Link
	renameFile = os.Rename
	clock      = time.Now
	sleep      = time.Sleep
)

// RealPath is the file a log path stands for. (6 Dec 2026: a log path that was a symbolic link was
// replaced by a regular file at the first save, and the file it pointed to was left behind with
// the old log. Now the link is followed once, here, and the real file is the one locked and written.)
func RealPath(path string) string {
	if fi, err := os.Lstat(path); err == nil && fi.Mode()&os.ModeSymlink != 0 {
		if r, err := filepath.EvalSymlinks(path); err == nil {
			return r
		}
	}
	return path
}

// namespace is the pid namespace of this process, where the system says it (Linux), else "". Two
// containers that share a folder can have the same host name and the same pids; this tells them apart.
func namespace() string {
	ns, err := os.Readlink("/proc/self/ns/pid")
	if err != nil {
		return ""
	}
	return ns
}

// tag is eight characters that stand for this host and pid namespace in the name of a writer's
// own file, the same in the three languages: the first 8 hex of SHA-256 of host, a newline, namespace.
func tag() string {
	host, _ := os.Hostname()
	sum := sha256.Sum256([]byte(host + "\n" + namespace()))
	return hex.EncodeToString(sum[:])[:8]
}

func randomHex(bytes int) string {
	b := make([]byte, bytes)
	if _, err := rand.Read(b); err != nil {
		return fmt.Sprintf("%0*x", 2*bytes, uint64(time.Now().UnixNano()))[:2*bytes]
	}
	return hex.EncodeToString(b)
}

// own is the name of a file of this writer's own: <prefix><pid>.<8 hex>.<tag of host and namespace>.
// (6 Dec 2026: the name was <prefix><pid>.<8 hex>, and the sweep judged it by the pid alone, so it
// deleted the temporary file of a live writer on another machine whose pid was not in use here.
// With the tag, a file is swept only by a keeper on the host and namespace that made it. The 8 hex
// were taken from the clock, and two writers in one program could get the same.)
func own(prefix string) string {
	return fmt.Sprintf("%s%d.%s.%s", prefix, os.Getpid(), randomHex(4), tag())
}

// syncDir asks the system to put a rename on disk. (6 Dec 2026: only the file was synced, so after
// a power cut the new name could be missing.)
// (8 Dec 2026: every failure was dropped, so a save whose folder could not be put on disk returned
// as done. Now a failure is returned, and nothing is done only where the system cannot sync a
// folder at all, which is exactly: on Windows, the folder cannot be opened, or its sync is
// refused, with a permission error; on any system, the sync itself answers EINVAL, EBADF, ENOTSUP
// or EOPNOTSUPP. See specs/level-neg2/STORAGE.md.)
func syncDir(dir string) error {
	if dir == "" {
		dir = "."
	}
	windows := runtime.GOOS == "windows"
	d, err := os.Open(dir)
	if err != nil {
		if windows && errors.Is(err, fs.ErrPermission) {
			return nil
		}
		return err
	}
	defer d.Close()
	err = syncFile(d)
	if err == nil || errors.Is(err, syscall.EINVAL) || errors.Is(err, syscall.EBADF) || errors.Is(err, syscall.ENOTSUP) ||
		errors.Is(err, syscall.EOPNOTSUPP) || (windows && errors.Is(err, fs.ErrPermission)) {
		return nil
	}
	return err
}

// settle syncs the folder after what was put into it; when that fails, it says that what is in
// place and not known to survive.
func settle(what, dir string) error {
	if err := syncDir(dir); err != nil {
		return &inPlaceError{fmt.Sprintf("keeper: %s is in place, but its folder could not be synced (%v): it is not known to survive a power cut", what, err)}
	}
	return nil
}

type stored struct {
	Log   []storedLink `json:"log"`
	Head  *string      `json:"head"`
	Limit *int         `json:"limit,omitempty"`
}

// storedGoesOn is a file that goes on from an older one: the same links under another name.
type storedGoesOn struct {
	GoesOn []storedLink `json:"goes_on"`
	Head   *string      `json:"head"`
	Limit  *int         `json:"limit,omitempty"`
}

// storedRolled is one whose carry record is of the form keepers wrote until 26 Dec 2026.
type storedRolled struct {
	Rolled []storedLink `json:"rolled"`
	Head   *string      `json:"head"`
	Limit  *int         `json:"limit,omitempty"`
}

type storedLink struct {
	Entry any    `json:"entry"`
	Prev  string `json:"prev"`
	Seal  string `json:"seal"`
}

func writeTo(file string, log []chain.Link, mode *os.FileMode, limit *int) error {
	links := make([]storedLink, len(log))
	for i, l := range log {
		links[i] = storedLink{l.Entry, l.Prev, l.Seal}
	}
	head := chain.Head(log)
	// A file that goes on from an older one keeps its records under another name than "log": a keeper
	// from before 7 Dec 2026 finds no "log" in it and refuses the file ("cannot read a log from
	// ..."), where it would otherwise have taken the carry record for a bad record and refused
	// good slips for it. (26 Dec 2026) And that name tells the form of the carry record, for a keeper
	// that knows only the second.
	var out any = stored{links, &head, limit}
	switch nameFor(gate.Carried(log)) {
	case "goes_on":
		out = storedGoesOn{links, &head, limit}
	case "rolled":
		out = storedRolled{links, &head, limit}
	}
	data, err := json.MarshalIndent(out, "", " ")
	if err != nil {
		return err
	}
	return writeFile(file, append(data, '\n'), mode)
}

func writeFile(file string, data []byte, mode *os.FileMode) error {
	f, err := os.OpenFile(file, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0o644) // a new file, never through a link
	if err != nil {
		return err
	}
	if _, err = f.Write(data); err == nil && mode != nil {
		err = f.Chmod(*mode)
	}
	if err == nil {
		err = syncFile(f)
	}
	if cerr := f.Close(); err == nil {
		err = cerr
	}
	return err
}

// write saves the log at path. With a lock and its token, the save is given up when the lock is no
// longer this writer's own. The file names a limit only when one is given.
func write(path string, log []chain.Link, lock, token string, limit *int) error {
	// Until 29 Nov 2026 the save went through a fixed <log>.tmp, opened for writing, so a link put at that name by someone who could write to the log's folder had a file of the keeper's owner overwritten. Now a new file of this writer's own, created exclusively; one left by a writer that died is swept.
	// (6 Dec 2026: three things were wrong here. The new file had mode 0644, so a log its owner
	// had made 0600 was widened at the next save. The folder was not synced after the rename. And
	// a writer whose lock had been cleared or deleted while it was alive still renamed its file
	// over the log, over what the writer after it had saved: now it reads the lock again first,
	// and gives up when the lock is not its own.)
	tmp := own(path + ".tmp.")
	var mode *os.FileMode
	if st, err := os.Stat(path); err == nil {
		m := st.Mode().Perm()
		mode = &m
	}
	err := writeTo(tmp, log, mode, limit)
	if err == nil {
		err = stillLocked(path, lock, token)
	}
	if err == nil {
		err = renameFile(tmp, path) // the file is the old log or the new one, never half of each
	}
	if err != nil {
		os.Remove(tmp)
		if isLocked(err) {
			return err
		}
		return fmt.Errorf("keeper: cannot save %s: %v", path, err)
	}
	// (8 Dec 2026) From here the new log is at the name. A folder sync that fails is an error: the
	// caller is told the save is in place and not known to survive.
	return settle("the save of "+path, filepath.Dir(path))
}

// create puts an empty log at path only if nothing is there; true when this call made it. The
// log appears whole or not at all, and a log that exists is never replaced, however many
// programs start at the same moment. Until 25 Nov 2026 Init checked and then wrote, through the
// file the writers use: programs starting together could fail, or replace a log that held records.
func create(path string, limit []int) (bool, error) {
	named, err := limitOf(limit)
	if err != nil {
		return false, err
	}
	mine := own(path + ".new.")
	defer os.Remove(mine)
	if err := writeTo(mine, chain.Empty(), nil, named); err != nil {
		return false, fmt.Errorf("keeper: cannot create a log at %s: %v", path, err)
	}
	if err := os.Link(mine, path); err != nil { // fails when path exists; never replaces it
		if errors.Is(err, os.ErrExist) {
			return false, nil
		}
		return false, fmt.Errorf("keeper: cannot create a log at %s: %v", path, err)
	}
	return true, settle("the new log "+path, filepath.Dir(path))
}

// Init creates an empty log. Refused when the file exists: a log is never started over.
// With a limit, the log goes on in a new file once a file holds that many records.
func Init(path string, limit ...int) error {
	made, err := create(path, limit)
	if err == nil && !made {
		err = fmt.Errorf("keeper: %s exists; a log is never started over (OpenLog goes on with it)", path)
	}
	return err
}

// OpenLog makes sure there is a log at path: it creates an empty one if nothing is there, and
// otherwise checks that what is there is a log. Safe from any number of programs at once.
// The first result is true when this call created it. The limit is given to a log this call
// creates and to no other.
func OpenLog(path string, limit ...int) (bool, error) {
	made, err := create(path, limit)
	if err != nil {
		return made, err
	}
	_, _, err = readFile(path)
	return made, err
}

// Load reads the log and checks it against its recorded head. A log that holds a value no keeper
// writes (see maxWhole, maxDepth) is refused with the reason.
// (6 Dec 2026: two things were wrong. The names "log", "head", "entry", "prev" and "seal" were
// matched whatever their case, so a file with "LOG" and "HEAD" was read as a log here and refused
// by the other two keepers. And a log holding a number Python wrote and Go cannot read was called
// cut, "the log was cut or its head changed", which it was not.)
//
// (7 Dec 2026) A log may be in several files. Load gives a log that is whole in one file, as it
// always did, and refuses a file that goes on from an older one: a program that takes what it is
// handed for the whole history would misread it. LoadRolled gives that one file, its carry record
// first; Parts gives every file.
func Load(path string) ([]chain.Link, error) {
	log, _, err := readFile(path)
	if err == nil && gate.Carried(log) != nil {
		return nil, fmt.Errorf("keeper: %s goes on from an older file (it starts with a carry record), and Load reads a log that is whole in one file: read every file with Parts, or this one with LoadRolled", path)
	}
	return log, err
}

// halfPair says whether a JSON text holds one half of a surrogate pair (\ud800) without the other.
func halfPair(data []byte) bool {
	half := func(at int, low uint64) bool {
		if at+6 > len(data) || data[at] != '\\' || data[at+1] != 'u' {
			return false
		}
		n, err := strconv.ParseUint(string(data[at+2:at+6]), 16, 16)
		return err == nil && n&0xFC00 == low
	}
	for i := 0; i < len(data); i++ {
		next := bytes.IndexByte(data[i:], '\\')
		if next < 0 {
			return false
		}
		i += next
		if half(i, 0xDC00) || half(i, 0xD800) && !half(i+6, 0xDC00) {
			return true
		}
		if half(i, 0xD800) {
			i += 6
		}
		i++ // the letter after the backslash, which may be a backslash
	}
	return false
}

// readFile reads one file of a log and checks it against its recorded head: the links, and the
// limit it names or nil. The first file of a log is {"log": [...], "head"}; a file that goes on
// from an older one is {"goes_on": [...], "head"} and starts with a carry record; {"rolled": [...],
// "head"} is what keepers wrote until 26 Dec 2026. Each may name a "limit".
func readFile(path string) ([]chain.Link, *int, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, nil, fmt.Errorf("keeper: cannot read a log from %s", path)
	}
	log, _, limit, err := linksOf(path, data, nil)
	return log, limit, err
}

// opens says whether the next sign of the text is this one, and takes it.
func opens(dec *json.Decoder, want json.Delim) bool {
	tok, err := dec.Token()
	got, isDelim := tok.(json.Delim)
	return err == nil && isDelim && got == want
}

// nextName takes the name that comes next in an object.
func nextName(dec *json.Decoder) (string, bool) {
	tok, err := dec.Token()
	s, isText := tok.(string)
	return s, err == nil && isText
}

// nextLink reads the next link of a file. first: it is the first of the file, and written is its record
// as it stands in the file, for the numbers of a carry record. torn: half of a pair of \u escapes stands
// somewhere in the file, so each record is looked through for it. isGiven: the link is given, the carry
// record the caller worked out. false when it is not a link.
func nextLink(dec *json.Decoder, first, torn bool, given *chain.Link) (l chain.Link, written json.RawMessage, isGiven, ok bool) {
	if !opens(dec, '{') {
		return l, nil, false, false
	}
	for dec.More() {
		key, isName := nextName(dec)
		if !isName {
			return l, nil, false, false
		}
		var skipped json.RawMessage
		into := any(&skipped)
		switch key {
		case "entry":
			l.Entry = nil
			into = &l.Entry
		case "prev":
			l.Prev = "" // a name said twice counts as it stands last, also when that is null
			into = &l.Prev
		case "seal":
			l.Seal = ""
			into = &l.Seal
		}
		asWritten := key == "entry" && (first || torn)
		if asWritten {
			into = &skipped
		}
		if dec.Decode(into) != nil {
			return l, nil, false, false
		}
		if !asWritten {
			continue
		}
		if halfPair(skipped) {
			return l, nil, false, false
		}
		if first {
			written, isGiven = skipped, given != nil && saysCarry(skipped, given.Entry)
		}
		if first && isGiven {
			l.Entry = given.Entry
		} else if json.Unmarshal(skipped, &l.Entry) != nil {
			return l, nil, false, false
		}
	}
	isGiven = isGiven && l.Prev == given.Prev && l.Seal == given.Seal
	return l, written, isGiven, opens(dec, '}')
}

// linksOf is readFile, of the bytes that were read from path. gives is the carry record the file before
// this one gives, worked out by the caller, in the second form (true) or the third (false), or nil. A
// file that starts with that very record has it as its first link, and it is not looked through again:
// isGiven says so.
func linksOf(path string, data []byte, gives func(second bool) *chain.Link) (log []chain.Link, isGiven bool, limit *int, err error) {
	fail := func(err error) ([]chain.Link, bool, *int, error) { return nil, false, nil, err }
	bad := fmt.Errorf("keeper: cannot read a log from %s", path)
	// (24 Dec 2026) Bytes that are not text are not JSON text. Go's reader puts U+FFFD in their place, as
	// it does for half of a pair of \u escapes, so a file the other keepers refuse was read as a whole
	// log. Half of a pair counts in a record only: beside the records it is a remark, here as there.
	if !utf8.Valid(data) {
		return fail(bad)
	}
	torn := halfPair(data)
	// The file is read name by name, so that only the exact names count; what the names hold is
	// decoded as before.
	dec := json.NewDecoder(bytes.NewReader(data))
	var head *string
	var first json.RawMessage // the first record as it is written, for the numbers of a carry record
	names := map[string]bool{}
	if !opens(dec, '{') {
		return fail(bad)
	}
	for dec.More() {
		key, ok := nextName(dec)
		if !ok {
			return fail(bad)
		}
		switch key {
		case "log", "rolled", "goes_on":
			names[key] = true
			if !opens(dec, '[') {
				return fail(bad)
			}
			log, isGiven = []chain.Link{}, false
			for dec.More() {
				var given *chain.Link
				if len(log) == 0 && key != "log" && gives != nil {
					given = gives(key == "rolled")
				}
				l, written, itIs, ok := nextLink(dec, len(log) == 0, torn, given)
				if !ok {
					return fail(bad)
				}
				if len(log) == 0 {
					first, isGiven = written, itIs
				}
				if itIs {
					// looked through by saysCarry
				} else if reason := unkept(l.Entry, linkDepth-1); reason != "" {
					return fail(fmt.Errorf("keeper: %s: record %d: %s", path, len(log), reason))
				}
				log = append(log, l)
			}
			if !opens(dec, ']') {
				return fail(bad)
			}
		case "head":
			head = nil
			if dec.Decode(&head) != nil {
				return fail(bad)
			}
		case "limit":
			var raw json.RawMessage
			if dec.Decode(&raw) != nil {
				return fail(bad)
			}
			if limit = nil; string(raw) != "null" {
				n, err := strconv.ParseInt(string(raw), 10, 64) // a whole number as written: 4, not 4.0 and not "4"
				if err != nil || !limitOK(int(n)) {
					return fail(bad)
				}
				named := int(n)
				limit = &named
			}
		default:
			var skipped json.RawMessage
			if dec.Decode(&skipped) != nil {
				return fail(bad)
			}
		}
	}
	if !opens(dec, '}') || log == nil || head == nil || len(names) != 1 {
		return fail(bad)
	}
	if _, err := dec.Token(); err != io.EOF { // something stands after the log
		return fail(bad)
	}
	if chain.Head(log) != *head {
		return fail(fmt.Errorf("keeper: %s: the log was cut or its head changed", path))
	}
	before := gate.Carried(log)
	if names["rolled"] && before != nil && firstForm(before) {
		// (7 Dec 2026) The carry record gained two fields the day it was made. A log rolled over by
		// the form of that morning was never in a release: it is refused, by name.
		return fail(fmt.Errorf("keeper: %s %s", path, FirstForm))
	}
	if !names[nameFor(before)] || (before != nil && !isGiven && !carryOK(before, first)) {
		return fail(fmt.Errorf("keeper: %s does not hold a log", path))
	}
	return log, isGiven, limit, nil
}

// Save writes a whole log to path, as one file, with its head. The file names a limit only when
// one is given.
func Save(path string, log []chain.Link, limit ...int) error {
	if err := keepLinks(log); err != nil {
		return err
	}
	named, err := limitOf(limit)
	if err != nil {
		return err
	}
	return write(RealPath(path), log, "", "", named)
}

// Wait is how long Update waits for another writer before giving up.
var Wait = 5 * time.Second

// OutcomeWait is how long Act keeps trying to save the outcome of an effect that has run, while
// another writer holds the lock.
var OutcomeWait = 60 * time.Second

// Owner is who holds a lock. Alive is true or false for a process on this machine, and nil for a
// lock taken on another machine, or in another pid namespace (another container), or where this
// system cannot tell.
type Owner struct {
	Pid   int
	Host  string
	At    string
	Alive *bool
	// ns is the pid namespace the lock was taken in, token is the holder's own word for this one
	// taking of it (6 Dec 2026, see take), and start says when the holder was started (startedAt).
	ns, start, token string
}

// startedAt says when the process with this pid was started, in the system's own count (field 22 of
// /proc/<pid>/stat, clock ticks since the machine started: no change of the clock moves it), or ""
// where the system does not say it. Two processes that had one pid, one after the other, differ in
// it. /proc is asked only when it shows this process under its own pid: a /proc of another pid
// namespace shows somebody else at that number.
func startedAt(pid int) string {
	if self, err := os.Readlink("/proc/self"); err != nil || self != strconv.Itoa(os.Getpid()) {
		return ""
	}
	data, err := os.ReadFile(fmt.Sprintf("/proc/%d/stat", pid))
	if err != nil {
		return ""
	}
	fields := strings.Fields(string(data[bytes.LastIndexByte(data, ')')+1:]))
	if len(fields) < 20 {
		return ""
	}
	return fields[19]
}

func stateOf(file string) string {
	data, err := os.ReadFile(file)
	if err != nil {
		return ""
	}
	s := string(data)
	i := strings.LastIndex(s, ")")
	if i < 0 {
		return ""
	}
	if fields := strings.Fields(s[i+1:]); len(fields) > 0 {
		return fields[0]
	}
	return ""
}

// psState is the state letter `ps` gives a process, for a system without /proc (a Mac): "Z" for a
// zombie, "" when it cannot be asked.
func psState(pid int) string {
	ctx, stop := context.WithTimeout(context.Background(), 5*time.Second)
	defer stop()
	out, _ := exec.CommandContext(ctx, "/bin/ps", "-o", "stat=", "-p", strconv.Itoa(pid)).Output()
	if s := strings.TrimSpace(string(out)); s != "" {
		return s[:1]
	}
	return ""
}

// zombie says whether a process has ended but its parent has not collected it yet: it answers a
// signal, but runs nothing and holds nothing. Until 29 Nov 2026 its lock counted as held by a live
// writer, and every other writer waited for ever. Read from /proc on Linux; on a system without it
// `ps` is asked, unless ask is false (24 Dec 2026: there it was never known, so on a Mac the others
// still waited for ever).
// (6 Dec 2026: only the state of the first thread was read. A live process whose first thread has
// ended shows Z there while its other threads run, so a live writer's lock was cleared. Now a
// process is a zombie only when none of its threads is alive.)
func zombie(pid int, ask bool) bool {
	threads, _ := os.ReadDir(fmt.Sprintf("/proc/%d/task", pid))
	seen := false
	for _, t := range threads {
		if s := stateOf(fmt.Sprintf("/proc/%d/task/%s/stat", pid, t.Name())); s != "" {
			if s != "Z" && s != "X" {
				return false
			}
			seen = true
		}
	}
	if seen {
		return true
	}
	state := stateOf(fmt.Sprintf("/proc/%d/stat", pid))
	if _, err := os.Stat("/proc/self/stat"); state == "" && ask && err != nil {
		state = psState(pid)
	}
	return state == "Z"
}

// LockOwner says who holds the lock of the log at path, or nil when there is no lock or it does not say.
func LockOwner(path string) *Owner { return ownerOf(RealPath(path) + ".lock") }

// take creates file holding who takes it ({pid, host, at, ns, start, token}), only if it is not there;
// the token when this call made it, else "". The owner is written to a file of this writer's own
// and linked into place, so the file appears with its owner in it or not at all (the same words
// the Python and TypeScript keepers write and read). Until 29 Nov 2026 the lock was made empty
// and the owner written after: a writer killed in between left a lock that said nobody. A writer
// killed between the link and the removal of its own file leaves `<file>.<pid>.<hex>.<tag>`;
// ClearDeadLock removes it.
// (6 Dec 2026: the owner was {pid, host, at}. Two containers that share a folder, with the same
// host name, each took the other's live lock for a dead one, because the pid was not running
// where they looked; and nothing told a writer that the lock at the name was no longer its own.
// Now the record also holds the pid namespace, ns, and a random token of this holder.
// 24 Dec 2026: and start, when this process was started: see startedAt.)
func take(file string) (string, error) {
	mine, token := own(file+"."), randomHex(16)
	host, _ := os.Hostname()
	owner, _ := json.Marshal(map[string]any{"pid": os.Getpid(), "host": host, "at": time.Now().UTC().Format("2006-01-02T15:04:05Z"), "ns": namespace(), "start": startedAt(os.Getpid()), "token": token})
	f, err := os.OpenFile(mine, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0o600)
	if err != nil {
		return "", err
	}
	_, err = f.Write(owner)
	if cerr := f.Close(); err == nil {
		err = cerr
	}
	defer os.Remove(mine)
	if err != nil {
		return "", err
	}
	if err := os.Link(mine, file); err != nil { // fails when file is there; never replaces it
		if errors.Is(err, os.ErrExist) {
			return "", nil
		}
		return "", err
	}
	return token, nil
}

func tokenOf(file string) string {
	if o := seenOf(file); o != nil {
		return o.token
	}
	return ""
}

// release removes a lock, a clearer's file or a marker, only when it is still this holder's own.
func release(file, token string) {
	if token != "" && tokenOf(file) == token {
		os.Remove(file)
	}
}

func pidAlive(pid int, ask bool) bool {
	p, err := os.FindProcess(pid)
	if err == nil {
		err = p.Signal(syscall.Signal(0))
	}
	if err != nil && !errors.Is(err, syscall.EPERM) {
		return false
	}
	return !zombie(pid, ask)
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
	marker := runningFile(RealPath(path), id)
	owner := ownerOf(marker)
	if owner == nil {
		return &no
	}
	if owner.Alive != nil && !*owner.Alive {
		os.Remove(marker)
	}
	return owner.Alive
}

// sweep removes what killed writers left of their own files (`<log>.lock.<pid>.<hex>.<tag>`, and
// the same under .lock.clearing, .running.<id>, .tmp and .new), when the tag says they were made
// on this host and pid namespace and that process is gone. A live writer's own file, and a file
// made somewhere else, is left alone. (6 Dec 2026: see own. A file named in the old way, without
// the tag, says nothing of where it was made and is left alone too; it is never read and can be
// deleted by hand. Files left by a killed Init, `<log>.new.*`, were not swept. And a stray file
// `<log>.running.<x>` whose name had no further part made this function, and so ClearDeadLock,
// panic: it looked at the first of the parts before it had counted them.)
func sweep(path string) {
	dir, base := filepath.Split(path)
	if dir == "" {
		dir = "."
	}
	entries, err := os.ReadDir(dir)
	if err != nil {
		return
	}
	mine := tag()
	for _, e := range entries {
		for _, prefix := range []string{base + ".lock.", base + ".lock.clearing.", base + ".running.", base + ".tmp.", base + ".new."} {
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
				rest = rest[1:] // <log>.running.<id>.<pid>.<hex>.<tag>: a marker's own file
			}
			if len(rest) != 3 || len(rest[1]) != 8 || rest[2] != mine || strings.Trim(rest[0], "0123456789") != "" {
				continue
			}
			if pid, err := strconv.Atoi(rest[0]); err == nil && !pidAlive(pid, true) {
				os.Remove(filepath.Join(dir, e.Name()))
			}
		}
	}
}

// seenOf reads what an owner file says, or nil when it does not say.
func seenOf(file string) *Owner {
	data, err := os.ReadFile(file)
	var o struct {
		Pid   *int    `json:"pid"`
		Host  *string `json:"host"`
		At    any     `json:"at"`
		Ns    any     `json:"ns"`
		Start any     `json:"start"`
		Token any     `json:"token"`
	}
	if err != nil || json.Unmarshal(data, &o) != nil || o.Pid == nil || *o.Pid <= 0 || o.Host == nil {
		return nil
	}
	owner := &Owner{Pid: *o.Pid, Host: *o.Host}
	owner.At, _ = o.At.(string)
	owner.ns, _ = o.Ns.(string)
	owner.start, _ = o.Start.(string)
	owner.token, _ = o.Token.(string)
	return owner
}

// ownerOf is seenOf, and whether that process is alive: true or false when it is on this host and
// in this pid namespace, nil when it is somewhere this process cannot look. An owner record with
// no namespace (written by a keeper older than 6 Dec 2026, or on a system that has none) is judged
// by host name and pid, as before.
// (24 Dec 2026) A pid is used again: a container that is started again has the same host name, the
// same process 1 and mostly the same namespace number, and after a reboot any program can have the
// pid. The dead holder then counted as alive for as long as the other one ran. So the process must
// also have been started when the record says, where both can be read.
func ownerOf(file string) *Owner { return ownerAsking(file, true) }

// ownerAsking is ownerOf; ask: see zombie.
func ownerAsking(file string, ask bool) *Owner {
	owner := seenOf(file)
	if owner == nil {
		return nil
	}
	host, _ := os.Hostname()
	if mine := namespace(); host == owner.Host && (owner.ns == "" || mine == "" || owner.ns == mine) {
		alive := pidAlive(owner.Pid, ask)
		if alive && owner.start != "" {
			now := startedAt(owner.Pid)
			alive = now == "" || now == owner.start
		}
		owner.Alive = &alive
	}
	return owner
}

// steal removes file, only if it is still the one that was judged. It is renamed to a name of
// this process's own first, which one process at most can do, and looked at again there; another
// one found in its place is put back. True when the judged file was removed.
// (6 Dec 2026: a dead clearer's file, and the dead lock itself, were removed by name after they
// were read. Two clearers could both read the dead clearer's file, and the second then removed
// the file the first had just made in its place: both went on, and the second removed the lock of
// a writer that had started after the first had cleared the dead one.)
func steal(file string, judged *Owner) bool {
	mine := own(file + ".")
	if os.Rename(file, mine) != nil {
		return false
	}
	got := seenOf(mine)
	same := got != nil && got.Pid == judged.Pid && got.Host == judged.Host && got.At == judged.At && got.ns == judged.ns && got.token == judged.token
	if !same {
		_ = os.Link(mine, file) // put it back, unless another one stands there by now
	}
	os.Remove(mine)
	return same
}

// ClearDeadLock removes the lock of the log at path, only when it says it was taken by a process
// on this machine that is no longer running. True when a lock was removed. Any other lock is left
// alone: one that does not say who took it, one taken on another machine or in another pid
// namespace, one whose process is running.
func ClearDeadLock(path string) bool {
	path = RealPath(path)
	lock, clearing := path+".lock", path+".lock.clearing"
	sweep(path)
	token, err := take(clearing) // one clearer at a time
	if err != nil {
		return false
	}
	if token == "" { // a clearer that was killed left its file: remove exactly that file and take its place
		mate := ownerOf(clearing)
		if mate == nil || mate.Alive == nil || *mate.Alive || !steal(clearing, mate) {
			return false
		}
		if token, err = take(clearing); token == "" || err != nil {
			return false
		}
	}
	defer release(clearing, token) // (6 Dec 2026: removed whatever clearer's file was there)
	owner := ownerOf(lock)
	if owner == nil || owner.Alive == nil || *owner.Alive {
		return false
	}
	return steal(lock, owner)
}

// Update loads, changes and saves, with one writer at a time. Nothing is saved when change fails.
// A log in several files is refused, and a log in one file is never rolled over, however long it
// is: see UpdateWith.
func Update(path string, change func([]chain.Link) ([]chain.Link, error)) ([]chain.Link, error) {
	return updateWithin(path, change, Wait, nil, false)
}

// UpdateWith is Update for a caller that knows a log may be in several files (7 Dec 2026), and
// says so by giving the rules: change may then be handed the newest file alone, which starts with
// a carry record, and when that file has reached its limit, a new file that holds the carry record
// alone. The log rolls over only when change adds a record to it.
func UpdateWith(path string, rules gate.Rules, change func([]chain.Link) ([]chain.Link, error)) ([]chain.Link, error) {
	return updateWithin(path, change, Wait, rules, true)
}

// lockOf takes the lock of the log at path, waiting up to wait: the lock file and this holder's token.
func lockOf(path string, wait time.Duration) (string, string, error) {
	lock, deadline := path+".lock", clock().Add(wait)
	for {
		token, err := take(lock)
		if token != "" {
			return lock, token, nil
		}
		// Only a lock that exists is worth waiting for. A missing folder, or one that may not
		// be written, will not get better by waiting.
		if err != nil {
			return "", "", fmt.Errorf("keeper: cannot take the lock for %s: %v", path, err)
		}
		late := !clock().Before(deadline)
		// starting `ps` at every try would slow a busy log: once, at the end
		if owner := ownerAsking(lock, late); owner != nil && owner.Alive != nil && !*owner.Alive {
			return "", "", &lockedError{fmt.Sprintf("keeper: %s is locked by another writer, process %d on this machine, which is no longer running; call ClearDeadLock or delete %s", path, owner.Pid, lock)}
		}
		if late {
			return "", "", &lockedError{fmt.Sprintf("keeper: %s is locked by another writer; if none is running, delete %s", path, lock)}
		}
		sleep(50 * time.Millisecond)
	}
}

func updateWithin(path string, change func([]chain.Link) ([]chain.Link, error), wait time.Duration, rules gate.Rules, several bool) ([]chain.Link, error) {
	path = RealPath(path)
	lock, token, err := lockOf(path, wait)
	if err != nil {
		return nil, err
	}
	defer release(lock, token) // (6 Dec 2026: the release removed whatever lock file was there, also another writer's)
	old, limit, err := readFile(path)
	if err != nil {
		return nil, err
	}
	if !several && gate.Carried(old) != nil {
		return nil, fmt.Errorf("keeper: %s goes on from an older file (it starts with a carry record), and Update without the rules reads a log that is whole in one file", path)
	}
	full := DefaultLimit
	if limit != nil {
		full = *limit
	}
	if several && full > 0 && len(old) >= full {
		// The file is full. The change is tried on the file that would go on from it. Only when
		// it adds a record is anything rolled: first the old file gets its name and that name is
		// put on disk, then the new file takes the name of the log in one rename.
		fresh, err := carry(rules, old, ForTests.Second != nil && ForTests.Second(old))
		if err != nil {
			return nil, err
		}
		log, err := change(fresh)
		if err != nil {
			return nil, err
		}
		if len(log) < 1 || !reflect.DeepEqual(log[0], fresh[0]) {
			return nil, errors.New("keeper: a change may only add records to a log that goes on in a new file")
		}
		if len(log) > 1 {
			if err := keepLinks(log); err != nil {
				return nil, err
			}
			if err := stillLocked(path, lock, token); err != nil {
				return nil, err
			}
			if err := keepOld(path, whole(gate.Carried(fresh)["file"]), old); err != nil {
				return nil, err
			}
			if err := write(path, log, lock, token, limit); err != nil {
				return nil, err
			}
			return log, nil
		}
		// nothing was added: nothing rolls, and the file is saved as every update saves it
		if err := write(path, old, lock, token, limit); err != nil {
			return nil, err
		}
		return old, nil
	}
	had := len(old)
	log, err := change(old)
	if err != nil {
		return nil, err
	}
	if len(log) > had { // what this change adds; what was there was checked by readFile
		if err := keepLinks(log[had:]); err != nil {
			return nil, err
		}
	}
	if err := write(path, log, lock, token, limit); err != nil {
		return nil, err
	}
	return log, nil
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

// Requests lists every request of the stored log, oldest first. For a log in several files every
// file is read. It tells where they stand now: one whose approval has run out waits again (27 Dec 2026).
func Requests(path string, rules gate.Rules) ([]gate.RequestInfo, error) {
	files, err := Parts(path)
	if err != nil {
		return nil, err
	}
	today := Now(files[len(files)-1])
	if len(files) == 1 {
		return gate.RequestsAt(rules, files[0], today)
	}
	out, at := []gate.RequestInfo{}, map[string]int{}
	for n, log := range files {
		when := ""
		if n == len(files)-1 {
			when = today
		}
		rows, err := gate.RequestsAt(rules, log, when)
		if err != nil {
			return nil, err
		}
		for _, q := range rows { // a request carried on is told again by each file, as it stood at that file's end
			if i, told := at[q.ID]; told {
				out[i] = q
			} else {
				at[q.ID] = len(out)
				out = append(out, q)
			}
		}
	}
	return out, nil
}

// Pending lists the requests that still need something: an approval, to be run, or a person to
// resolve them. For a log in several files only the newest is read: every open request is in it.
// It tells where they stand now, or at the time at.
func Pending(path string, rules gate.Rules, at ...string) ([]gate.RequestInfo, error) {
	log, _, err := readFile(path)
	var all []gate.RequestInfo
	if err == nil {
		all, err = gate.RequestsAt(rules, log, Now(log, at...))
	}
	out := []gate.RequestInfo{}
	for _, q := range all {
		if q.Status == gate.Waiting || q.Status == gate.Allowed || q.Status == gate.Started {
			out = append(out, q)
		}
	}
	return out, err
}

// findIn is findWhere, for a caller that needs no more of a request that finished in an older file than
// what refuses it by name.
func findIn(rules gate.Rules, log []chain.Link, prefix string, past *Past, at ...string) (gate.RequestInfo, error) {
	q, _, err := findWhere(rules, log, prefix, past, at...)
	return q, err
}

// findWhere is the one request of the log whose id starts with prefix; log is its newest file. A request
// that finished in an older file is found in a carry record (past) by its id, its rule and how it ended,
// and is given with those and nothing else (who, what, when and data are empty), and with the detail of
// that record: enough to refuse it by name. Without past (nil) only this file is looked in.
func findWhere(rules gate.Rules, log []chain.Link, prefix string, past *Past, at ...string) (gate.RequestInfo, map[string]any, error) {
	all, err := gate.RequestsAt(rules, log, Now(log, at...))
	if err != nil {
		return gate.RequestInfo{}, nil, err
	}
	hits := []gate.RequestInfo{}
	for _, q := range all {
		if len(prefix) >= 6 && strings.HasPrefix(q.ID, prefix) {
			hits = append(hits, q)
		}
	}
	var by map[string]any
	if len(prefix) >= 6 && past != nil && !(len(hits) > 0 && len(prefix) == 64) { // a whole id is one request's
		older, err := past.StartsWith(log, prefix)
		if err != nil {
			return gate.RequestInfo{}, nil, err
		}
		for _, e := range older {
			hits, by = append(hits, gate.RequestInfo{ID: e.ID, Rule: e.Rule, Status: e.How, Approvals: []string{}}), gate.Carried([]chain.Link{e.By})
		}
	}
	if len(hits) != 1 {
		n := "no"
		if len(hits) > 1 {
			n = "more than one"
		}
		return gate.RequestInfo{}, nil, fmt.Errorf("keeper: %s request starts with %q (give at least 6 characters)", n, prefix)
	}
	return hits[0], by, nil
}

// judges is the log whose gate is asked for a change of this request: log, the newest file, when that
// holds it; for one that finished in an older file, the carry record that names it, as a log of its own.
// The gate refuses every change of a finished request, and there it knows it and says why in the words it
// has for it in a log that is whole in one file.
func judges(log []chain.Link, id string, past *Past) ([]chain.Link, error) {
	for _, l := range log {
		if l.Seal == id {
			return log, nil
		}
	}
	rows, _ := gate.Carried(log)["open"].([]any)
	for _, item := range rows {
		if row, _ := item.(map[string]any); row["id"] == id {
			return log, nil
		}
	}
	older, err := past.StartsWith(log, id)
	if err != nil || len(older) == 0 {
		return log, err
	}
	return []chain.Link{older[0].By}, nil
}

// Find returns the one request whose id starts with prefix (at least 6 characters). For a request
// that finished in an older file of the log, that file is found and read.
func Find(path string, rules gate.Rules, prefix string, at ...string) (gate.RequestInfo, error) {
	log, _, err := readFile(path)
	if err != nil {
		return gate.RequestInfo{}, err
	}
	path = RealPath(path)
	q, named, err := findWhere(rules, log, prefix, NewPast(path), at...)
	if err != nil || named == nil {
		return q, err
	}
	// A carry record of the third form names what ended in the very file before it; one of the second,
	// what ended there or in any file before that. Each file must be the one the file after it names
	// (26 Dec 2026: a file cut before the end of a request told that it was still waiting).
	last := whole(named["file"])
	stamp, _ := named["from"].(string)
	if gate.NamesAll(named) {
		last = 1
	}
	for number := whole(named["file"]); number >= last; number-- {
		part, err := OlderFile(path, number, stamp, LoadRolled)
		if err != nil {
			return gate.RequestInfo{}, err
		}
		rows, err := gate.Requests(rules, part)
		if err != nil {
			return gate.RequestInfo{}, err
		}
		for _, row := range rows {
			if row.ID == q.ID {
				return row, nil
			}
		}
		stamp, _ = gate.Carried(part)["from"].(string)
	}
	return gate.RequestInfo{}, fmt.Errorf("keeper: the older files of %s do not hold the request %s its carry record names", path, q.ID[:12])
}

// Verdict is the result of an audit.
type Verdict struct {
	Ok     bool
	At     int
	Reason string
}

// Audit checks the head, every link, every rule and every signature again. For a log in several
// files: every file, oldest first, each as a log of its own; that each ends at the stamp the next
// one names; and that each carry record is exactly the one the file before it gives, computed
// again here. At is then the position in the file the reason names.
func Audit(path string, rules gate.Rules) Verdict {
	if allCheckOut(RealPath(path), rules, true) != "" {
		return Verdict{true, -1, ""}
	}
	verdict, _ := audited(path, rules)
	return verdict
}

// checkedFiles are the older files that checked out while this process ran, for its next action: see
// allCheckOut.
var checkedFiles = struct {
	sync.Mutex
	seals map[fileKey]fileSeals
}{seals: map[fileKey]fileSeals{}}

type fileKey struct{ rules, data [sha256.Size]byte }

// fileSeals are the seal of the carry record a file starts with ("" for the first file), whether that
// is of the second form, and the seals of the carry records it gives, by their form ("" for one that was
// not worked out).
type fileSeals struct {
	starts string
	second bool
	gives  [2]string
}

// formAt is the place of a form of the carry record: the third, which keepers write, and the second.
func formAt(second bool) int {
	if second {
		return 1
	}
	return 0
}

// olderPart is an older file in the hand of allCheckOut: read this time (log), or known by its bytes.
type olderPart struct {
	rules gate.Rules
	file  string
	data  []byte
	key   fileKey
	log   []chain.Link   // nil when the file is known and was not read
	known bool           // log starts with a carry record worked out here, not one read from the file
	given [2]*chain.Link // the carry records it gives, by their form, when they were worked out here
	seals fileSeals
}

// read reads the file. before is the file before it, when that is in hand.
func (p *olderPart) read(before *olderPart) (err error) {
	var gives func(bool) *chain.Link
	if before != nil {
		gives = before.give
	}
	if p.log, p.known, _, err = linksOf(p.file, p.data, gives); err == nil {
		p.seals.starts, p.seals.second = carrySeal(p.log), gate.NamesAll(gate.Carried(p.log))
	}
	return err
}

// give is the carry record the next file must start with, worked out; nil when this file was not read,
// or gives none. The gate has judged every record of the file by then, so the file is known from here on.
func (p *olderPart) give(second bool) *chain.Link {
	at := formAt(second)
	if p.given[at] == nil && p.log != nil {
		entry, err := handedOn(p.rules, p.log, p.known, second)
		if err != nil {
			return nil
		}
		next, err := chain.Append(chain.Empty(), entry)
		if err != nil {
			return nil
		}
		p.given[at], p.seals.gives[at] = &next[0], next[0].Seal
		checkedFiles.Lock()
		if len(checkedFiles.seals) >= 1<<16 {
			checkedFiles.seals = map[fileKey]fileSeals{}
		}
		checkedFiles.seals[p.key] = p.seals
		checkedFiles.Unlock()
		noteBefore(p.log)
	}
	return p.given[at]
}

// seal is the seal of the carry record of this form the file gives; "" when it gives none.
func (p *olderPart) seal(second bool) string {
	at := formAt(second)
	if p.seals.gives[at] == "" {
		if p.log == nil && p.read(nil) != nil { // known, but the file after it was of the other form when it was checked
			return ""
		}
		p.give(second)
	}
	return p.seals.gives[at]
}

// copyRules gives rules that share nothing with the ones it is handed.
func copyRules(rules gate.Rules) gate.Rules {
	own := maps.Clone(rules)
	for name, r := range own {
		r.Approvers, r.Checkers = slices.Clone(r.Approvers), slices.Clone(r.Checkers)
		r.Keys, r.Askers = maps.Clone(r.Keys), maps.Clone(r.Askers)
		own[name] = r
	}
	return own
}

// allCheckOut gives, for a log in several files that checks out, every file of it, the seal of the
// carry record the newest starts with; "" for every other log: audited then says what is wrong, if
// anything is.
//
// From the oldest file on, with a file and the one before it in hand. A file checks out when the gate
// accepts it from its own carry record; the log does when each file starts with the carry record the file
// before it gives, by its seal: that covers its number, its last stamp and all it hands on.
//
// Each carry record is worked out here, from the file before, and sealed once. The file that follows must start with
// that very record: it is compared with it (linksOf), and what is read after that is the one worked out,
// not the one in the file. (25 Dec 2026, evening: each was sealed twice and looked through six times
// more; the first action on a log of 20 000 calls took 15 seconds.)
//
// What a file gives depends on the rules and on its bytes alone, and on the form the next file has.
// checkedFiles holds, by the first two, the seals of the carry record each file that checked out starts
// with and, by the form, of the one it gives. So a file is
// read every time, and checked again only when one of the two is another. anew: every file is checked
// again, for Audit, which believes nothing. The files are judged by a copy of the rules, the one the key
// is made of: another goroutine may change the caller's meanwhile. (25 Dec 2026: every action checked
// every file again, 17 seconds on a log of 20 000 calls.)
func allCheckOut(path string, rules gate.Rules, anew bool) string {
	if _, err := os.Lstat(path + ".1"); err != nil {
		return ""
	}
	rules = copyRules(rules)
	log, _, err := readFile(path)
	if err != nil || !gate.Audit(rules, log).Ok || gate.Carried(log) == nil {
		return ""
	}
	law := sha256.Sum256([]byte(fmt.Sprintf("%#v", rules)))
	var before *olderPart // the file before
	for number := 1; number <= whole(gate.Carried(log)["file"]); number++ {
		file := fmt.Sprintf("%s.%d", path, number)
		data, err := os.ReadFile(file)
		if err != nil {
			return ""
		}
		part := &olderPart{rules: rules, file: file, data: data, key: fileKey{law, sha256.Sum256(data)}}
		checkedFiles.Lock()
		seals, known := checkedFiles.seals[part.key]
		checkedFiles.Unlock()
		if known && !anew {
			part.seals = seals
		} else if part.read(before) != nil {
			return ""
		}
		if before == nil && part.seals.starts != "" || before != nil && (part.seals.starts == "" || part.seals.starts != before.seal(part.seals.second)) {
			return ""
		}
		before = part
	}
	if before == nil || carrySeal(log) != before.seal(gate.NamesAll(gate.Carried(log))) {
		return ""
	}
	return carrySeal(log)
}

// audited gives what Audit says, and the newest file it read (nil when the files could not be read).
func audited(path string, rules gate.Rules) (Verdict, []chain.Link) {
	files, err := Parts(path)
	if err != nil {
		return Verdict{false, 0, err.Error()}, nil
	}
	newest := files[len(files)-1]
	if len(files) == 1 {
		c := gate.Audit(rules, newest)
		return Verdict{c.Ok, c.At, c.Reason}, newest
	}
	real := RealPath(path)
	for i, log := range files {
		c := gate.Audit(rules, log)
		if c.Ok && i > 0 {
			if fault := carryFault(rules, files[i-1], log); fault != "" {
				c = record.Check{Ok: false, At: 0, Reason: fault}
			}
		}
		if !c.Ok {
			name := real
			if i+1 < len(files) {
				name = fmt.Sprintf("%s.%d", real, i+1)
			}
			return Verdict{false, c.At, fmt.Sprintf("%s (in %s)", c.Reason, name)}, newest
		}
	}
	return Verdict{true, -1, ""}, newest
}

// carrySeal is the seal of the carry record this file starts with; "" for a log that is whole in one file.
func carrySeal(log []chain.Link) string {
	if gate.Carried(log) == nil {
		return ""
	}
	return log[0].Seal
}

// wholeLog checks the whole log before anything is run, as Audit does. (25 Dec 2026, the owner's
// decision. Until then Act believed the carry record, so whoever could write the file could put a
// request there that nobody asked for, as allowed, and Act ran it.)
//
// It reads every file, so it is called before the lock is taken: other writers wait for a start,
// not for the reading. What it gives is called inside the change, with the log as it is under the
// lock. The gate judges every record of that file there, so all that is left is that its carry
// record is still the one checked. When another writer has rolled the log over since, the whole
// log is checked again, under the lock. A log in one file has no carry record and costs nothing.
// An older file this process has checked before is read and compared, not checked again.
func wholeLog(path string, rules gate.Rules) (func([]chain.Link) error, error) {
	check := func() (string, error) {
		if seal := allCheckOut(path, rules, false); seal != "" {
			return seal, nil
		}
		verdict, newest := audited(path, rules)
		if !verdict.Ok {
			return "", fmt.Errorf("keeper: the log does not check out, and nothing was run: %s", strings.TrimPrefix(verdict.Reason, "keeper: "))
		}
		return carrySeal(newest), nil
	}
	checked := ""
	if _, err := os.Lstat(path + ".1"); err == nil {
		if checked, err = check(); err != nil {
			return nil, err
		}
	}
	return func(log []chain.Link) error {
		before := gate.Carried(log)
		if before == nil || carrySeal(log) == checked {
			return nil
		}
		// When this start rolls the log over, the new file was just made from the full one, which is
		// still at the name of the log: that is the one to look at.
		full, _, err := readFile(path)
		if err != nil {
			return err
		}
		seal := carrySeal(log)
		if chain.Head(full) == before["from"] {
			seal = carrySeal(full)
		}
		if seal == "" || seal == checked {
			return nil
		}
		if again, err := check(); err != nil {
			return err
		} else if again != seal {
			return errors.New("keeper: the log was changed while it was checked, and nothing was run")
		}
		return nil
	}, nil
}

// Request records a request and returns its id. Under a rule that lists askers the request must
// be signed by its asker: see RequestSigned.
func Request(path string, rules gate.Rules, who, what, rule string, data any, at ...string) (string, error) {
	return RequestSigned(path, rules, who, what, rule, data, "", at...)
}

// SignRequest is the asker's signature of a request about to be added to this log, as the list
// gate.Request takes: empty without a key (secret ""). It is made for this place, the head of the
// log as it is now, so it is called inside the lock, with the when the record gets (13 Dec 2026).
// rules: the rules the request is asked under; where its rule is stamped, the stamp is signed too.
func SignRequest(log []chain.Link, who, what, rule, when string, data any, secret string, rules ...gate.Rules) ([]string, error) {
	if secret == "" {
		return nil, nil
	}
	var stamp any
	if len(rules) > 0 {
		if s := gate.StampFor(rules[0], rule); s != "" {
			stamp = s
		}
	}
	sig, err := signature.Sign(gate.RequestMessage(chain.Head(log), who, what, rule, when, data, stamp), secret)
	if err != nil {
		return nil, errors.New("keeper: that is not a signing key")
	}
	return []string{sig}, nil
}

// RequestSigned is Request with the asker's secret key: the request is signed by its asker, which
// a rule that lists askers demands. The signature is made inside the lock, over the head of the
// log at that moment. An empty secret means no key, as in Answer.
func RequestSigned(path string, rules gate.Rules, who, what, rule string, data any, secret string, at ...string) (string, error) {
	data, err := Plain(data)
	if err != nil {
		return chain.Head(nil), err
	}
	log, err := UpdateWith(path, rules, func(log []chain.Link) ([]chain.Link, error) {
		when := Now(log, at...)
		sig, err := SignRequest(log, who, what, rule, when, data, secret, rules)
		if err != nil {
			return nil, err
		}
		return gate.Request(rules, log, who, what, rule, when, data, sig...)
	})
	return chain.Head(log), err
}

// Answer approves or denies (kind "approve" or "deny"). With a secret key the answer is signed.
func Answer(path string, rules gate.Rules, kind, prefix, who, secret string, at ...string) (gate.RequestInfo, error) {
	return answer(path, rules, kind, prefix, who, secret, "", at...)
}

// ApproveUntil is Answer("approve") with an end: until is the last time at which the approval is
// good, such as 2026-11-22T10:00:00Z. After it the request waits again.
func ApproveUntil(path string, rules gate.Rules, prefix, who, secret, until string, at ...string) (gate.RequestInfo, error) {
	if !record.IsWhen(until) {
		return gate.RequestInfo{}, errors.New("keeper: an approval has an end that is a time such as 2026-11-22T10:00:00Z")
	}
	return answer(path, rules, "approve", prefix, who, secret, until, at...)
}

func answer(path string, rules gate.Rules, kind, prefix, who, secret, until string, at ...string) (gate.RequestInfo, error) {
	if kind != "approve" && kind != "deny" {
		return gate.RequestInfo{}, errors.New(`keeper: an answer is "approve" or "deny"`)
	}
	past, id := NewPast(path), ""
	log, err := UpdateWith(path, rules, func(log []chain.Link) ([]chain.Link, error) {
		q, err := findIn(rules, log, prefix, past, at...)
		if err != nil {
			return nil, err
		}
		id = q.ID
		when, word, sig := Now(log, at...), "approval", []string{}
		if until != "" && until < when {
			return nil, fmt.Errorf("keeper: that approval would have ended already: it is %s", when)
		}
		if kind == "deny" {
			word = "denial"
		}
		if secret != "" {
			s, err := signature.Sign(gate.ApprovalMessage(word, q.ID, who, when, until), secret)
			if err != nil {
				return nil, errors.New("keeper: that is not a signing key")
			}
			sig = []string{s}
		}
		if log, err = judges(log, q.ID, past); err != nil {
			return nil, err
		}
		if until != "" {
			return gate.ApproveUntil(rules, log, who, q.ID, when, until, sig...)
		}
		if kind == "approve" {
			return gate.Approve(rules, log, who, q.ID, when, sig...)
		}
		return gate.Deny(rules, log, who, q.ID, when, sig...)
	})
	if err != nil {
		return gate.RequestInfo{}, err
	}
	return findIn(rules, log, id, nil, at...)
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
	if evidence, err = Plain(evidence); err != nil {
		return gate.RequestInfo{}, err
	}
	past := NewPast(path)
	log, err := UpdateWith(path, rules, func(log []chain.Link) ([]chain.Link, error) {
		when, sig := Now(log, at...), []string{}
		if secret != "" {
			s, err := signature.Sign(gate.CheckMessage(q.ID, who, when, passed, evidence), secret)
			if err != nil {
				return nil, errors.New("keeper: that is not a signing key")
			}
			sig = []string{s}
		}
		log, err := judges(log, q.ID, past)
		if err != nil {
			return nil, err
		}
		return gate.Checked(rules, log, who, q.ID, when, passed, evidence, sig...)
	})
	if err != nil {
		return gate.RequestInfo{}, err
	}
	return findIn(rules, log, q.ID, nil, at...)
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

// Act carries out an allowed request, at most once. The whole log is checked first, every file of
// it, as Audit does; when it does not check out nothing is run and nothing is written. "start" is saved to the file before effect
// runs; effect gets the request and returns the result, or an error to report a failure. A
// request found started, with no outcome, is not run: a person has to find out what happened and
// call Resolve.
func Act(path string, rules gate.Rules, prefix string, effect func(gate.RequestInfo) (any, error), at ...string) (Outcome, error) {
	return ActWith(path, rules, prefix, effect, Tries{}, at...)
}

// recordOutcome saves the outcome of an effect that has run. (6 Dec 2026: one wait of 5 seconds
// for the lock, and when another writer held it longer the request stayed started with this
// process alive, against "only a death leaves a request started". Now the save is tried again for
// OutcomeWait, and when it still fails the error says so in plain words.)
func recordOutcome(path string, rules gate.Rules, change func([]chain.Link) ([]chain.Link, error)) error {
	deadline := clock().Add(OutcomeWait)
	for {
		wait := deadline.Sub(clock())
		if wait > Wait {
			wait = Wait
		}
		if wait < 0 {
			wait = 0
		}
		_, err := updateWithin(path, change, wait, rules, true)
		if err == nil {
			return nil
		}
		if isLocked(err) && clock().Before(deadline) {
			sleep(50 * time.Millisecond)
			continue
		}
		if isInPlace(err) { // (8 Dec 2026) the outcome is in the log
			return &inPlaceError{"keeper: the effect ran and its outcome is in the log; " + strings.TrimPrefix(err.Error(), "keeper: ")}
		}
		return fmt.Errorf("keeper: the effect ran and its outcome is not recorded: %s. The request stays started: resolve it", strings.TrimPrefix(err.Error(), "keeper: "))
	}
}

// cut gives the first bytes of a text, at most this many, and never part of a character. (24 Dec 2026:
// the reason of a failure was cut at byte 300. In the middle of an accented letter that left text
// no record takes, so the effect had failed and its request stayed started, as if the process had died.)
func cut(text string, most int) string {
	if len(text) <= most {
		return text
	}
	for most > 0 && !utf8.RuneStart(text[most]) {
		most--
	}
	return text[:most]
}

// ActWith is Act with several tries: when the effect fails it is tried again, up to
// tries.Attempts times, inside the one "start". A process that dies during the tries leaves the
// request started, and it is not tried again.
// When the outcome cannot be saved because another writer holds the lock, ActWith keeps trying for
// OutcomeWait. If it still cannot be saved, it returns an error that says the effect ran and its
// outcome is not recorded, and the request stays started: resolve it.
func ActWith(path string, rules gate.Rules, prefix string, effect func(gate.RequestInfo) (any, error), tries Tries, at ...string) (Outcome, error) {
	path = RealPath(path)
	var q gate.RequestInfo
	// The marker says, while the effect runs, which process is carrying it out (see Running). It is
	// made inside the update, before "start" is saved, so nobody can see the request started with no
	// marker. Until 29 Nov 2026 it was made after: in between, another program saw a started request
	// that no live process was running, and Stuck called a person.
	marker, marked := "", ""
	stillWhole, err := wholeLog(path, rules)
	if err != nil {
		return Outcome{}, err
	}
	past := NewPast(path)
	_, err = UpdateWith(path, rules, func(log []chain.Link) ([]chain.Link, error) {
		found, err := findIn(rules, log, prefix, past, at...)
		if err != nil {
			return nil, err
		}
		if found.Status == gate.Started {
			return nil, errors.New("keeper: that request was started and its outcome was never recorded; it will not be run again: resolve it")
		}
		if found.Status != gate.Allowed {
			return nil, fmt.Errorf("keeper: that request is %s, not allowed", found.Status)
		}
		if err := stillWhole(log); err != nil {
			return nil, err
		}
		q = found
		if marked == "" {
			marker = runningFile(path, found.ID)
			marked, _ = take(marker)
		}
		return gate.Start(rules, log, found.ID, Now(log, at...))
	})
	if marked != "" {
		defer release(marker, marked)
	}
	if isInPlace(err) {
		// (8 Dec 2026) "start" is in the log and not known to be on disk: the effect must not run,
		// or a power cut could let it run a second time.
		return Outcome{}, &inPlaceError{err.Error() + ". The effect was not run and the request stays started: resolve it"}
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
		// fmt.Sprint and not Error(): of an error that is a nil pointer it gives "<nil>", where
		// Error() panics here, outside the effect.
		reason := cut(validtext.Repaired(fmt.Sprint(failure)), 300)
		if made > 1 {
			reason = fmt.Sprintf("%s (after %d attempts)", cut(reason, 270), made)
		}
		err = recordOutcome(path, rules, func(log []chain.Link) ([]chain.Link, error) {
			return gate.Fail(rules, log, q.ID, Now(log, at...), reason)
		})
		return Outcome{Ok: false, Reason: reason, Attempts: reported}, err
	}
	// The effect ran. If what it gave cannot be written to the log, the log still says done, with
	// a note in place of the result: "started" is kept for a process that died.
	// (6 Dec 2026: the same for a result no log may hold, a NaN or a number too large: see unkept.
	// 24 Dec 2026: and for text that is not valid UTF-8, what a program printed in Latin-1, say.)
	recorded := result
	if _, bad := hash.Hash(result); bad != nil {
		recorded = map[string]any{"result_not_recorded": fmt.Sprintf("a %T is not plain data", result)}
	} else if reason := unkept(result, maxDepth); reason != "" {
		recorded = map[string]any{"result_not_recorded": reason}
	} else if !validtext.ValidValue(result) {
		recorded = map[string]any{"result_not_recorded": notText}
	} else if asRead, bad := Plain(result); bad == nil {
		recorded = asRead
	}
	err = recordOutcome(path, rules, func(log []chain.Link) ([]chain.Link, error) {
		return gate.Finish(rules, log, q.ID, Now(log, at...), recorded)
	})
	return Outcome{Ok: true, Result: result, Attempts: reported}, err
}

// Resolve lets a person record how a started request ended, after checking the outside world.
// Pass found for "done", or a non-empty failed for "failed": exactly one of the two.
func Resolve(path string, rules gate.Rules, prefix, who string, found any, failed string, at ...string) (gate.RequestInfo, error) {
	if (found == nil) == (failed == "") {
		return gate.RequestInfo{}, errors.New("keeper: say how it ended: done (what you found) or failed (why)")
	}
	if failed == "" {
		var err error
		if found, err = Plain(found); err != nil {
			return gate.RequestInfo{}, err
		}
	}
	past, id := NewPast(path), ""
	log, err := UpdateWith(path, rules, func(log []chain.Link) ([]chain.Link, error) {
		q, err := findIn(rules, log, prefix, past, at...)
		if err != nil {
			return nil, err
		}
		id = q.ID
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
	return findIn(rules, log, id, nil, at...)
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
	if err := keep(data); err != nil {
		return "", err
	}
	asRead, err := Plain(data) // the name is the hash of what the file will hold
	if err != nil {
		return "", errors.New("keeper: the data of a slip must be plain data")
	}
	slip.Data = asRead
	id, err := hash.Hash(slip.value())
	if err != nil {
		return "", errors.New("keeper: the data of a slip must be plain data")
	}
	body, err := json.MarshalIndent(slip.value(), "", " ")
	if err != nil {
		return "", errors.New("keeper: the data of a slip must be plain data")
	}
	if len(body)+1 > maxSlipBytes {
		return "", errors.New("keeper: " + tooLarge)
	}
	target := filepath.Join(inbox, id[:16]+".json")
	err = makeDirs(inbox)
	if err == nil {
		err = writeNew(target, append(body, '\n')) // not through a link (29 Nov 2026)
	}
	if isInPlace(err) {
		return "", err
	}
	if err != nil {
		return "", fmt.Errorf("keeper: cannot write a slip into %s: %v", inbox, err)
	}
	return id, nil
}

// makeDirs makes dir, and the folders above it that are missing. (8 Dec 2026: a new inbox was not
// put on disk: the folder above it was not synced, so a power cut could take a first slip together
// with its inbox. Now the folder above each folder made here is synced, under the rule of syncDir,
// before anything is written into the new one.)
func makeDirs(dir string) error {
	var made []string
	for at := dir; at != ""; {
		if _, err := os.Lstat(at); err == nil {
			break
		}
		made = append(made, at)
		above := filepath.Dir(at)
		if above == at {
			break
		}
		at = above
	}
	if err := os.MkdirAll(dir, 0o755); err != nil {
		return err
	}
	for i := len(made) - 1; i >= 0; i-- {
		if err := settle("the new folder "+made[i], filepath.Dir(made[i])); err != nil {
			return err
		}
	}
	return nil
}

// Slips lists the slips waiting in the inbox, in name order.
// (6 Dec 2026: a slip holding a whole number beyond 2^53 - 1, or nested deeper than Python reads,
// was taken in, and the log was then unreadable for another keeper; Python took in NaN. A slip of
// any size was read and taken. Now the three refuse the same slips with the same words.)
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
		st, err := os.Lstat(file)
		if err != nil {
			continue // another keeper took it meanwhile
		}
		if st.Size() > maxSlipBytes {
			out = append(out, SlipFile{File: file, Problem: tooLarge})
			continue
		}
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
		if reason := unkept(v["data"], maxDepth); reason != "" {
			out = append(out, SlipFile{File: file, Problem: reason})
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

// IngestReport says what Ingest did with each slip. Skipped lists the slips that had to be left
// where they are (the note of a refusal could not be written, or the slip is in the log and the
// folder of the log could not be synced), with the reason.
type IngestReport struct {
	Taken   []Taken
	Refused []Refusal
	Known   int
	Skipped []Refusal
}

// Taken pairs a slip with the request it became.
type Taken struct{ Slip, ID string }

// Refusal names the file a refused slip was renamed to, and why.
type Refusal struct{ File, Reason string }

// hasSlip says whether the log whose newest file is log holds the request Ingest made of this slip: a request whose data
// is {slip, asked_at, payload} and which, put back together as a slip, has this very id.
// (6 Dec 2026: any request whose data said {"slip": <id>} counted, so whoever could file a request
// could make somebody else's slip vanish as "known" before it was ever taken.)
// (7 Dec 2026) In a file that goes on from an older one, the carry records say which slips the
// older files took: by id for a request that is finished (past), and in the open request itself.
func hasSlip(log []chain.Link, id string, past *Past) (bool, error) {
	if before := gate.Carried(log); before != nil {
		rows, _ := before["open"].([]any)
		for _, item := range rows {
			row, _ := item.(map[string]any)
			if data, _ := row["data"].(map[string]any); data["slip"] == id && slipMade(row["who"], row["what"], row["rule"], row["data"]) == id {
				return true, nil
			}
		}
	}
	for _, l := range log {
		e, _ := l.Entry.(map[string]any)
		d, _ := e["detail"].(map[string]any)
		data, _ := d["data"].(map[string]any)
		if d["kind"] != "request" || data["slip"] != id {
			continue
		}
		if slipMade(e["who"], e["what"], e["rule"], d["data"]) == id {
			return true, nil
		}
	}
	return past.took(log, id)
}

// Ingest takes every slip in the inbox into the log, one request each, and removes its file.
// Only the keeper of the log calls this, so the log has one writer however many parties ask. The
// request's data is {slip, asked_at, payload}. A slip already in the log is not taken twice.
// accept may return a reason to refuse a slip (pass nil to accept all; an empty text takes the
// slip); a refused slip is renamed <name>.refused.json with the reason inside.
func Ingest(path string, rules gate.Rules, inbox string, accept func(Slip) string, at ...string) (IngestReport, error) {
	report, past := IngestReport{}, NewPast(path)
	for _, item := range Slips(inbox) {
		reason := item.Problem
		if reason == "" {
			log, _, err := readFile(path) // the whole log, or the newest file of a log in several
			if err != nil {
				return report, err
			}
			there, err := hasSlip(log, item.ID, past)
			if err != nil {
				return report, err
			}
			if there { // it came round again: drop it quietly, before judging it
				// (7 Dec 2026: "in the log" was taken as "safely stored". After a save whose folder
				// sync failed, the error was returned once; the next Ingest found the slip here and
				// removed it, and nothing had ever synced the folder: a power cut could take the
				// request with its slip already gone. Now the folder of the log is synced after
				// the log was read and before the slip goes; when that fails the slip stays.)
				if err := syncDir(filepath.Dir(RealPath(path))); err != nil {
					report.Skipped = append(report.Skipped, Refusal{item.File, fmt.Sprintf("the slip is in the log, but the folder of the log could not be synced (%v): its request is not known to survive a power cut, so the slip was left in place", err)})
					continue
				}
				report.Known++
				os.Remove(item.File)
				continue
			}
		}
		if reason == "" && accept != nil {
			reason = accept(item.Slip)
		}
		if reason == "" {
			// (6 Dec 2026: two things were wrong here. "Taken" or "known" was decided by comparing
			// the length of the log with a copy read before the lock was taken, so of two keepers on
			// one inbox both could report the same slip as taken, one of them with the id of another
			// request. It is now decided inside the lock, as in Python and TypeScript. And every
			// error but three known sentences was taken as a reason to refuse the slip, so a full
			// disk, or a lock that could not be made, refused a good slip for good. Now only what
			// the gate says of the slip refuses it; anything else leaves the slip where it is and
			// is returned.)
			took, refusal := false, ""
			log, err := UpdateWith(path, rules, func(log []chain.Link) ([]chain.Link, error) {
				took = false
				if there, err := hasSlip(log, item.ID, past); err != nil || there { // asked again inside the lock: another keeper may have taken it in the meantime
					return log, err
				}
				took = true
				data := map[string]any{"slip": item.ID, "asked_at": item.Slip.AskedAt, "payload": item.Slip.Data}
				next, err := gate.Request(rules, log, item.Slip.Who, item.Slip.What, item.Slip.Rule, Now(log, at...), data)
				if err != nil {
					refusal = err.Error() // the gate refuses this slip: that is the slip's reason
				}
				return next, err
			})
			if err == nil {
				if took {
					report.Taken = append(report.Taken, Taken{item.ID, chain.Head(log)})
				} else {
					report.Known++
				}
				os.Remove(item.File)
				continue
			}
			if refusal == "" {
				return report, err
			}
			reason = refusal
		}
		refused := strings.TrimSuffix(item.File, ".json") + ".refused.json"
		var slip any
		if item.Problem == "" {
			slip = item.Slip.value()
		}
		body, _ := json.MarshalIndent(map[string]any{"reason": reason, "slip": slip}, "", " ")
		// Until 29 Nov 2026 the refused note was written through whatever stood at its name: an inbox writer (an agent) who put a link there, to a file of the keeper's owner, had that file overwritten. Now it is written to a new file of its own and renamed into place, which replaces a link instead of following it; and a link in the inbox is not read as a slip.
		// (6 Dec 2026: when the note could not be written, because a folder stood at its name, the
		// error was dropped: the slip was deleted with no note, and reported as refused to a file
		// that did not exist. The slip is now left in place and reported as skipped.)
		if err := writeNew(refused, append(body, '\n')); err != nil {
			trouble := fmt.Sprintf("the note %s could not be written (%v)", refused, err)
			if isInPlace(err) {
				// (8 Dec 2026) The note is written and not known to be on disk: the slip stays as
				// well, so the next Ingest writes the note again.
				trouble = strings.TrimPrefix(err.Error(), "keeper: ")
			}
			report.Skipped = append(report.Skipped, Refusal{item.File, fmt.Sprintf("%s, so the slip was left in place; it is refused because: %s", trouble, reason)})
			continue
		}
		os.Remove(item.File)
		report.Refused = append(report.Refused, Refusal{refused, reason})
	}
	return report, nil
}

// ruleNames are the names a rule is read by.
var ruleNames = []string{"approval", "approvers", "needs", "keys", "check", "checkers", "askers", "stamped", "log"}

// ReadRules reads gate rules from a JSON file:
// {rule: {approval, approvers, needs, keys, check, checkers, askers, stamped, log}}.
// What the gates whose rules are not typed refuse at the request ("rule is not well formed") is
// refused here, when the rules are read: a rule that is not a table, null included; an approval,
// check or stamped that is there and is not true or false, null included; approvers or checkers
// that are not lists of texts, and keys or askers that are not tables of texts (a list is not a
// table, even an empty one; null means none); a rule that names approvers or how many are needed
// and not whether an approval is wanted, or checkers and not whether a check is; a log that is not
// a name, or stands on a rule that is not stamped (null means none); and a name that is one of the
// nine in other letters.
// (25 Dec 2026: Go's reader took null for false, so {"approval": null} and a rule that was null
// asked for no approval; and it takes a name in any letters, so an "Approval": false behind
// "approval": true opened the rule. A count of 2.0 is 2, as in the other languages.)
// A name given twice in one object is refused too: Go's reader takes the last one without a word, so of
// two rules "pay" the first could ask for two people and nobody was asked. (27 Dec 2026)
func ReadRules(path string) (gate.Rules, error) {
	var raw map[string]json.RawMessage
	data, err := os.ReadFile(path)
	if err != nil || json.Unmarshal(data, &raw) != nil {
		return nil, fmt.Errorf("keeper: cannot read rules from %s", path)
	}
	if name, twice := NamesTwice(data); twice {
		return nil, fmt.Errorf("keeper: cannot read rules from %s: it gives a name twice in one object, %q, so two readers can read two rules in it", path, name)
	}
	rules := gate.Rules{}
	for name, text := range raw {
		rule, ok := ruleOf(text)
		if !ok {
			return nil, fmt.Errorf("keeper: cannot read rules from %s: rule %q is not well formed", path, name)
		}
		rules[name] = rule
	}
	return rules, nil
}

// NamesTwice gives the first name that an object in this text, which json.Unmarshal has read, gives twice, if one does.
func NamesTwice(text []byte) (name string, twice bool) {
	return namesTwice(json.NewDecoder(bytes.NewReader(text)))
}

func namesTwice(dec *json.Decoder) (string, bool) {
	tok, _ := dec.Token()
	delim, opens := tok.(json.Delim)
	if !opens {
		return "", false
	}
	names := map[string]bool{}
	for dec.More() {
		if delim == '{' {
			key, err := dec.Token()
			name, _ := key.(string)
			if err != nil || names[name] {
				return name, names[name]
			}
			names[name] = true
		}
		if name, twice := namesTwice(dec); twice {
			return name, true
		}
	}
	dec.Token()
	return "", false
}

func ruleOf(text json.RawMessage) (rule gate.Rule, ok bool) {
	var r map[string]json.RawMessage
	if json.Unmarshal(text, &r) != nil || r == nil {
		return rule, false
	}
	for field := range r {
		for _, known := range ruleNames {
			if field != known && strings.EqualFold(field, known) {
				return rule, false
			}
		}
	}
	given := func(field string) bool { return len(r[field]) > 0 && string(r[field]) != "null" }
	flag := func(field string) (value, ok bool) {
		text, there := r[field]
		return string(text) == "true", !there || string(text) == "true" || string(text) == "false"
	}
	_, saysApproval := r["approval"]
	_, saysCheck := r["check"]
	if !saysApproval && (given("approvers") || given("needs")) || !saysCheck && given("checkers") {
		return rule, false
	}
	var is [9]bool
	rule.Approval, is[0] = flag("approval")
	rule.Check, is[1] = flag("check")
	rule.Stamped, is[2] = flag("stamped")
	rule.Approvers, is[3] = textsOf(r["approvers"])
	rule.Checkers, is[4] = textsOf(r["checkers"])
	rule.Keys, is[5] = tableOf(r["keys"])
	rule.Askers, is[6] = tableOf(r["askers"])
	rule.Needs, is[7] = needsOf(r["needs"])
	rule.Log, is[8] = "", true
	if given("log") {
		// a rule with a name that has no stamp is one the gate would refuse
		is[8] = json.Unmarshal(r["log"], &rule.Log) == nil && rule.Log != "" && gate.StampFor(gate.Rules{"": rule}, "") != ""
	}
	return rule, is == [9]bool{true, true, true, true, true, true, true, true, true}
}

// needsOf reads how many must approve: a whole number, however it is written (2, 2.0), up to the
// largest one every language reads back alike. A number that is not a whole one above 1 means one;
// what is no number is refused, as Go always did (the other languages read it as one).
func needsOf(text json.RawMessage) (int, bool) {
	var n any
	if len(text) > 0 && json.Unmarshal(text, &n) != nil {
		return 1, false
	}
	count, isNumber := n.(float64)
	if !isNumber {
		return 1, n == nil
	}
	if count != math.Trunc(count) || count <= 1 {
		return 1, true
	}
	return int(count), count <= maxWhole
}

// textsOf reads a list of texts, or nothing (absent or null). A null in it is no text: Go's reader
// made it "".
func textsOf(text json.RawMessage) ([]string, bool) {
	var list []*string
	if len(text) > 0 && json.Unmarshal(text, &list) != nil {
		return nil, false
	}
	var texts []string
	for _, x := range list {
		if x == nil {
			return nil, false
		}
		texts = append(texts, *x)
	}
	return texts, true
}

// tableOf reads a table from a name to a text, or nothing (absent or null). Anything else is not a
// table of texts: a list, even an empty one, or a value that is not a text.
func tableOf(text json.RawMessage) (map[string]string, bool) {
	var read map[string]*string
	if len(text) > 0 && json.Unmarshal(text, &read) != nil {
		return nil, false
	}
	if read == nil {
		return nil, true
	}
	table := make(map[string]string, len(read))
	for who, key := range read {
		if key == nil {
			return nil, false
		}
		table[who] = *key
	}
	return table, true
}

// writeNew writes data to target without following what stands at its name: to a new file of its
// own, then renamed into place (see Ingest).
// (6 Dec 2026: when the rename failed, because a folder stood at the name, the new file was left
// behind; and neither the file nor the folder was synced.)
func writeNew(target string, data []byte) error {
	tmp := fmt.Sprintf("%s.%d.%s.tmp", target, os.Getpid(), randomHex(4))
	err := writeFile(tmp, data, nil)
	if err == nil {
		err = os.Rename(tmp, target)
	}
	if err != nil {
		os.Remove(tmp)
		return err
	}
	return settle("the file "+target, filepath.Dir(target))
}
