#!/usr/bin/env python3
"""Keep the last stamp of a gate log, after checking that the log goes on from every stamp kept before.

    python3 verify/keep.py <log.json> <rules.json> <stamps.txt> --new     the first time, once
    python3 verify/keep.py <log.json> <rules.json> <stamps.txt>           every time after

It is for the person the log is about, not for the agent that writes it. Run it as a user, or on a
machine, the agent cannot act as, with <stamps.txt>, <rules.json> and this folder where the agent
cannot write. It only reads the log. It copies it first, so that the log may go on meanwhile.

When the log holds every stamp of the file and all checkers of verify.sh agree on it, its last stamp
is added as a new line: the stamp, the number of records, the time. When not, nothing is added, the
reason goes to the error output, and the exit code is 1. See "A stamp kept earlier" in README.md.
"""
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

VERIFY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "verify.sh")


def content(path):
    """The bytes of a plain file. Whoever writes the log chooses what is at its name: a pipe there
    would hold this program for ever, so nothing but a plain file is read."""
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
    with os.fdopen(fd, "rb") as fh:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise OSError(f"{path} is not a plain file")
        return fh.read()


def copied(path, folder):
    """A copy of the log and of the older files beside it; the name of the copy. The newest is read
    first: the older files it names are then there already, and an older file is never written again."""
    real = os.path.realpath(path)
    above, name = os.path.split(real)
    copy = os.path.join(folder, "log.json")
    with open(copy, "wb") as fh:
        fh.write(content(real))
    for other in os.listdir(above):
        number = other[len(name) + 1:]
        if other.startswith(name + ".") and re.fullmatch("[1-9][0-9]*", number, re.ASCII):
            with open(f"{copy}.{number}", "wb") as fh:
                fh.write(content(os.path.join(above, other)))
    return copy


def keep(log, rules, stamps, new=False):
    """(kept, what to say). kept is False when the log is refused and nothing was written."""
    if new == os.path.lexists(stamps):
        return False, (f"{stamps} is there already; leave out --new" if new
                       else f"there is no {stamps}. If stamps were kept before, find out where they went; --new starts afresh and believes the log as it is")
    with tempfile.TemporaryDirectory() as folder:
        copy = copied(log, folder)
        done = subprocess.run([VERIFY, copy, rules] + ([] if new else ["--kept", stamps]), capture_output=True, text=True)
        lines = done.stdout.replace(copy, log).splitlines()
    if done.returncode != 0 or not lines or not lines[-1].startswith("RESULT verified by "):
        return False, lines[-1] if lines else done.stderr.strip()[-300:]
    verdict = json.loads(lines[0])
    before = b"" if new else content(stamps)
    said = before.decode("utf-8", "replace").split()
    if verdict["head"] in said:
        return True, f"nothing new: {verdict['records']} records, last stamp {verdict['head'][:16]}, kept before"
    line = f"{verdict['head']} {verdict['records']} {datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%SZ}\n"
    with open(stamps, "xb" if new else "ab") as fh:
        fh.write((b"" if not before or before.endswith(b"\n") else b"\n") + line.encode())
        fh.flush()
        os.fsync(fh.fileno())
    note = ""
    if new and hasattr(os, "getuid") and os.stat(stamps).st_uid == os.stat(log).st_uid:
        note = "\nnote: the log and this file belong to the same user here. If the agent runs as that user, it can change both"
    return True, f"kept: {verdict['records']} records, last stamp {verdict['head'][:16]}{note}"


def main(argv):
    new = argv[3:] == ["--new"]
    if len(argv) != 3 and not new:
        print(__doc__)
        return 2
    try:
        ok, words = keep(*argv[:3], new=new)
    except OSError as err:
        ok, words = False, str(err)
    print(words if ok else f"REFUSED, nothing kept: {words}", file=sys.stdout if ok else sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
