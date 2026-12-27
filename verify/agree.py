#!/usr/bin/env python3
"""Read the checkers' verdicts (one JSON line each) on stdin and decide: all of them must agree.

    agree.py <expected head, or ""> <how many checkers were started> <1 when stamps kept earlier were handed over> <rules.json>

The exit code is 0 for "verified", 1 for "refused", and 2 for "not verified": nothing was shown, for or against the log.

The rules are read only to say which log they name: whether it is the log you were promised is not
something a checker can know (specs/level-3/gate/SPEC.md, "A rule names its log").
"""
import json
import sys


def names_in(path):
    """What the rules say about the log they are for. A name is printed as JSON writes it, in ASCII,
    so that a letter that only looks like another shows."""
    with open(path, encoding="utf-8") as fh:
        rules = json.load(fh)
    names = {rule.get("log") for rule in (rules.values() if isinstance(rules, dict) else []) if isinstance(rule, dict) and isinstance(rule.get("log"), str)}
    if not names:
        return "the rules name no log"
    return "the rules are for the log " + " and the log ".join(json.dumps(name) for name in sorted(names))


def main(argv):
    want, ran, kept = argv[0], int(argv[1]), argv[2:3] == ["1"]
    got, odd = [], ""
    for line in sys.stdin:
        if not line.strip():
            continue  # a checker that said nothing: counted below
        try:
            got.append(json.loads(line))
        except ValueError:
            odd = odd or "; one said: " + line.strip()[:80]
    names = ", ".join(g["checker"] for g in got)
    bad = [g for g in got if not g["ok"]]
    if bad:
        print("RESULT refused by " + ", ".join(g["checker"] for g in bad) + ": " + bad[0]["reason"] + (f" (record {bad[0]['at']}, counted from 0)" if "at" in bad[0] else ""))
        return 1
    # (27 Dec 2026) One checker that found nothing wrong ended as a refusal does, with exit code 1, and
    # one that did refuse was not heard: a good log and a forged one gave the same answer.
    if ran < 2:
        print(f"RESULT not verified: only {ran} checker ran ({names}), and two are the minimum. " + ("It found nothing wrong. " if got else "") +
              "Install Go, or Node.js and then run 'npm ci' in this checkout")
        return 2
    if len(got) != ran:
        # (24 Dec 2026) A checker that stops without a word (killed, out of memory, `go` with no HOME to
        # build in) left an empty line, which was passed over: "verified" by the ones that were left.
        print(f"RESULT not verified: {ran} checkers were started and {len(got)} gave a verdict ({names}){odd or '; all of them must agree'}")
        return 2
    if len({(g["head"], g["records"], g.get("kept")) for g in got}) != 1:
        print("RESULT refused: the checkers disagree on what they read")
        return 1
    head, records = got[0]["head"], got[0]["records"]
    if want and head != want:
        print(f"RESULT refused: the log ends at {head[:16]}, not at the stamp you expected, {want[:16]}: records are missing or added")
        return 1
    place = got[0].get("kept")
    if kept and type(place) is not int:
        print("RESULT refused: the checkers did not look for the stamps kept earlier")
        return 1
    note = "" if want else " (no --head given: this cannot show whether the newest records were cut off, nor whether this file is a copy of the start of a log)"
    if kept:
        note = f"; it goes on from every stamp kept earlier, the last of them at record {place}"
        if not want:
            note += f" (this cannot show whether records after that one, {records - place} here, were changed or cut off since)"
    named = f", {names_in(argv[3])}" if len(argv) > 3 else ""
    print(f"RESULT verified by {len(got)} independent checkers ({names}): {records} records, head {head[:16]}{named}{note}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
