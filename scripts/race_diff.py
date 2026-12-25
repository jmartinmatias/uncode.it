"""Compare race with its Lean definitions, on random cases.

The rules of race (proofs/lean/Uncode/Level1.lean: the first to finish wins, result or error; the
settled race waits for the first success, fails only when all have failed, and then with the last
failure; with nothing to give, neither ever ends) are about `raceOutcome` and `raceSettled`, which are
made of `finished`, `successes`, `failures`, `earliest` and `latest`. This runs those definitions,
through Lean's interpreter (proofs/lean/diff/RaceDiff.lean), beside the real race in Python,
TypeScript, Go and Rust, and beside the model in lunna. Compared for every use of a race: whose outcome
comes out, whether it is a result or an error, at which instant, or that the race never ends; and all
the work that finished and when, the losers too, for they are not cancelled.
Not a proof that the code is right: a check that they agree on every case tried.

    python3 scripts/race_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present

A case is a plain or a settled race of 0 to 5 functions, used 1 to 3 times, often again while the use
before is still running. In each use a function succeeds, fails or never finishes, 0 to 5 ticks after the
start. It gives its own number, and fails with an error of its own, which must come out as it is. In
Python and TypeScript many functions are plain ones: they answer or throw at once, or give back something
to wait for (a coroutine or a Task; a promise, or a thenable that is none). In Python some fail with
`CancelledError`, as work does that waited for something cancelled.

Held to the spec, for the definitions do not speak of it, and shown only when broken:
- In Python, TypeScript and Go every function is called once, at the start, with the input of that use.
- The failure of a loser is ignored: neither Python's event loop nor Node reports it as one nobody took.
- Nothing is kept for good. In Python no ended task is still held when the races of a case are over, though
  a loser may still run. In Go no goroutine is left when the work that never finishes has been let go.
- Each case is run again in Python with the program busy from just after the start until all the work is
  due, so that all of it ends in one turn of the loop. The outcome must still be that of the first, or
  last, to finish. Work in a Task of its own is not played here: the race hears of its end one turn
  late, so in one turn a coroutine that ended after it can win.
- Each case is run once more in Python with every use cancelled just after its start, as a timeout around
  the race would do. All the work must still end as before.

Ties are common here. The definitions pick by the place in the list; the spec lets any of the tied win.
So the definition is also asked about the list turned round, which gives every answer a tie may have,
and one of those is right. The number of ties that went another way than the definition's is printed (not
for Go, whose clock plays a case until it answers alike twice, and so is told the answers of a tie). The
lunna model must pick as the definition does.

A race of no functions: the spec refuses it, the definitions give it no outcome, as if it never ended.
The languages are held to the spec there: Python refuses when the race is made, the others when it is
used. The lunna model has no refusal and is not given it.

Not played: a function that panics, for the spec does not speak of it. In Go it ends the whole program, a
loser too. In Rust the race goes on without it.

The clocks are those of scripts/diff_clock.py: moved by hand in Python and TypeScript, the real one in
Go. In Go the plain cases are also run with `RaceWithContext`, which must end alike and cancel the
losers at that instant. The Rust race is real threads and needs no clock: the work due at one instant is
let go together, and the next only when those threads have ended (the driver says how).
"""
import asyncio
import gc
import os
import random
import shutil
import sys

from diff_clock import TICK_MS, run
from diff_common import ROOT, lean_rows, lunna_model, python_brick, report, run_json, rust_example


def some_case(rng):
    n, uses, start = rng.choice([0] + 3 * [1] + 5 * [2] + 6 * [3] + 3 * [4] + 2 * [5]), [], 0
    for _ in range(rng.choice([1, 1, 2, 3]) if n else 1):
        ends = rng.choice(["ok er", "ok er er er", "ok ok er -", "ok er er er -", "er", "er er er -", "-"]).split()
        ticks = rng.choice(3 * [[0, 1, 2, 3, 4, 5]] + 2 * [[1, 2, 3, 4, 5]] + [[1, 3], [0, 2], [0]])
        uses.append({"start": start, "work": [e if e == "-" else e + str(rng.choice(ticks)) for e in (rng.choice(ends) for _ in range(n))]})
        start += rng.choice([0, 1, 2, 4, 6])
    return {"settled": rng.random() < 0.6, "makes": "".join(rng.choice("aapptc") for _ in range(n)), "uses": uses}


def line(c):
    return " ; ".join(["%s %s" % ("settled" if c["settled"] else "plain", c["makes"])] + [" ".join([str(u["start"])] + u["work"]) for u in c["uses"]])


def python_case(module, c, how="alone"):
    """Per use the outcome and the work that finished, and what is wrong with the case as a whole. `how`:
    "busy" keeps the loop from looking until all the work is due; "given up" cancels each use as soon as
    what ends at its start has ended. Only "refused" when the race cannot be made."""
    called, ended, out = ([[] for _ in c["uses"]] for _ in range(3))
    errors, reported = {}, []

    async def play(loop):
        loop.set_exception_handler(lambda _, said: reported.append(said["message"]))

        def function(i, make):
            def end(u):
                work = c["uses"][u]["work"][i]
                ended[u].append((i, "%s%d@%s" % (work[:2], i, loop.now - c["uses"][u]["start"])))
                if work.startswith("er"):
                    errors[u, i] = (asyncio.CancelledError if make == "c" else ValueError)(i)
                    raise errors[u, i]
                return i

            async def wait(u):
                work = c["uses"][u]["work"][i]
                if work == "-":
                    await loop.create_future()
                if work[2:] != "0":
                    await asyncio.sleep(int(work[2:]) * TICK_MS / 1000)
                return end(u)

            def plain(u):
                called[u].append((i, loop.now))
                return end(u) if c["uses"][u]["work"][i][2:] == "0" else wait(u)

            def task(u):
                called[u].append((i, loop.now))
                return asyncio.ensure_future(wait(u))

            async def coroutine(u):
                called[u].append((i, loop.now))
                return await wait(u)
            return {"p": plain, "t": coroutine if how == "busy" else task}.get(make, coroutine)

        async def use(u):
            try:
                shown = "ok%d" % await raced(u)
            except (ValueError, asyncio.CancelledError) as e:
                shown = "er%s" % e.args if errors.get((u, *e.args)) is e else repr(e)
            out[u].append("%s@%s" % (shown, loop.now - c["uses"][u]["start"]))

        try:
            raced = (module.race_settled if c["settled"] else module.race)(*[function(i, m) for i, m in enumerate(c["makes"])])
        except TypeError:
            return "refused"
        tasks = []
        for u, x in enumerate(c["uses"]):
            await loop.at(x["start"])
            tasks.append(asyncio.ensure_future(use(u)))
            if how != "alone":
                await loop.settle()
            if how == "busy":
                loop._now_s += 20 * TICK_MS / 1000
            if how == "given up":
                tasks[-1].cancel()
        await loop.at(c["uses"][-1]["start"] + 20)  # all that finishes has finished
        tasks.clear()
        errors.clear()  # through its traceback an error holds the tasks it passed
        gc.collect()  # a failure nobody read is reported when its task is thrown away
        said = "".join(" reported: " + r for r in reported)
        if all(out):  # a race that never ends may hold what has ended
            kept = sum(isinstance(o, asyncio.Task) and o.done() for o in gc.get_objects())
            said += " %d ended tasks still held" % kept if kept else ""
        works = []
        for u, x in enumerate(c["uses"]):
            fault = "" if sorted(called[u]) == [(i, x["start"]) for i in range(len(c["makes"]))] else " called %s" % called[u]
            works.append(" ".join(w for _, w in sorted(ended[u])) + fault)
        return [" ".join(o) or "-" for o in out], works, said
    return run(play)


def run_python(cases):
    module, rows = python_brick(1, "race"), []
    gc.collect()
    gc.freeze()
    for c in cases:
        got = python_case(module, c)
        if got == "refused":
            rows.append(got)
            continue
        out, works, said = got
        row = " ; ".join("%s | %s" % x for x in zip(out, works)) + said
        out, _, said = python_case(module, c, "busy")
        for u, use in enumerate(c["uses"]):
            if out[u].partition("@")[0] not in [answer.partition("@")[0] for answer in use["either"]]:
                said += " use %d: %s" % (u, out[u])
        row += " busy:" + said if said else ""
        _, works, said = python_case(module, c, "given up")
        for u, use in enumerate(c["uses"]):
            if works[u] != use["finished"]:
                said += " use %d: %s" % (u, works[u])
        rows.append(row + (" given up:" + said if said else ""))
    gc.unfreeze()
    return rows


def run_lunna(cases):
    model = lunna_model(1, "race")
    race, settled, earliest, latest, finished, successes, failures, done, fails = map(
        model, "race race_settled earliest latest finished successes failures done fails".split())

    def show(r, t):
        return "%s%d@%d" % ("ok" if r["ok"] else "er", r["value"], t)

    def use(c, work):
        runs = tuple(None if w == "-" else (done if w.startswith("ok") else fails)(int(w[2:]), i) for i, w in enumerate(work))
        r = (settled if c["settled"] else race)(runs)
        all_ = finished(runs)
        w = r and (earliest(all_) if not c["settled"] else earliest(successes(runs)) if r["ok"] else latest(failures(runs)))
        return "%s | %s" % (show(r, w["at"]) if r else "-", " ".join(show(x, x["at"]) for x in all_))
    return [" ; ".join(use(c, u["work"]) for u in c["uses"]) if c["makes"] else None for c in cases]


def ties(rows, allowed):
    """The rows with every answer a tie may have written as the definition's own, and how many were not."""
    out, other = [], 0
    for row, uses in zip(rows, allowed):
        parts = row.split(" ; ") if row else []
        for u, answers in enumerate(uses if len(parts) == len(uses) else []):
            got, bar, rest = parts[u].partition(" | ")
            if got in answers[1:]:
                other += 1
                parts[u] = answers[0] + bar + rest
        out.append(" ; ".join(parts) if row else row)
    return out, other


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261225)
    cases = [some_case(rng) for _ in range(n)]
    lines = [line(c) for c in cases]
    rows = [[use.partition(" | ") for use in row.split(" ; ")] for row in lean_rows("RaceDiff", lines)]
    allowed = [[answers.split("/") for answers, _, _ in uses] for uses in rows]
    for c, uses, row in zip(cases, allowed, rows):
        for u, answers, (_, _, finished) in zip(c["uses"], uses, row):
            u["either"], u["finished"] = answers, finished
    if any(uses != [["-"]] for c, uses in zip(cases, allowed) if not c["makes"]):
        sys.exit("the definitions gave a race of no functions an outcome")
    want = [" ; ".join(a[0] + " | " + finished for a, (_, _, finished) in zip(uses, row)) if c["makes"] else "refused"
            for c, uses, row in zip(cases, allowed, rows)]
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_json(["npx", "tsx", os.path.join(ROOT, "scripts", "race_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_json(["go", "run", "."], os.path.join(ROOT, "scripts", "race_diff_go"), cases)
    if shutil.which("cargo"):
        langs["rust"] = rust_example("uncode-level1", "race_diff", "".join(x + "\n" for x in lines)).splitlines()
    notes, tied = {}, sum(len(answers) > 1 for uses in allowed for answers in uses)
    for lang in langs:
        langs[lang], other = ties(langs[lang], allowed)
        notes[lang] = "%d ties" % tied + (", %d of them won by another of the tied" % other if other else "")
    langs["lunna (model)"] = run_lunna(cases)  # a model: its ties must go as the definition's do
    sys.exit(1 if report(langs, want, lines.__getitem__, lambda lang: notes.get(lang, ""), skipped=True) else 0)


if __name__ == "__main__":
    main()
