#!/usr/bin/env python3
"""Check a gate log again, with the Python bricks. One line of JSON out. See verify/README.md."""
import importlib.util
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def brick(level, name):
    path = os.path.join(ROOT, "implementations", "python", f"level-{level}", name, "__init__.py")
    spec = importlib.util.spec_from_file_location(f"uncode_verify_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def kept_stamps(path):
    """The stamps of a file of stamps kept earlier (see keep.py): the first 64 characters of each
    line that is not blank. What follows a space is for people. (line number, stamp) of each."""
    with open(path, "rb") as fh:
        lines = fh.read().split(b"\n")
    stamps = []
    for number, line in enumerate(lines, 1):
        if not line.strip(b" \t\r"):
            continue
        if not re.match(rb"[0-9a-f]{64}(?![^ \t\r])", line):
            raise ValueError(f"line {number} of the kept stamps does not start with a stamp")
        stamps.append((number, line[:64].decode()))
    if not stamps:
        raise ValueError("the file of kept stamps holds none")
    return stamps


def last_kept(files, stamps):
    """Where the last of the kept stamps is in the log, counted in records from the first file on,
    and the fault when one of them is not there. The audit has made sure that every stamp of the
    log is the right one, so a record that carries a kept stamp has the same history behind it."""
    places, count = {"0" * 64: 0}, 0
    for links in files:
        for link in links:
            count += 1
            places[link["seal"]] = count
    for number, stamp in stamps:
        if stamp not in places:
            return 0, f"the log does not hold the stamp {stamp[:16]} kept earlier (line {number}): it was cut or written anew since"
    return max(places[stamp] for _, stamp in stamps), ""


NAMES = ("log", "rolled", "goes_on")


def records(stored):
    """The records of a file, under the name that file has them; None when it has none of the three."""
    return next((stored[name] for name in NAMES if name in stored), None)


def once(pairs):
    if len(dict(pairs)) != len(pairs):
        raise KeyError
    return dict(pairs)


def uncovered(path):
    """Why the file holds words that no stamp covers, or "". (25 Dec 2026: a remark put beside a sealed
    record, or a second "entry" in front of the real one, was read past, and the log was verified
    with its head pinned while the file said something else.)"""
    name = os.path.basename(path)
    try:
        with open(path, encoding="utf-8") as fh:
            stored = json.load(fh, object_pairs_hook=once)
    except KeyError:
        return f"{name} gives a name twice in one object, so two readers can read two logs in it"
    if set(stored) - {*NAMES, "head", "limit"}:
        return f"{name} holds a field beside the log that no stamp covers"
    for at, link in enumerate(records(stored)):
        if set(link) - {"entry", "prev", "seal"}:
            return f"{name}: record {at} holds a field that no stamp covers"
    return ""


def main(argv):
    if len(argv) not in (2, 3):
        print("usage: verify.py <log.json> <rules.json> [<stamps.txt>]")
        return 2
    out = {"checker": "python", "ok": False, "records": 0, "head": "", "reason": ""}
    try:
        with open(argv[1], encoding="utf-8") as fh:
            try:
                rules = json.load(fh, object_pairs_hook=once)
            except KeyError:  # (27 Dec 2026) the last one counted, and whoever read the file could see another rule above it
                raise ValueError(f"{os.path.basename(argv[1])} gives a name twice in one object, so two readers can read two rules in it") from None
        keeper = brick(4, "keeper")
        path = keeper._real(argv[0])  # (27 Dec 2026) the file behind a link, as in the audit: the older files stand beside that one
        with open(path, encoding="utf-8") as fh:
            stored = json.load(fh)
        # A log may be in several files (7 Dec 2026): the file given is the newest, its records are
        # under "goes_on" (until 26 Dec 2026 "rolled"), its first record says how many records the
        # older files hold, and the older files stand beside it as <log>.1, <log>.2 and so on. The
        # keeper's audit reads them all and computes every carry record again from the file before it.
        links = records(stored) or []
        out["records"], out["head"] = len(links), str(stored.get("head", ""))
        carry = None if "log" in stored else keeper.gate.carried(links)
        if carry is not None:
            out["records"] += carry.get("records", 0) if type(carry.get("records")) is int else 0
            out["files"] = carry.get("file", 0) + 1 if type(carry.get("file")) is int else 0
        verdict = keeper.audit(path, rules)
        out["ok"], out["reason"] = bool(verdict["ok"]), verdict["reason"]
        if not verdict["ok"]:
            out["at"] = verdict["at"]
        elif len(argv) == 3:
            out["kept"], out["reason"] = last_kept(keeper.parts(path), kept_stamps(argv[2]))
            out["ok"] = not out["reason"]
        for name in [path] + [f"{path}.{n}" for n in range(1, out.get("files", 1))]:
            if out["ok"]:
                out["ok"] = False  # until the file was seen to hold nothing else: an error on the way is a refusal
                out["reason"] = uncovered(name)
                out["ok"] = out["reason"] == ""
    except Exception as err:  # noqa: BLE001 - any failure to read or check is a refusal
        out["ok"], out["reason"] = False, f"could not check: {err}"
    print(json.dumps(out, sort_keys=True))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
