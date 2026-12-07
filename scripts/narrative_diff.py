"""Compare the narrative with its Lean definitions, on random stories.

The rules (proofs/lean/Uncode/Level10.lean, `narrative_*`: the chapters hold every event, in the
order of time, each after the first starting with a shift and each but the last long enough; an
event is on an arc once and only when it was chronicled; a closed arc never changes; the drifts are
exactly the active arcs whose heading has more words outside the mission than the threshold allows,
each with the whole last run of events that are off; a report counts as aligned the events of the
period that are on an arc not abandoned) are about `Uncode.L10.naRun`, `naChapters`, `naDrifts`,
`naDev`, `naCauses`, `naPeriod`, `naCoherence`, `naUnaligned`, `naValue` and `naWithin`. This runs
those definitions, through Lean's interpreter (proofs/lean/diff/NarrativeDiff.lean), beside the
narrative in Python, TypeScript and Go, on random stories (events of the same time, ids given
twice, events put on arcs that are closed or not there, events not chronicled, headings with
capitals, repeated words and no word at all) and compares every answer. The Rust and lunna
narratives are models of these rules (pure functions; events, arcs and words are numbers, as in the
Lean model): they answer every part of every case. Reading the words out of a text (capitals,
separators) is left out for them: a model is given the words as numbers, as the Lean definitions
are. Not a proof that the code is right: a check that they agree.

    python3 scripts/narrative_diff.py [cases] [seed]   needs lean on PATH; node, go and cargo when present
"""
import importlib.util
import os
import random
import re
import shutil
import sys

from diff_common import lean_rows, run_json, rust_example

ROOT = os.path.dirname(os.path.abspath(os.path.dirname(__file__)))
THRESHOLDS = [(0, 1), (1, 10), (3, 10), (3, 10), (1, 3), (1, 2), (3, 5), (4, 5), (1, 1)]
KINDS = ["milestone", "incident", "shift", "shift", "discovery"]
SEPS = [" ", " ", ", ", "-", "/", ". ", "  "]


def text(rng, ws):
    """The words as a text, with a capital and another separator here and there."""
    if not ws:
        return "?!"
    out = ""
    for i, w in enumerate(ws):
        out += (rng.choice(SEPS) if i else "") + ("W" if rng.random() < 0.2 else "w") + str(w)
    return out + (rng.choice(["", ".", "!"]))


def some_case(rng):
    ne = rng.choice([0, 1, 2, 4, 6, 8, 10, 12])
    ops, arcs = [], 0
    pending = list(range(1, ne + 1))
    rng.shuffle(pending)
    for _ in range(rng.choice([0, 2, 5, 10, 16, 24, 32])):
        r = rng.random()
        if r < 0.4 and (pending or ne):
            if pending and rng.random() < 0.9:
                i = pending.pop()
            else:
                i = rng.randrange(1, ne + 1)   # perhaps an id that is there already
            ops.append({"op": "c", "id": i, "time": rng.randrange(0, 13), "kind": rng.choice(KINDS)})
        elif r < 0.52:
            arcs += 1
            o = [rng.randrange(1, 9) for _ in range(rng.choice([1, 2, 3]))]
            d = [rng.randrange(1, 9) for _ in range(rng.choice([1, 2, 3, 4]))]
            ops.append({"op": "t", "o": o, "d": d, "ot": text(rng, o), "dt": text(rng, d)})
        elif r < 0.9:
            a = rng.randrange(1, arcs + 2)
            e = rng.randrange(1, ne + 2)
            top = rng.choice([8, 8, 12, 16])     # words 1 to 8 can be of a mission, the others never
            ws = [rng.randrange(1, top + 1) for _ in range(rng.choice([0, 1, 1, 2, 3, 4, 5]))]
            ops.append({"op": "a", "arc": a, "event": e, "w": ws, "wt": text(rng, ws)})
        elif r < 0.96:
            ops.append({"op": "x", "arc": rng.randrange(1, arcs + 2)})
        else:
            ops.append({"op": "b", "arc": rng.randrange(1, arcs + 2)})
    tn, td = rng.choice(THRESHOLDS)
    lo = rng.randrange(0, 9)
    return {"min": rng.choice([1, 1, 2, 3, 4, 10]), "tn": tn, "td": td, "lo": lo,
            "hi": lo + rng.randrange(1, 11), "ops": ops}


def line_case(k, rng):
    """Ten events in the period, k of them on an arc: a coherence of exactly k tenths. Random stories
    did not land on 7 tenths, the line between a moderate and a high value, so a wrong sign there
    went unseen in every language (found by planting it, 7 Dec 2026)."""
    ops = [{"op": "c", "id": i, "time": i, "kind": rng.choice(KINDS)} for i in range(1, 11)]
    ops.append({"op": "t", "o": [1], "d": [2], "ot": text(rng, [1]), "dt": text(rng, [2])})
    on = list(range(1, 11))
    rng.shuffle(on)
    ops += [{"op": "a", "arc": 1, "event": e, "w": [1], "wt": text(rng, [1])} for e in on[:k]]
    return {"min": rng.choice([1, 3, 10]), "tn": 1, "td": 2, "lo": 0, "hi": 11, "ops": ops}


def lean_line(c):
    def dots(xs):
        return ".".join(map(str, xs)) or "-"

    def one(o):
        if o["op"] == "c":
            return "c:%d:%d:%d" % (o["id"], o["time"], o["kind"] == "shift")
        if o["op"] == "t":
            return "t:%s:%s" % (dots(o["o"]), dots(o["d"]))
        if o["op"] == "a":
            return "a:%d:%d:%s" % (o["arc"], o["event"], dots(o["w"]))
        return "%s:%d" % (o["op"], o["arc"])
    return "%d %d %d %d %d ; %s" % (c["min"], c["tn"], c["td"], c["lo"], c["hi"], "/".join(one(o) for o in c["ops"]) or "-")


def for_json(c):
    """The case as the TypeScript and Go drivers read it."""
    ops = []
    for o in c["ops"]:
        if o["op"] == "c":
            ops.append(["c", "e%d" % o["id"], str(o["time"]), o["kind"]])
        elif o["op"] == "t":
            ops.append(["t", o["ot"], o["dt"]])
        elif o["op"] == "a":
            ops.append(["a", "arc-%d" % o["arc"], "e%d" % o["event"], o["wt"]])
        else:
            ops.append([o["op"], "arc-%d" % o["arc"]])
    return {"min": c["min"], "threshold": c["tn"] / c["td"], "lo": c["lo"], "hi": c["hi"], "ops": ops}


def num(s):
    """The number in a name: 'arc-12' is 12, 'e3' is 3, 'w7' is 7."""
    return re.sub(r"\D", "", s)


def load_python():
    path = os.path.join(ROOT, "implementations", "python", "level-10", "narrative", "__init__.py")
    spec = importlib.util.spec_from_file_location("narrative_diff_mod", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["narrative_diff_mod"] = mod
    spec.loader.exec_module(mod)
    return mod


def run_python(cases, nm=None):
    nm = nm or load_python()

    def dots(xs):
        return ".".join(num(x) for x in xs) or "-"

    letters = {"active": "a", "completed": "c", "abandoned": "b"}
    values = {"unknown": 0, "low": 1, "moderate": 2, "high": 3}
    severities = {"low": 0, "medium": 1, "high": 2}
    out = []
    for c in cases:
        j = for_json(c)
        n = nm.Narrative(nm.NarrativeConfig(chapter_min_events=j["min"], drift_threshold=j["threshold"]))
        for op in j["ops"]:
            try:
                if op[0] == "c":
                    n.chronicle(nm.ChronicleEvent(op[3], op[1], float(op[2]), "t"))
                elif op[0] == "t":
                    n.track_arc("arc", op[1], op[2])
                elif op[0] == "a":
                    n.advance_arc(op[1], op[2], op[3])
                elif op[0] == "x":
                    n.complete_arc(op[1])
                else:
                    n.abandon_arc(op[1])
            except (ValueError, KeyError, RuntimeError):
                pass
        r = n.generate_report("r", j["lo"], j["hi"])
        out.append(" ; ".join([
            "E " + dots(e.id for e in n.events()),
            "C " + ("|".join(dots(e.id for e in ch.events) for ch in n.chapters()) or "-"),
            "A " + (",".join("%s:%s:%s:%d" % (num(a.id), letters[a.status], dots(a.events), int(a.coherence * 1e6 + 0.5))
                             for a in n.arcs()) or "-"),
            "D " + (",".join("%s:%d:%d:%s:%s" % (num(d.arc_id), int(d.deviation * 1e6 + 0.5), severities[d.severity],
                                                 dots(d.direction), dots(d.causes)) for d in n.detect_drift()) or "-"),
            "R %d:%d:%d:%s:%d:%d:%d" % (r.events_reviewed, int(r.coherence_score * 1e6 + 0.5), values[r.value],
                                        dots(r.unaligned), r.chapters_reviewed, r.arcs_tracked, r.drifts_detected),
        ]))
    return out


def run_models(cases):
    """The Rust and lunna narratives are models: every answer is a function of the calls, which
    they are given with numbers for words (as the Lean driver)."""
    out = {}
    if shutil.which("cargo"):
        text = rust_example("uncode-level10", "narrative_diff", "".join(lean_line(c) + "\n" for c in cases))
        out["rust (model)"] = text.split("\n")[:len(cases)]
    spec = importlib.util.spec_from_file_location("lunna_narrative", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))
    lunna = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lunna)
    sys.setrecursionlimit(100000)
    env = lunna.load(os.path.join(ROOT, "implementations", "lunna", "level-10", "narrative.lunna")).env

    def fn(name, *args):
        lunna.STEPS[0] = 0
        return lunna.call(lunna.lookup(env, name, 0), list(args))

    def dots(xs):
        return ".".join(map(str, xs)) or "-"

    def millionths(n, d):
        return (2 * n * 1000000 + d) // (2 * d) if d else 0   # as Lean divides by nothing

    def call(o):
        if o["op"] == "c":
            return {"e": {"id": o["id"], "shift": o["kind"] == "shift", "time": o["time"]}, "k": 0}
        if o["op"] == "t":
            return {"destination": tuple(o["d"]), "k": 1, "origin": tuple(o["o"])}
        if o["op"] == "a":
            return {"arc": o["arc"], "event": o["event"], "k": 2, "words": tuple(o["w"])}
        return {"arc": o["arc"], "k": 3 if o["op"] == "x" else 4}
    rows = []
    for c in cases:
        tn, td, lo, hi = c["tn"], c["td"], c["lo"], c["hi"]
        s = fn("run", tuple(call(o) for o in c["ops"]))
        events, arcs = s["events"], s["arcs"]
        chapters = fn("chapters", c["min"], events)
        period = fn("period", lo, hi, events)
        coherence = fn("coherence", arcs, period)
        drifts = fn("drifts", tn, td, arcs)

        def arc_row(a):
            d = fn("dev", fn("mission", a), fn("heading", a))
            return "%d:%s:%s:%d" % (a["id"], "acb"[a["status"]], dots(st["event"] for st in a["steps"]),
                                    1000000 if d["d"] == 0 else millionths(d["d"] - d["n"], d["d"]))

        def drift_row(a):
            m, h = fn("mission", a), fn("heading", a)
            d = fn("dev", m, h)
            return "%d:%d:%d:%s:%s" % (a["id"], millionths(d["n"], d["d"]), fn("severity", d), dots(fn("stray", m, h)), dots(fn("causes", tn, td, a)))
        rows.append(" ; ".join([
            "E " + dots(e["id"] for e in events),
            "C " + ("|".join(dots(e["id"] for e in ch) for ch in chapters) or "-"),
            "A " + (",".join(arc_row(a) for a in arcs) or "-"),
            "D " + (",".join(drift_row(a) for a in drifts) or "-"),
            "R %d:%d:%d:%s:%d:%d:%d" % (len(period), 0 if coherence["d"] == 0 else millionths(coherence["n"], coherence["d"]),
                                        fn("value", coherence), dots(e["id"] for e in fn("unaligned", arcs, period)),
                                        len(fn("within", lo, hi, chapters)), sum(1 for a in arcs if a["status"] != 2), len(drifts)),
        ]))
    out["lunna (model)"] = rows
    return out


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 800
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261207)
    cases = [some_case(rng) for _ in range(n)]
    side = random.Random(n)
    for i in range(24, n, 25):                       # every 25th case sits on a line between two values
        cases[i] = line_case(side.choice([7, 7, 4, 3, 8]), side)
    lean = lean_rows("NarrativeDiff", [lean_line(c) for c in cases])
    langs = {"python": run_python(cases)}
    payload = [for_json(c) for c in cases]
    if shutil.which("node"):
        langs["typescript"] = run_json(["npx", "tsx", os.path.join(ROOT, "scripts", "narrative_diff_ts.ts")], ROOT, payload)
    if shutil.which("go"):
        langs["go"] = run_json(["go", "run", "."], os.path.join(ROOT, "scripts", "narrative_diff_go"), payload)
    langs.update(run_models(cases))
    bad = 0
    field = lambda row, k: row.split(" ; ")[k][2:]   # noqa: E731
    events = sum(0 if field(row, 0) == "-" else field(row, 0).count(".") + 1 for row in lean)
    chapters = sum(0 if field(row, 1) == "-" else field(row, 1).count("|") + 1 for row in lean)
    arcs = sum(0 if field(row, 2) == "-" else field(row, 2).count(",") + 1 for row in lean)
    drifts = sum(0 if field(row, 3) == "-" else field(row, 3).count(",") + 1 for row in lean)
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-14s %d of %d cases agree with the Lean definition (%d events in %d chapters, %d arcs, %d of them drifting%s)"
              % (lang, n - len(diffs), n, events, chapters, arcs, drifts,
                 "; the words given as numbers, not read from a text" if lang.endswith("(model)") else ""))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
