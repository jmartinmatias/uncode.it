"""The keeper's save against the storage contract of level -2 (specs/level-neg2/STORAGE.md,
proofs/lean/Uncode/LevelNeg2.lean). Added 7 Dec 2026.

A real child process saves to a log and is killed (SIGKILL) while it saves: at each of the four
moments between the steps of a save, and at moments chosen from outside. After each kill the log
must be readable, hold the old content or the new content, and hold every save that had returned.

What this can show and what it cannot: a killed process loses nothing the system already holds, so
these runs try the rename (old or new, never a mix) and the order of the steps, as
storage_crash_old_or_new states them. They do not try a power cut: that synced data is on the
disk is the contract's assumption, not something a test on a running machine can see.
scripts/mixed_writers.py kills writers of three languages on one log and checks the acknowledged
requests at the end; it does not look at the file after each kill, and not between the steps.
"""
import errno
import importlib.util
import os
import random
import signal
import stat
import subprocess
import sys
import time

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("keeper_storage", os.path.join(HERE, "__init__.py"))
k = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(k)
RULES = {"notes": {"approval": False}}

# The child: saves `count` requests named save-<n> from `first` on, says TRY <n> before each and
# ACK <n> after each save has returned. With a moment 0..3 it kills itself during save number
# `die`: 0 before the temporary file is synced, 1 after it (before the rename), 2 after the rename
# (before the folder is synced), 3 after the folder is synced (before the save returns).
CHILD = r"""
import importlib.util, os, signal, stat, sys
spec = importlib.util.spec_from_file_location("keeper_child", sys.argv[1])
k = importlib.util.module_from_spec(spec)
spec.loader.exec_module(k)
log, first, count, die, moment = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])
real, now = os.fsync, [first]

def fsync(fd):
    at = 2 if stat.S_ISDIR(os.fstat(fd).st_mode) else 0
    if now[0] == die and moment == at:
        os.kill(os.getpid(), signal.SIGKILL)
    real(fd)
    if now[0] == die and moment == at + 1:
        os.kill(os.getpid(), signal.SIGKILL)

k.os.fsync = fsync
for n in range(first, first + count):
    now[0] = n
    print("TRY", n, flush=True)
    k.request(log, {"notes": {"approval": False}}, "agent:a", "save-%d" % n, "notes")
    print("ACK", n, flush=True)
"""


def _child(log, first, count, die=-1, moment=-1):
    return subprocess.Popen([sys.executable, "-B", "-c", CHILD, os.path.join(HERE, "__init__.py"), log,
                             str(first), str(count), str(die), str(moment)], stdout=subprocess.PIPE, text=True)


def _said(out):
    tried = [int(line.split()[1]) for line in out.splitlines() if line.startswith("TRY ")]
    acked = [int(line.split()[1]) for line in out.splitlines() if line.startswith("ACK ")]
    return tried, acked


def _bytes(file):
    with open(file, "rb") as fh:
        return fh.read()


def _after_kill(log, held, out, expect=None):
    """Check the log after a kill. `held` is what it held before this child; returns what it holds
    now. expect is "old" or "new" where the moment of the kill decides it."""
    tried, acked = _said(out)
    assert acked == tried[:len(acked)] and len(tried) - len(acked) <= 1
    flying = tried[len(acked):]  # the save that was running, if one was
    before = _bytes(log)
    k.clear_dead_lock(log)  # removes the dead writer's lock, and its temporary file
    assert _bytes(log) == before, "removing a leftover changed the log"
    assert os.listdir(os.path.dirname(log)) == ["log.json"]
    assert k.audit(log, RULES)["ok"]  # readable, and every seal holds: no mix of two saves
    got = [int(q["what"].split("-")[1]) for q in k.requests(log, RULES)]
    old, new = held + acked, held + acked + flying
    assert got in (old, new), "neither the old content nor the new"
    if expect is not None:
        assert got == (old if expect == "old" else new)
    return got


def test_a_writer_killed_between_the_steps_of_a_save_leaves_the_old_log_or_the_new(tmp_path):
    """storage_crash_old_or_new, storage_saved_survives. Before the rename the log is the old one,
    after it the new one; every save that had returned is there; the next writer goes on."""
    log = str(tmp_path / "log.json")
    k.init(log)
    held, rng = [], random.Random(20261207)
    for moment in (0, 1, 2, 3):
        for die in (0, rng.randint(1, 4)):  # the first save of a writer, and a later one
            first = len(held)
            child = _child(log, first, die + 1, first + die, moment)
            out = child.communicate(timeout=60)[0]
            assert child.returncode == -signal.SIGKILL
            assert _said(out) == (list(range(first, first + die + 1)), list(range(first, first + die)))
            held = _after_kill(log, held, out, "old" if moment < 2 else "new")
    k.request(log, RULES, "agent:a", "save-%d" % len(held), "notes")  # and the log goes on
    assert k.audit(log, RULES)["ok"] and len(k.requests(log, RULES)) == len(held) + 1


def test_a_writer_killed_at_a_moment_nobody_chose_leaves_the_old_log_or_the_new(tmp_path):
    """The same, with the kill sent from outside while the writer saves without pause."""
    log = str(tmp_path / "log.json")
    k.init(log)
    held, rng = [], random.Random(20261207)
    for _ in range(12):
        child = _child(log, len(held), 400)
        first = child.stdout.readline()  # it has started its first save
        time.sleep(rng.uniform(0.0, 0.03))
        child.kill()
        out = first + child.communicate(timeout=60)[0]
        assert child.returncode == -signal.SIGKILL
        held = _after_kill(log, held, out)


# ---- a folder sync that fails (8 Dec 2026) ----
# The rule (specs/level-neg2/STORAGE.md, "A folder sync that fails"): a failure of the sync of a
# folder is an error, and the save does not return as done; only a system that cannot sync a
# folder at all (the sync answers EINVAL, EBADF, ENOTSUP or EOPNOTSUPP) is passed in silence.
GATED = {"notes": {"approval": False}, "wire": {"approval": True, "approvers": ["person:ana"]}}
CANNOT = (errno.EINVAL, errno.EBADF, errno.ENOTSUP, errno.EOPNOTSUPP)
FAILS = (errno.EIO, errno.ENOSPC, errno.EDQUOT, errno.EROFS, errno.EACCES)


def _folder_sync_answers(monkeypatch, code, only=None):
    """From now on the sync of a folder answers `code` (only the calls whose number, from 0, is
    in `only`, when given). The sync of a file is the real one."""
    real, calls = os.fsync, []

    def fsync(fd):
        if stat.S_ISDIR(os.fstat(fd).st_mode):
            calls.append(code)
            if only is None or len(calls) - 1 in only:
                raise OSError(code, os.strerror(code))
        return real(fd)

    monkeypatch.setattr(k.os, "fsync", fsync)
    return calls


def _in_place(err):
    return getattr(err.value, "in_place", False) and "is in place" in str(err.value) and "not known to survive" in str(err.value)


@pytest.mark.parametrize("code", FAILS)
def test_a_folder_sync_that_fails_is_an_error_and_the_save_is_in_place(tmp_path, monkeypatch, code):
    log, inbox = str(tmp_path / "log.json"), str(tmp_path / "inbox")
    os.mkdir(inbox)
    k.init(log)
    k.request(log, RULES, "agent:a", "save-0", "notes")
    with monkeypatch.context() as m:
        _folder_sync_answers(m, code)
        with pytest.raises(k.KeeperError) as err:
            k.request(log, RULES, "agent:a", "save-1", "notes")
        assert _in_place(err) and os.strerror(code) in str(err.value)
        # in place: a reader sees the new log, whole; the lock is given back; nothing is left over
        assert [q["what"] for q in k.requests(log, RULES)] == ["save-0", "save-1"] and k.audit(log, RULES)["ok"]
        assert sorted(os.listdir(tmp_path)) == ["inbox", "log.json"]
        with pytest.raises(k.KeeperError) as err:
            k.init(log + ".second")
        assert _in_place(err) and k.load(log + ".second") == ()
        with pytest.raises(k.KeeperError) as err:
            k.submit(inbox, "agent:a", "note", "notes")
        assert _in_place(err) and len(k.slips(inbox)) == 1 and len(os.listdir(inbox)) == 1
    k.request(log, RULES, "agent:a", "save-2", "notes")  # and the log goes on
    assert len(k.requests(log, RULES)) == 3


@pytest.mark.parametrize("code", CANNOT)
def test_a_system_that_cannot_sync_a_folder_is_passed_in_silence(tmp_path, monkeypatch, code):
    log, inbox = str(tmp_path / "log.json"), str(tmp_path / "inbox")
    os.mkdir(inbox)
    calls = _folder_sync_answers(monkeypatch, code)
    k.init(log)
    k.request(log, RULES, "agent:a", "save-0", "notes")
    k.submit(inbox, "agent:a", "note", "notes")
    assert k.ingest(log, RULES, inbox)["taken"] and len(k.requests(log, RULES)) == 2
    assert len(calls) == 4  # the sync was asked for each time, and its answer was passed


def test_a_slip_is_not_removed_when_the_save_that_took_it_is_not_known_to_survive(tmp_path, monkeypatch):
    """The slip's file is what the asker is answered with: it goes only after the save returned."""
    log, inbox = str(tmp_path / "log.json"), str(tmp_path / "inbox")
    k.init(log)
    sid = k.submit(inbox, "agent:a", "note", "notes")
    with monkeypatch.context() as m:
        _folder_sync_answers(m, errno.EIO)
        with pytest.raises(k.KeeperError) as err:
            k.ingest(log, RULES, inbox)
        assert _in_place(err) and [s["id"] for s in k.slips(inbox)] == [sid]
    assert k.ingest(log, RULES, inbox) == {"taken": [], "refused": [], "known": 1}  # it is in the log, once
    assert k.slips(inbox) == [] and len(k.requests(log, RULES)) == 1


def test_a_slip_found_in_the_log_is_removed_only_after_the_folder_of_the_log_was_synced(tmp_path, monkeypatch):
    """Until 7 Dec 2026 the error of a failed folder sync was raised once: the next ingest found the
    slip in the log, counted it as known and removed it, and nothing had ever synced the folder.
    A power cut could then take the request, with the slip, its one other copy, already gone."""
    store, inbox = tmp_path / "store", str(tmp_path / "inbox")
    store.mkdir()
    log = str(store / "log.json")
    k.init(log)
    sid = k.submit(inbox, "agent:a", "note", "notes")
    file = k.slips(inbox)[0]["file"]
    with monkeypatch.context() as m:
        _folder_sync_answers(m, errno.EIO)
        with pytest.raises(k.KeeperError) as err:
            k.ingest(log, RULES, inbox)
        assert _in_place(err)
        for _ in range(2):  # the request is in the log; while its folder cannot be synced the slip stays
            report = k.ingest(log, RULES, inbox)
            assert report["taken"] == [] and report["refused"] == [] and report["known"] == 0
            assert [s["file"] for s in report["skipped"]] == [file] and [s["id"] for s in k.slips(inbox)] == [sid]
            reason = report["skipped"][0]["reason"]
            assert "is in the log" in reason and "could not be synced" in reason and os.strerror(errno.EIO) in reason
            assert "not known to survive a power cut" in reason and "left in place" in reason
    assert len(k.requests(log, RULES)) == 1
    synced, real = [], os.fsync

    def fsync(fd):
        st = os.fstat(fd)
        if stat.S_ISDIR(st.st_mode):
            synced.append(("store" if st.st_ino == store.stat().st_ino else "other", os.path.exists(file)))
        return real(fd)

    with monkeypatch.context() as m:
        m.setattr(k.os, "fsync", fsync)
        assert k.ingest(log, RULES, inbox) == {"taken": [], "refused": [], "known": 1}
    assert synced == [("store", True)]  # the folder of the log, and the slip was still there
    assert k.slips(inbox) == [] and len(k.requests(log, RULES)) == 1
    asked = k.requests(log, RULES)[0]["data"]["asked_at"]
    assert k.submit(inbox, "agent:a", "note", "notes", at=asked) == sid  # it comes round again
    with monkeypatch.context() as m:
        calls = _folder_sync_answers(m, errno.EINVAL)  # a system that cannot sync a folder: silence
        assert k.ingest(log, RULES, inbox) == {"taken": [], "refused": [], "known": 1}
        assert len(calls) == 1
    assert k.slips(inbox) == []


def test_a_refused_slip_stays_when_its_note_is_not_known_to_survive(tmp_path, monkeypatch):
    log, inbox = str(tmp_path / "log.json"), str(tmp_path / "inbox")
    k.init(log)
    k.submit(inbox, "agent:a", "note", "notes")
    with monkeypatch.context() as m:
        _folder_sync_answers(m, errno.EIO)
        report = k.ingest(log, RULES, inbox, accept=lambda slip: "not today")
        assert report["refused"] == [] and len(report["skipped"]) == 1 and len(k.slips(inbox)) == 1
        assert "is in place" in report["skipped"][0]["reason"] and "not today" in report["skipped"][0]["reason"]
    report = k.ingest(log, RULES, inbox, accept=lambda slip: "not today")
    assert len(report["refused"]) == 1 and "skipped" not in report and k.slips(inbox) == []


def test_an_effect_is_not_run_when_its_start_is_not_known_to_survive(tmp_path, monkeypatch):
    """At most once: with "start" not known to be on disk, a power cut could bring "allowed"
    back, and the effect would run a second time."""
    log, ran = str(tmp_path / "log.json"), []
    k.init(log)
    rid = k.request(log, GATED, "agent:a", "pay", "wire")
    k.answer(log, GATED, "approve", rid, "person:ana")
    with monkeypatch.context() as m:
        _folder_sync_answers(m, errno.EIO)
        with pytest.raises(k.KeeperError) as err:
            k.act(log, GATED, rid, lambda q: ran.append(1))
        assert _in_place(err) and "The effect was not run" in str(err.value)
    assert ran == [] and k.find(log, GATED, rid)["status"] == "started"
    assert os.listdir(tmp_path) == ["log.json"]  # the marker of the run is gone
    with pytest.raises(k.KeeperError, match="will not be run again"):
        k.act(log, GATED, rid, lambda q: ran.append(1))
    assert ran == []


def test_an_outcome_that_is_not_known_to_survive_is_said_so(tmp_path, monkeypatch):
    log, ran = str(tmp_path / "log.json"), []
    k.init(log)
    rid = k.request(log, GATED, "agent:a", "pay", "wire")
    k.answer(log, GATED, "approve", rid, "person:ana")
    with monkeypatch.context() as m:
        _folder_sync_answers(m, errno.EIO, only={1})  # the save of "start" holds, the save of the outcome does not
        with pytest.raises(k.KeeperError) as err:
            k.act(log, GATED, rid, lambda q: ran.append(1) or "sent")
        assert _in_place(err) and "the effect ran and its outcome is in the log" in str(err.value)
        assert "not recorded" not in str(err.value)
    assert ran == [1] and k.find(log, GATED, rid)["status"] == "done"


# ---- the key file is written in the four steps (8 Dec 2026) ----
# No check here compares or shows the key: each looks at lengths, modes and names, and hands
# pytest a plain True or False, so a failure prints no key material.
def _key_shape(keyfile):
    """True when the key file holds 64 hex characters and a newline, and nothing else."""
    with open(keyfile, "rb") as fh:
        raw = fh.read()
    return len(raw) == 65 and raw.endswith(b"\n") and all(c in b"0123456789abcdef" for c in raw[:64])


def test_keygen_writes_the_key_to_a_new_file_syncs_it_and_links_it_to_the_name(tmp_path, monkeypatch):
    """Until 8 Dec 2026 the secret went straight into the key file, with no sync."""
    keyfile, seen, real = str(tmp_path / "ana.key"), [], os.fsync

    def fsync(fd):
        st = os.fstat(fd)
        if stat.S_ISDIR(st.st_mode):
            seen.append(("folder", os.path.exists(keyfile), sorted(os.listdir(tmp_path)) == ["ana.key"]))
        else:
            names = os.listdir(tmp_path)
            mine = len(names) == 1 and names[0].startswith("ana.key.new.") and os.stat(tmp_path / names[0]).st_ino == st.st_ino
            seen.append(("file", os.path.exists(keyfile), mine, stat.S_IMODE(st.st_mode) == 0o600, st.st_size == 65))
        return real(fd)

    monkeypatch.setattr(k.os, "fsync", fsync)
    public = k.keygen(keyfile)
    # the file synced was a new one of 0600 holding the whole key, with no key file yet; then the
    # folder, with the key file there and the new file gone
    assert seen == [("file", False, True, True, True), ("folder", True, True)]
    assert len(public) == 64 and _key_shape(keyfile) and stat.S_IMODE(os.stat(keyfile).st_mode) == 0o600
    assert os.stat(keyfile).st_nlink == 1
    same = k.gate._signature.public_key(k.read_key(keyfile)) == public
    assert same


def test_keygen_never_replaces_a_key_file_also_one_that_appears_while_it_writes(tmp_path, monkeypatch):
    keyfile, real = str(tmp_path / "ana.key"), os.link

    def link(src, dst):
        with open(dst, "w") as fh:  # another keygen got there first
            fh.write("theirs\n")
        return real(src, dst)

    with monkeypatch.context() as m:
        m.setattr(k.os, "link", link)
        with pytest.raises(FileExistsError):
            k.keygen(keyfile)
    with open(keyfile) as fh:
        theirs = fh.read() == "theirs\n"
    assert theirs and os.listdir(tmp_path) == ["ana.key"]
    with pytest.raises(k.KeeperError, match="never overwritten"):
        k.keygen(keyfile)
    with open(keyfile) as fh:
        theirs = fh.read() == "theirs\n"
    assert theirs and os.listdir(tmp_path) == ["ana.key"]


def test_keygen_makes_no_key_when_the_folder_sync_fails(tmp_path, monkeypatch):
    keyfile = str(tmp_path / "ana.key")
    with monkeypatch.context() as m:
        _folder_sync_answers(m, errno.EIO)
        with pytest.raises(k.KeeperError, match="cannot make a key at .*could not be synced .*the key file was removed"):
            k.keygen(keyfile)
        assert os.listdir(tmp_path) == []  # nobody saw the public key: nothing is left half made
    with monkeypatch.context() as m:
        _folder_sync_answers(m, errno.EINVAL)  # a system that cannot sync a folder: silence
        made = len(k.keygen(keyfile)) == 64
    assert made and _key_shape(keyfile) and os.listdir(tmp_path) == ["ana.key"]


def test_keygen_killed_at_any_step_leaves_a_whole_key_file_or_none(tmp_path):
    """A real child runs keygen and kills itself: before the new file is synced, after it, after
    the link (before the folder is synced), after the folder is synced. The key file is then
    missing or whole, never empty and never cut."""
    child = r"""
import importlib.util, os, signal, stat, sys
spec = importlib.util.spec_from_file_location("keeper_child", sys.argv[1])
k = importlib.util.module_from_spec(spec)
spec.loader.exec_module(k)
moment, real = int(sys.argv[3]), os.fsync

def fsync(fd):
    at = 2 if stat.S_ISDIR(os.fstat(fd).st_mode) else 0
    if moment == at:
        os.kill(os.getpid(), signal.SIGKILL)
    real(fd)
    if moment == at + 1:
        os.kill(os.getpid(), signal.SIGKILL)

k.os.fsync = fsync
k.keygen(sys.argv[2])
"""
    for moment in (0, 1, 2, 3):
        folder = tmp_path / str(moment)
        folder.mkdir()
        keyfile = str(folder / "ana.key")
        done = subprocess.run([sys.executable, "-B", "-c", child, os.path.join(HERE, "__init__.py"), keyfile, str(moment)],
                              capture_output=True, text=True, timeout=60)
        assert done.returncode == -signal.SIGKILL and done.stdout == "" and done.stderr == ""
        there = os.path.exists(keyfile)
        assert there == (moment >= 2)
        if there:
            assert _key_shape(keyfile) and stat.S_IMODE(os.stat(keyfile).st_mode) == 0o600
        left = [n for n in os.listdir(folder) if n != "ana.key"]
        # a keygen killed before it removed its own file leaves it, 0600; it is never the key file
        assert len(left) <= 1 and all(n.startswith("ana.key.new.") and stat.S_IMODE(os.stat(folder / n).st_mode) == 0o600 for n in left)


def test_keygen_removes_what_a_killed_keygen_left_and_nothing_else(tmp_path):
    """Until 7 Dec 2026 nothing removed the file a killed keygen left: mode 0600, holding the
    secret. The next keygen in that folder now removes it, by the rule of the keeper's sweep: the
    name says it was made on this host and pid namespace by a process that is gone."""
    child = r"""
import importlib.util, os, signal, stat, sys
spec = importlib.util.spec_from_file_location("keeper_child", sys.argv[1])
k = importlib.util.module_from_spec(spec)
spec.loader.exec_module(k)
moment, real_sync, real_link = int(sys.argv[3]), os.fsync, os.link

def fsync(fd):
    if moment == 0:
        os.kill(os.getpid(), signal.SIGKILL)
    real_sync(fd)
    os.kill(os.getpid(), signal.SIGKILL)

def link(src, dst):
    real_link(src, dst)
    os.kill(os.getpid(), signal.SIGKILL)

if moment == 2:
    k.os.link = link
else:
    k.os.fsync = fsync
k.keygen(sys.argv[2])
"""
    names = {"ana.key": (0, 1), "eve.key": (2,)}  # killed before the sync, after it, and after the link
    for key, moments in names.items():
        for moment in moments:  # each in a folder of its own, or the next one would remove what this one leaves
            apart = tmp_path / f"apart-{moment}"
            apart.mkdir()
            done = subprocess.run([sys.executable, "-B", "-c", child, os.path.join(HERE, "__init__.py"), str(apart / key), str(moment)],
                                  capture_output=True, text=True, timeout=60)
            assert done.returncode == -signal.SIGKILL and done.stdout == "" and done.stderr == ""
            for name in os.listdir(apart):
                os.rename(apart / name, tmp_path / name)
            apart.rmdir()
    left = sorted(n for n in os.listdir(tmp_path) if ".new." in n)
    assert len(left) == 3 and [n.split(".new.")[0] for n in left] == ["ana.key", "ana.key", "eve.key"]
    assert all(stat.S_IMODE(os.stat(tmp_path / n).st_mode) == 0o600 and n.endswith("." + k._tag()) for n in left)
    assert [os.stat(tmp_path / n).st_size for n in left] == [65, 65, 65]
    assert os.path.exists(tmp_path / "eve.key") and not os.path.exists(tmp_path / "ana.key")  # eve's key was linked
    dead = left[0].split(".")[-3]
    assert not k._pid_alive(int(dead))
    other = "0" * 8 if k._tag() != "0" * 8 else "1" * 8
    kept = {
        f"bob.key.new.{os.getpid()}.abcdef12.{k._tag()}": "of a keygen that is running (this process)",
        f"ana.key.new.{dead}.abcdef12.{other}": "made on another host or pid namespace",
        f"ana.key.new.{dead}.abcdef12": "named in the old way, with no tag",
        f"ana.key.new.{'9' * 30}.abcdef12.{k._tag()}": "no pid of this system",
        "notes.new.txt": "not a keygen's file",
    }
    for name in kept:
        with open(tmp_path / name, "w") as fh:
            fh.write("not a key\n")
    folder = f"dir.new.{dead}.abcdef12.{k._tag()}"
    os.mkdir(tmp_path / folder)  # a folder with such a name is not a keygen's file
    made = len(k.keygen(str(tmp_path / "bob.key"))) == 64
    assert made and _key_shape(str(tmp_path / "bob.key"))
    assert sorted(os.listdir(tmp_path)) == sorted(["bob.key", "eve.key", folder] + list(kept))
    assert _key_shape(str(tmp_path / "eve.key")) and os.stat(tmp_path / "eve.key").st_nlink == 1
    # a keygen that is refused, because the key file exists, removes the leftovers all the same
    stale = f"eve.key.new.{dead}.12345678.{k._tag()}"
    os.link(tmp_path / "eve.key", tmp_path / stale)
    with pytest.raises(k.KeeperError, match="never overwritten"):
        k.keygen(str(tmp_path / "eve.key"))
    assert not os.path.exists(tmp_path / stale) and _key_shape(str(tmp_path / "eve.key"))
    assert os.stat(tmp_path / "eve.key").st_nlink == 1


# ---- a new inbox (8 Dec 2026) ----
def test_submit_syncs_the_folder_above_each_folder_it_makes_before_it_writes_the_slip(tmp_path, monkeypatch):
    """Until 8 Dec 2026 submit made a missing inbox and did not sync the folder above it: a
    power cut could take a first slip together with its inbox."""
    inbox, synced, real = tmp_path / "a" / "b" / "inbox", [], os.fsync
    folders = [tmp_path, tmp_path / "a", tmp_path / "a" / "b", inbox]

    def fsync(fd):
        st = os.fstat(fd)
        if stat.S_ISDIR(st.st_mode):
            synced.extend(str(f)[len(str(tmp_path)):] or "." for f in folders if f.exists() and f.stat().st_ino == st.st_ino)
        else:
            synced.append("file %d" % len(os.listdir(inbox)))  # how many names the inbox holds when the slip is synced
        return real(fd)

    monkeypatch.setattr(k.os, "fsync", fsync)
    k.submit(str(inbox), "agent:a", "note", "notes")
    assert synced == [".", "/a", "/a/b", "file 1", "/a/b/inbox"]
    del synced[:]
    k.submit(str(inbox), "agent:a", "another", "notes")  # the inbox is there: nothing above it is synced
    assert synced == ["file 2", "/a/b/inbox"] and len(k.slips(str(inbox))) == 2


def test_when_the_folder_above_a_new_inbox_cannot_be_synced_submit_says_so_and_writes_no_slip(tmp_path, monkeypatch):
    inbox = str(tmp_path / "inbox")
    with monkeypatch.context() as m:
        _folder_sync_answers(m, errno.EIO)
        with pytest.raises(k.KeeperError) as err:
            k.submit(inbox, "agent:a", "note", "notes")
        assert _in_place(err) and "the new folder" in str(err.value) and os.listdir(inbox) == []
    os.rmdir(inbox)
    calls = _folder_sync_answers(monkeypatch, errno.EINVAL)  # a system that cannot sync a folder: silence
    k.submit(inbox, "agent:a", "note", "notes")
    assert len(calls) == 2 and len(k.slips(inbox)) == 1
