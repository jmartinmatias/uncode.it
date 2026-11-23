#!/usr/bin/env python3
"""Read the checkers' verdicts (one JSON line each) on stdin and decide: all of them must agree.

    agree.py <expected head, or ""> <how many checkers were started>
"""
import json
import sys


def main(argv):
    want, ran = argv[0], int(argv[1])
    got = []
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            got.append(json.loads(line))
        except ValueError:
            got.append({"checker": "?", "ok": False, "reason": "no verdict: " + line.strip()[:80], "head": "", "records": -1})
    names = ", ".join(g["checker"] for g in got)
    if ran < 2 or len(got) < 2:
        print(f"RESULT not verified: only {len(got)} checker ran ({names}); two independent ones are the minimum")
        return 1
    bad = [g for g in got if not g["ok"]]
    if bad:
        print("RESULT refused by " + ", ".join(g["checker"] for g in bad) + ": " + bad[0]["reason"])
        return 1
    if len(bad) == 0 and len({(g["head"], g["records"]) for g in got}) != 1:
        print("RESULT refused: the checkers disagree on what they read")
        return 1
    head, records = got[0]["head"], got[0]["records"]
    if want and head != want:
        print(f"RESULT refused: the log ends at {head[:16]}, not at the stamp you expected, {want[:16]}: records are missing or added")
        return 1
    note = "" if want else " (no --head given: this cannot show whether the newest records were cut off)"
    print(f"RESULT verified by {len(got)} independent checkers ({names}): {records} records, head {head[:16]}{note}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
