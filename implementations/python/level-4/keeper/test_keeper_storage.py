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
import importlib.util
import os
import random
import signal
import subprocess
import sys
import time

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
