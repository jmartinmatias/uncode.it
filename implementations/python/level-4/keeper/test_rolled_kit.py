"""Shared by the tests of a log in several files: the keeper's, the toolbox's and the kept machine's.

No test stands here. The name starts with test_ so that the package leaves the file out.
"""
import json
import os


def when(n):
    return "2026-12-07T%02d:%02d:%02dZ" % (10 + n // 3600, n // 60 % 60, n % 60)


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


def forge(chain, path, change):
    """Rewrite the carry record of the newest file and seal the file again, as a tamperer who can
    compute every stamp would. A request of this file has a new id once the carry record has
    changed, and the records that name it are given the new one."""
    with open(path, encoding="utf-8") as fh:
        stored = json.load(fh)
    change(stored["rolled"][0]["entry"]["detail"])
    links, now = (), {}
    for link in stored["rolled"]:
        detail = link["entry"]["detail"]
        if isinstance(detail, dict) and detail.get("ref") in now:
            detail["ref"] = now[detail["ref"]]
        links = chain.append(links, link["entry"])
        now[link["seal"]] = links[-1]["seal"]
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"rolled": list(links), "head": chain.head(links), "limit": stored["limit"]}, fh)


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
            name = name, len(stored["rolled" if "rolled" in stored else "log"])
        read.append(name)
        return data

    def checking(rules, log, *known):
        checks.append(len(log))
        return judge(rules, log, *known)

    monkeypatch.setattr(keeper, "_bytes_of", reading)
    monkeypatch.setattr(keeper.gate, "_judge", checking)
    return read, checks
