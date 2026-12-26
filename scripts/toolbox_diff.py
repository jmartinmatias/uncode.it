"""Compare the toolbox with its Lean definition of a whole call, on random cases.

The toolbox's theorems about whole calls (proofs/lean/Uncode/Level5.lean: at most one open request
per key, one request per key for a tool that is not repeatable, nothing tried while refused or
waiting) are about `Uncode.L5.tStep`. This runs that very definition, through Lean's interpreter
(proofs/lean/diff/ToolboxDiff.lean), and the toolbox in Python, TypeScript and Go on the same
cases, each on a real log file, with a new toolbox for every event as after a restart. Every
event must leave the key's requests with the same statuses, oldest first, and make the same
number of attempts. The models of a whole call in Rust and lunna answer the same events (they keep
no log file and no process dies: a death is a value passed in, so what a dying call tried is
compared for them too). Not a proof that the code is right: a check that they agree on every case tried.

    python3 scripts/toolbox_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present

A case: a tool (repeatable or not, under a free rule or one that needs ana's approval), then up
to eight events on one key: a call (the tool's only_if saying yes or no; a limit of tries and which
attempts succeed), the same call during which the process dies, ana approving or denying the
newest request, a person resolving one left started, asking once more after a failure (retry).
How a death is made: Python, the tool raises
KeyboardInterrupt, which nothing catches; TypeScript, the call runs in a child process and the tool
ends the process with process.exit; Go, the call runs in its own goroutine and the tool ends it with
runtime.Goexit. In each case the process (or thread) is gone and what it wrote stays. What a dying
call tried is not compared: it is not in the log.

A log in several files (7 Dec 2026). A third as many cases again are run on a log that goes on
in a new file after 2 to 5 records, with another asker's finished call written between the events, so that
nearly every event of a case is in another file than the one before it. `toolbox_roll_call_answers_as_on_the_whole_history` (Level5.lean) says the
definition answers a rolled log as it answers one file, so the answers wanted are the same
`tStep` gives; the log must also check out, and must have rolled. At the end of each case the
keys are looked at too (7 Dec 2026): going back from the newest file through the carry records
(26 Dec 2026: each names what ended in the file before it), the keeper must find for the asker and the key
exactly the calls of that key that ended in the files before the newest, each with a file the
call's last record is in, and a toolbox loaded afresh, which knows nothing but the files, must
tell the same calls with the same endings. Python, TypeScript and Go are compared here (Go through
scripts/toolbox_diff_go, which looks at the keys itself; TypeScript through
scripts/toolbox_diff_ts.ts). The Rust and lunna models know no log in several files.
"""
import os
import shutil
import sys
import tempfile

from diff_common import arguments, lean_rows, lunna_model, other_languages, python_brick, report, rust_rows

RULES = {"free": {"approval": False}, "money": {"approval": True, "approvers": ["person:ana"]}}


def some_case(rng):
    events = []
    for _ in range(rng.randint(1, 8)):
        k = rng.choice("cccckadrRR")
        if k in "ck":
            events.append("%s%s%d:%s" % (k, "Y" if rng.random() < 0.8 else "N", rng.randint(0, 3),
                                         "".join(rng.choice("+--") for _ in range(rng.randint(0, 3)))))
        elif k == "r":
            events.append("r" + rng.choice("+-"))
        else:
            events.append(k)
    return {"rep": rng.random() < 0.5, "gated": rng.random() < 0.4, "events": events}


def lean_line(c):
    return "%d %d ; %s" % (c["rep"], c["gated"], " ".join(c["events"]))


def blind_deaths(c, row):
    return [a.split("/")[0] + "/?" if e[0] == "k" else a for e, a in zip(c["events"], row)]


def run_models(cases):
    """The Rust and lunna toolboxes are the model of a whole call: no log file, no process to die. They
    say what a dying call tried too, so their rows are compared with Lean's whole answer."""
    out = {}
    if shutil.which("cargo"):
        out["rust (model)"] = [l.split(" ") for l in rust_rows(5, "toolbox", [lean_line(c) for c in cases])]
    step = lunna_model(5, "toolbox")("t_step")
    plain = {"a": {"kind": "approve"}, "d": {"kind": "deny"}, "R": {"kind": "retry"},
             "r+": {"kind": "resolve", "ok": True}, "r-": {"kind": "resolve", "ok": False}}
    rows = []
    for c in cases:
        tool, s, row = {"rep": c["rep"], "gated": c["gated"]}, {"rs": (), "n": 0}, []
        for e in c["events"]:
            if e in plain:
                ev = plain[e]
            else:  # an attempt that succeeds is a string to the lunna retry, any other value fails
                limit, outs = e[2:].split(":")
                ev = {"kind": "call", "now": e[1] == "Y", "limit": int(limit), "dies": e[0] == "k",
                      "outs": tuple("yes" if o == "+" else 0 for o in outs)}
            before = s["n"]
            s = step(tool, s, ev)
            row.append("%s/%d" % (",".join(s["rs"]) or "-", s["n"] - before))
        rows.append(row)
    out["lunna (model)"] = rows
    return out


def run_python(cases, work, rolled=False):
    tb = python_brick(5, "toolbox")
    k = tb.keeper
    answers = []
    for n, c in enumerate(cases):
        path = os.path.join(work, "py-%s%d.json" % ("roll-" if rolled else "", n))
        k.init(path, limit=c["limit"]) if rolled else k.init(path)
        out = []
        for at, e in enumerate(c["events"]):
            made = [0]
            if rolled:  # another asker's finished call between the events: three more records, the first under the same key
                tb.toolbox(path, RULES, "agent:b", {"t": {"fn": lambda a: a, "rule": "free"}}).call("t", at, key="k" if at == 0 else "f%d" % at)
            stories = [s for s in tb.history(path, RULES, "agent:a") if s["key"] == "k"]
            newest = stories[-1]["id"] if stories else None
            try:
                if e[0] in "ck":
                    now, (limit, outs) = e[1] == "Y", e[2:].split(":")
                    dies = e[0] == "k"

                    def fn(args):
                        made[0] += 1
                        if dies:
                            raise KeyboardInterrupt  # the process dies while the tool runs
                        if outs[made[0] - 1:made[0]] != "+":
                            raise RuntimeError("attempt failed")
                        return made[0]
                    box = tb.toolbox(path, RULES, "agent:a", {"t": {
                        "fn": fn, "rule": "money" if c["gated"] else "free", "attempts": int(limit),
                        "repeatable": c["rep"], "only_if": lambda: now}})
                    box.call("t", None, key="k")
                elif e == "R":
                    box = tb.toolbox(path, RULES, "agent:a", {"t": {
                        "fn": lambda a: None, "rule": "money" if c["gated"] else "free", "repeatable": c["rep"]}})
                    box.retry("k")
                elif newest and e in ("a", "d"):
                    k.answer(path, RULES, "approve" if e == "a" else "deny", newest, "person:ana")
                elif newest and e[0] == "r":
                    if e == "r+":
                        k.resolve(path, RULES, newest, "person:ops", done="it is there")
                    else:
                        k.resolve(path, RULES, newest, "person:ops", failed="it is not")
            except (tb.ToolboxError, k.KeeperError, KeyboardInterrupt):
                pass
            stories = [s["status"] for s in tb.history(path, RULES, "agent:a") if s["key"] == "k"]
            out.append("%s/%s" % (",".join(stories) or "-", "?" if e[0] == "k" else made[0]))
        if rolled:  # the log checks out, file by file; the walk back finds the calls of the key; and how many times it rolled over
            good = k.audit(path, RULES)["ok"] and keys_hold(tb, path)
            out.append("|%s/%d" % ("ok" if good else "BAD", len(k.parts(path)) - 1))
        answers.append(out)
    return answers


def keys_hold(tb, path):
    """Whether the walk back through the carry records finds, for agent:a and the key k, exactly the
    calls of that key that ended before the newest file, each with a file its last record is in;
    and whether a toolbox loaded afresh tells the same calls as this one."""
    import importlib.util
    k = tb.keeper
    ended = ("done", "failed", "denied")
    told = [(s["id"], s["status"]) for s in tb.history(path, RULES, "agent:a") if s["key"] == "k"]
    spec = importlib.util.spec_from_file_location("toolbox_cold_for_diff", tb.__file__)
    cold = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cold)
    if [(s["id"], s["status"]) for s in cold.history(path, RULES, "agent:a") if s["key"] == "k"] != told:
        return False
    parts = k.parts(path)
    named = k._Past(path).keyed(parts[-1], "agent:a", "k")
    here = {q["id"] for q in k.gate.requests(RULES, parts[-1]) if q["status"] in ended}
    if sorted(rid for rid, _ in named) != sorted({rid for rid, status in told if status in ended} - here):
        return False
    for rid, number in named:  # the file named holds the record that ended the call
        if not any(q["id"] == rid and q["status"] in ended for q in k.gate.requests(RULES, parts[number - 1])):
            return False
    return True


def main():
    n, rng = arguments(300, 20261129)
    cases = [some_case(rng) for _ in range(n)]
    split = lambda rows: [r.split(" ") for r in rows]
    whole = split(lean_rows("ToolboxDiff", [lean_line(c) for c in cases]))
    lean = [blind_deaths(c, r) for c, r in zip(cases, whole)]
    work = tempfile.mkdtemp(prefix="toolbox-diff-")
    try:
        langs = {"python": run_python(cases, work), **other_languages("toolbox", {"work": work, "rules": RULES, "cases": cases})}
    finally:
        shutil.rmtree(work, ignore_errors=True)
    models = run_models(cases)
    langs.update(models)
    events = sum(len(c["events"]) for c in cases)
    want = lambda lang: whole if lang in models else lean  # a model also says what a dying call tried
    note = lambda lang: "%d events%s" % (events, ", the tries of a dying call too" if lang in models else "")
    bad = report(langs, want, lambda i: lean_line(cases[i]), note, first=5)
    # ---- a log in several files ----
    m = max(n // 3, 1)
    rolls = [dict(some_case(rng), limit=rng.randint(2, 5)) for _ in range(m)]
    want = [blind_deaths(c, r) for c, r in zip(rolls, split(lean_rows("ToolboxDiff", [lean_line(c) for c in rolls])))]
    work = tempfile.mkdtemp(prefix="toolbox-diff-roll-")
    try:
        # the same runners: a case with a "limit" is run on a log that rolls over, and ends with where its files stand
        for lang, got in {"python": run_python(rolls, work, rolled=True), **other_languages("toolbox", {"work": work, "rules": RULES, "cases": rolls})}.items():
            tails = [row[-1] for row in got]
            diffs = [i for i in range(m) if got[i][:-1] != want[i] or not tails[i].startswith("|ok/")]
            bad += len(diffs)
            files = sum(int(t.split("/")[1]) for t in tails)
            if not files:
                bad += 1
            print("%-14s %d of %d cases on a log in several files agree with the Lean definition (%d events, %d roll-overs)"
                  % (lang, m - len(diffs), m, sum(len(c["events"]) for c in rolls), files))
            for i in diffs[:5]:
                print("   case:", lean_line(rolls[i]), "limit", rolls[i]["limit"])
                print("   lean:", " ".join(want[i]))
                print("   %s:" % lang, " ".join(got[i]))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
