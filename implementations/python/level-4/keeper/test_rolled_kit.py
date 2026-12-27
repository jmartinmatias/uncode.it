"""Shared by the tests of a log in several files: the keeper's, the toolbox's and the kept machine's.

No test stands here. The name starts with test_ so that the package leaves the file out.
"""
import json
import os


def when(n):
    return "2026-12-07T%02d:%02d:%02dZ" % (10 + n // 3600, n // 60 % 60, n % 60)


# ---- the forms of the carry record ----
# A file that goes on from another starts with a carry record. Until 26 Dec 2026 that record named every
# finished request of every file before it ("rolled"); since then, those that ended in the one file
# before it ("goes_on"). Logs of both forms are read, and one of the first kind goes on in the second.
FORMS = ("new", "old", "old and new")


def write_form(monkeypatch, keeper, form):
    """From here on this keeper rolls over in the form named; "old and new": the second and the
    third file of a log in the old one, the files after them in the new one."""
    real = keeper._carry
    monkeypatch.setattr(keeper, "_carry", lambda rules, old, second=False: real(
        rules, old, second or form == "old" or (form == "old and new" and (keeper.gate.carried(old) or {"file": 0})["file"] < 2)))


def name_of(stored):
    """The name the records of a file stand under."""
    name, = (n for n in ("log", "rolled", "goes_on") if n in stored)
    return name


# The first lines of a child program that is to die while its log rolls over. The child sets
# `die_at(k, log, moment, on)`: from then on it kills itself at `moment` of a roll-over for which
# on(number of the roll-overs since rolled[0] was last set to 0) is true:
#   0 before the old file gets its second name      4 after the new file's temporary file is synced
#   1 after that name is made, under a name of its own   5 after the new file is renamed over the log
#   2 after it is renamed to <log>.<n>               6 after the folder is synced the second time
#   3 after the folder is synced
# The moments are those of specs/level-neg2/STORAGE.md, "A log that goes on in a new file".
DIE_AT = r"""
import importlib.util, os, signal, sys
spec = importlib.util.spec_from_file_location("child_brick", sys.argv[1])
brick = importlib.util.module_from_spec(spec)
spec.loader.exec_module(brick)
rolled, syncs = [0], [0]

def die_at(k, log, moment, on):
    link, replace, fsync = os.link, os.replace, os.fsync

    def stop(at):
        if moment == at and on(rolled[0]):
            os.kill(os.getpid(), signal.SIGKILL)

    def my_link(src, dst, **kw):
        if src == log:
            rolled[0] += 1
            syncs[0] = 0
            stop(0)
        link(src, dst, **kw)
        if src == log:
            stop(1)

    def my_replace(src, dst):
        replace(src, dst)
        if dst.startswith(log + ".") and dst[len(log) + 1:].isdigit():
            stop(2)
        if dst == log:
            stop(5)

    def my_fsync(fd):
        fsync(fd)
        syncs[0] += 1
        stop({1: 3, 2: 4, 3: 6}.get(syncs[0], -1))

    k.os.link, k.os.replace, k.os.fsync = my_link, my_replace, my_fsync
"""


def read_whole(keeper, path, *numbers):
    """The names of the older files a process that knows nothing yet reads whole to use records of these: the
    files themselves and, past a carry record of the second form, each file from there down to them."""
    end = [d["file"] for d in keeper._Past(path).details(keeper.load(path, rolled=True))][-1]
    return {"%s.%d" % (os.path.basename(path), n) for number in numbers for n in (number, *range(number + 1, end + 1))}


def anew(chain, path, change):
    """Write a file anew: `change` is given what each record says, and every seal is made again."""
    forge(chain, path, change, every=True)


def forge(chain, path, change, every=False):
    """Rewrite the carry record of the newest file and seal the file again, as a tamperer who can
    compute every stamp would. A request of this file has a new id once the carry record has
    changed, and the records that name it are given the new one."""
    with open(path, encoding="utf-8") as fh:
        stored = json.load(fh)
    name = name_of(stored)
    for link in stored[name] if every else stored[name][:1]:
        change(link["entry"]["detail"])
    links, now = (), {}
    for link in stored[name]:
        detail = link["entry"]["detail"]
        if isinstance(detail, dict) and detail.get("ref") in now:
            detail["ref"] = now[detail["ref"]]
        links = chain.append(links, link["entry"])
        now[link["seal"]] = links[-1]["seal"]
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({name: list(links), "head": chain.head(links), "limit": stored["limit"]}, fh)


def counted(monkeypatch, keeper, sizes=False):
    """From now on, every read of a file of a log from disk (its name; with sizes, its name and how
    many records it holds) and every check of a file by the gate (how many records)."""
    read, checks = [], []
    real, judge = keeper._bytes_of, keeper.gate._judge

    def reading(path):
        data = real(path)
        name = os.path.basename(path)
        if sizes:
            stored = json.loads(data)
            name = name, len(stored[name_of(stored)])
        read.append(name)
        return data

    def checking(rules, log, *known):
        checks.append(len(log))
        return judge(rules, log, *known)

    monkeypatch.setattr(keeper, "_bytes_of", reading)
    monkeypatch.setattr(keeper.gate, "_judge", checking)
    return read, checks
