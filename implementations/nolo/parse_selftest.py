#!/usr/bin/env python3
"""An agent's allowed answers that are not a well-formed list of texts are a nolo error, not a
crash (added 29 Nov 2026). A mistyped list such as ["a" "b"] raised a JSONDecodeError out of the
parser. Found by fuzzing parse_items with cut-off and mutated copies of the shipped examples.
Run: python3 parse_selftest.py (exit 0 when every check holds)."""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("nolo", os.path.join(HERE, "nolo.py"))
nolo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nolo)

LINE = 'agent pick(x) = "choose" uses lookup returns {} steps 3'
CHECKS = [('["a" "b"]', False), ('["a", ]', False), ('[1, 2]', False), ('[]', False), ('["a", "b"]', True)]
failed = 0
for answers, ok in CHECKS:
    try:
        nolo.parse_items(LINE.format(answers) + "\n", "<test>")
        got, msg = True, "parsed"
    except nolo.LunnaError as err:
        got, msg = False, str(err)
    except Exception as err:  # anything else is the crash this test is here to catch
        got, msg = None, f"{type(err).__name__}: {err}"
    good = got == ok
    failed += not good
    print(("ok  " if good else "FAIL") + f" returns {answers} -> {msg[:100]}")
print(f"parse: {len(CHECKS) - failed} of {len(CHECKS)} hold")

# ---- `format` and `edit` put the source back in the four steps of a save (8 Dec 2026):
# a new file beside it, synced, renamed to the name, the folder synced
# (specs/level-neg2/STORAGE.md). Until then both wrote over the source file itself, so a crash
# while they wrote could leave it cut. The disk is watched through os.fsync.
import errno  # noqa: E402
import json  # noqa: E402
import stat  # noqa: E402
import tempfile  # noqa: E402

UNTIDY = "fn double(x)   =   x + x\nlaw doubling(a: Int) = double(a) == a + a\n"
TIDY = "fn double(x) = x + x\nlaw doubling(a: Int) = double(a) == a + a\n"
ADD = json.dumps([{"op": "add", "text": "fn triple(x) = x + x + x"}])
BREAK = json.dumps([{"op": "replace", "kind": "fn", "name": "double", "text": "fn double(x) = x"}])
wrote, real_fsync = [], os.fsync


def text_of(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def watch(source, fail=0):
    """From now on each sync is written down: for a file, what the source holds at that moment
    and whether the file synced is a new one beside it with the source's mode; for a folder,
    what the source holds. With fail, the sync of a folder answers that error."""
    del wrote[:]
    folder = os.path.dirname(source)

    def fsync(fd):
        st = os.fstat(fd)
        if stat.S_ISDIR(st.st_mode):
            wrote.append(("folder", text_of(source)))
            if fail:
                raise OSError(fail, os.strerror(fail))
        else:
            beside = [n for n in os.listdir(folder) if n.startswith(os.path.basename(source) + ".") and n.endswith(".tmp")]
            new = len(beside) == 1 and os.stat(os.path.join(folder, beside[0])).st_ino == st.st_ino
            wrote.append(("file", text_of(source), new, stat.S_IMODE(st.st_mode) == stat.S_IMODE(os.stat(source).st_mode)))
        return real_fsync(fd)

    nolo.os.fsync = fsync


def told(fn):
    try:
        return fn(), None
    except nolo.LunnaError as err:
        return None, err


results = []


def check(name, ok, detail=""):
    results.append(bool(ok))
    print(("ok  " if ok else "FAIL") + " " + name + ("" if ok else "\n     " + str(detail)[:500]))


try:
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "double.lunna")
        with open(src, "w", encoding="utf-8") as fh:
            fh.write(UNTIDY)
        os.chmod(src, 0o640)
        watch(src)
        nolo.cmd_format([src], False)
        check("format syncs a new file beside the source while the source holds the old text, then renames it and syncs the folder",
              wrote == [("file", UNTIDY, True, True), ("folder", TIDY)], wrote)
        check("the source keeps its mode, and nothing is left beside it",
              text_of(src) == TIDY and stat.S_IMODE(os.stat(src).st_mode) == 0o640 and os.listdir(tmp) == ["double.lunna"], os.listdir(tmp))
        watch(src)
        nolo.cmd_format([src], False)
        check("a source that is already tidy is not written", wrote == [], wrote)

        watch(src)
        out = nolo.cmd_edit(src, ADD, False, nolo.Model())
        after = text_of(src)
        check("edit writes its change in the same four steps",
              out["ok"] and "triple" in after and wrote == [("file", TIDY, True, True), ("folder", after)] and os.listdir(tmp) == ["double.lunna"], wrote)
        watch(src)
        out = nolo.cmd_edit(src, BREAK, True, nolo.Model())
        syncs = [w for w in wrote if w[0] == "folder" or w[2]]  # the syncs of the source; the lock file has its own
        check("an edit that breaks a law is put back in the four steps too",
              out.get("reverted") is True and text_of(src) == after and [w[0] for w in syncs] == ["file", "folder", "file", "folder"]
              and syncs[0][1] == after and syncs[2][1] == syncs[1][1] != after and syncs[3][1] == after, wrote)
        check("and nothing but the source and its lock file is in the folder", sorted(os.listdir(tmp)) in (["double.lunna"], ["double.lunna", "double.lunna.lock"]), os.listdir(tmp))

    with tempfile.TemporaryDirectory() as tmp:
        os.mkdir(os.path.join(tmp, "real"))
        target, link = os.path.join(tmp, "real", "double.lunna"), os.path.join(tmp, "link.lunna")
        with open(target, "w", encoding="utf-8") as fh:
            fh.write(UNTIDY)
        os.symlink(target, link)
        watch(target)
        nolo.cmd_format([link], False)
        check("a source path that is a link is followed, as before: the file it points to is replaced and the link stays",
              os.path.islink(link) and text_of(target) == TIDY and wrote == [("file", UNTIDY, True, True), ("folder", TIDY)]
              and sorted(os.listdir(tmp)) == ["link.lunna", "real"] and os.listdir(os.path.join(tmp, "real")) == ["double.lunna"], wrote)

    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "double.lunna")
        with open(src, "w", encoding="utf-8") as fh:
            fh.write(UNTIDY)
        watch(src, errno.EIO)
        _, err = told(lambda: nolo.cmd_format([src], False))
        check("a folder sync that fails is an error that says the source is in place",
              err is not None and getattr(err, "in_place", False) and "is in place" in str(err) and "not known to survive" in str(err)
              and text_of(src) == TIDY and os.listdir(tmp) == ["double.lunna"], err)
        with open(src, "w", encoding="utf-8") as fh:
            fh.write(UNTIDY)
        watch(src, errno.EINVAL)
        _, err = told(lambda: nolo.cmd_format([src], False))
        check("a system that cannot sync a folder is passed in silence", err is None and text_of(src) == TIDY and len(wrote) == 2, err)

    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "double.lunna")
        with open(src, "w", encoding="utf-8") as fh:
            fh.write(UNTIDY)
        watch(src)
        real_replace = os.replace

        def no_replace(a, b):
            raise OSError(errno.EIO, os.strerror(errno.EIO))

        nolo.os.replace = no_replace
        try:
            try:
                nolo.cmd_format([src], False)
                failed_as = None
            except OSError as err:
                failed_as = err.errno
        finally:
            nolo.os.replace = real_replace
        check("when the new file cannot be put in place the source is untouched and the new file is removed",
              failed_as == errno.EIO and text_of(src) == UNTIDY and os.listdir(tmp) == ["double.lunna"], (failed_as, os.listdir(tmp)))
finally:
    nolo.os.fsync = real_fsync
print(f"source files: {sum(results)} of {len(results)} hold")
sys.exit(1 if failed or not all(results) else 0)
