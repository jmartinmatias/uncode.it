"""Compare throttle with its Lean definition, on random cases.

The rules of throttle (proofs/lean/Uncode/Level1.lean: two firings are never closer than the interval;
with trailing, the last call inside it fires when it ends and opens the next; cancel drops the waiting
call and does not open the gate; it never fires more often than it was called) are about `throttleRun`
and `tCalls`, on histories in time order (`tOrdered`). This runs those definitions, through Lean's
interpreter (proofs/lean/diff/ThrottleDiff.lean), beside the real throttle in Python, TypeScript and
Go, whose function writes down when it ran and with what, and beside the models in Rust and lunna.
Compared: every firing, in order, with its argument and its instant; whether it came before its own
call was over, which only a call that fires at once does (`tApply`); and the number of calls. For the
two models also when the open interval ends, after each event (`tStep`).
Not a proof that the code is right: a check that they agree on every case tried.

    python3 scripts/throttle_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present

A case is an interval of 0 to 5 steps, all four modes, and 1 to 10 calls and cancels 0 to 7 steps
apart, so many fall exactly on the end of an interval. A step is two instants. The clocks are moved by
hand: those of scripts/diff_clock.py in Python and TypeScript, and in Go scripts/throttle_diff_go/hand,
which takes the place of the package `time` in a copy of the throttle where only that import differs.

- While it runs, the function may call the throttled function again, cancel, do both, or throw. What
  it does is an event of the history like any other, at the instant of the firing. A throw is nothing
  to the model: the history goes on as if it had not been. Every error must come out of the throttle,
  to the caller or to whoever runs the timers; the drivers count those that do not.
- When an event meets the very end of an interval, the timer comes first, as in the model. In two
  cases of five the event comes first, and never with an interval of 0. A call must then give the same
  answer: the waiting call goes first. A cancel then drops the waiting call, so the model is given it
  at the instant before: that is what the odd ones are for. In Python and Go such a timer has started
  already and can no longer be stopped: it runs after the event, and must do nothing.
- A timer may be late. At the end of half of the intervals the clock that the throttle reads runs on
  while no timer runs. The waiting call must then count its interval from when it runs. The instants
  compared are those of the timers, so a late firing has the instant it was due.
- A timer may be early. In three cases of ten the timers of Python and TypeScript come a little too
  soon, when they have more than that to wait, and the throttle must wait out the rest. Go's timers are
  never early.
- In one case of ten a step is ten million times as long, so that the interval (when it is not 0) is
  almost 29 days or more, which one JavaScript timer cannot hold.
- In two of three cases with leading and an interval above 0 the function takes time, in Python and Go:
  half an instant, or the interval less half an instant, so that calls and cancels come while it runs.
  Python counts the interval from the function's end, so it is given only what the function leaves of
  it; Go counts from the start (see SPEC.md). Without leading a call that does not run opens an interval
  too, and Python's would then be too short. In TypeScript nothing else happens while a function runs;
  what a slow one leaves behind is late timers.
- Every call has two arguments and both must arrive. In Go the caller writes over its slice at once.
- The drivers count the timers of the throttle that are still to come: never two, none without trailing,
  none after a cancel. A timer left behind is a thread in Python and keeps a Node program from ending.

Left out, because the model has no word for them: a function that takes longer than the interval in Go,
where the next run may start before the last one is over; two threads at once; and an interval that is
endless, below zero or no number, which the throttle's own tests cover where a language can have one.
"""
import faulthandler
import json
import os
import random
import shutil
import sys
import tempfile

from diff_clock import TICK_MS, HandClock
from diff_common import ROOT, fresh_python, lean_rows, lunna_model, report, run_json, rust_example

HALF = TICK_MS / 2000  # half an instant, in seconds
GO = os.path.join(ROOT, "scripts", "throttle_diff_go")
GO_THROTTLE = os.path.join(ROOT, "implementations", "go", "level-1", "throttle", "throttle.go")


def some_case(rng):
    first = rng.random() < 0.4
    long = not first and rng.random() < 0.17
    d, t, events = rng.randint(1 if first else 0, 5), 0, []
    for n in range(rng.randint(1, 10)):
        t += rng.choice([0, 1, 1, 2, 3, d, d, d + 2])
        kind = rng.choice("ccccx")
        events.append([kind, t, n, rng.choice("-----cxb!") if kind == "c" else ""])
    unit = 20000000 if long else 2
    leading, trailing = rng.choice([(True, False), (True, True), (True, True), (False, True), (False, True), (False, False)])
    return {"d": d * unit, "leading": leading, "trailing": trailing, "first": first, "takes": rng.choice([0, 0.5, d * unit - 0.5]) if leading and d else 0,
            "events": [[k, t * unit, n, m] for k, t, n, m in events], "early": rng.random() < 0.3}


def late_timers(rng, d, ends):
    """At the end of half of the intervals: that instant, and by how many instants the timers are late.
    Only there: in the middle of an interval the clock and its timer must agree on what is left of it."""
    return [[at, rng.choice([1, d, 2 * d + 1])] for at in sorted({int(e) for e in ends.split() if e != "-"}) if rng.random() < 0.5]


def line(c):
    words, called = [], set()
    for kind, t, n, mark in c["events"]:
        if kind == "c":
            called.add(t)
            words.append("c%d:%d:%s" % (t, n, mark))
        else:  # a call has already let the waiting call go
            words.append("x%d" % (t - 1 if c["first"] and t > 0 and t not in called else t))
    return "%d %d %d %d ; %s" % (c["leading"], c["trailing"], c["first"], c["d"], " ".join(words))


class StartedClock(HandClock):
    """A timer that is due has started: `cancel` comes too late for it, and its function still runs.
    With `early` a timer comes half an instant too soon, when it has more than that to wait. The timers
    of the throttle are counted; `event_timer` makes those that play a case."""

    def __init__(self, most, early):
        super().__init__()
        self.most, self.spare, self.timers, self.event_timer = most, 0, [], self.threading.Timer
        clock = self

        class Timer(self.event_timer):
            def start(self):
                self.interval -= HALF if early and self.interval > HALF else 0
                self.due = clock.now_s + max(0.0, self.interval)
                clock.timers.append(self)
                super().start()
                clock.spare += clock.to_come() > clock.most

            def cancel(self):
                if clock.now_s < self.due:
                    super().cancel()

        self.threading.Timer = Timer

    def to_come(self):
        return sum(t.due > self.now_s and t.is_alive() for t in self.timers)


class Thrown(Exception):
    pass


def run_python(cases):
    faulthandler.dump_traceback_later(60, exit=True)  # a throttle that waits for its own lock would hang here
    module, out = fresh_python(1, "throttle"), []
    for c in cases:
        clock, fired, calls = StartedClock(int(c["trailing"]), c["early"]), [], []
        clock.install(module)
        clock.time.monotonic = lambda: clock.now_s + sum(by for at, by in c["late"] if at <= clock.now) * TICK_MS / 1000
        marks = {n: mark for _, _, n, mark in c["events"]}
        back, lost = set(), set()  # the calls that are over, and the errors that have come out nowhere yet

        def fn(a, twice=None):
            fired.append("%d%s%s@%s" % (a, "" if twice == 2 * a else "?", "" if a in back else "+", clock.now))
            mark = marks.get(a, "")
            if mark in ("x", "b"):
                cancel()
            if mark in ("c", "b"):
                call(a + 100)
            if c["takes"]:
                clock.time.sleep(c["takes"] * TICK_MS / 1000)
            if mark == "!":
                lost.add(a)
                raise Thrown(a)

        def call(a):
            calls.append(a)
            try:
                f(a, twice=2 * a)
            finally:
                back.add(a)

        def cancel():
            f.cancel()
            clock.spare += clock.to_come()

        def threw(step, *args):
            """Do `step`, and say whether an error of the function came out of it."""
            try:
                step(*args)
                return False
            except Thrown as e:
                lost.discard(e.args[0])
                return True

        def play(kind, a):
            threw(call, a) if kind == "c" else cancel()

        f = module.throttle(fn, (c["d"] - c["takes"]) * TICK_MS, trailing=c["trailing"], leading=c["leading"])
        if c["first"]:  # timers set before any other, so of two that are due at once they come first
            for kind, t, a, _ in c["events"]:
                clock.event_timer(t * TICK_MS / 1000, play, (kind, a)).start()
        else:
            for kind, t, a, _ in c["events"]:
                while threw(clock.run_to, t):
                    pass
                play(kind, a)
        while threw(clock.run_out):
            pass
        out.append("%s of %d" % (" ".join(fired) or "-", len(calls)) + (", %d errors never came out" % len(lost) if lost else "")
                   + (", %d timers too many" % clock.spare if clock.spare else ""))
    faulthandler.cancel_dump_traceback_later()
    return out


def run_go(cases):
    """The Go throttle, built with scripts/throttle_diff_go/hand in the place of `time`."""
    with open(GO_THROTTLE, encoding="utf-8") as f:
        source = f.read()
    if source.count('\t"time"\n') != 1:
        sys.exit("the Go throttle does not import time as this script expects")
    with tempfile.TemporaryDirectory() as tmp:
        changed, overlay = os.path.join(tmp, "throttle.go"), os.path.join(tmp, "overlay.json")
        with open(changed, "w", encoding="utf-8") as f:
            f.write(source.replace('\t"time"\n', '\ttime "github.com/jmartinmatias/uncode.it/scripts/throttle_diff_go/hand"\n'))
        with open(overlay, "w", encoding="utf-8") as f:
            json.dump({"Replace": {GO_THROTTLE: changed}}, f)
        return run_json(["go", "run", "-overlay", overlay, "."], GO, cases)


def models_agree(answers, ends):
    """A model's answers, with its interval ends told only where they are not Lean's."""
    return [a if mine == lean else "%s, intervals end at %s, in Lean at %s" % (a, mine, lean) for (a, mine), lean in zip(answers, ends)]


def run_lunna(cases, histories):
    model = lunna_model(1, "throttle")
    run, settle, apply, calls_in, out = model("run"), model("settle"), model("apply"), model("calls_in"), []
    for c, history in zip(cases, histories):
        events = tuple({"at": int(t), "arg": int(a), "kind": "call"} if a else {"at": int(t), "kind": "cancel"}
                       for t, _, a in (w[1:].partition(":") for w in history.split()))
        s, ends, at_once = {"has": False, "out": (), "pending": None, "timer": None}, [], []
        for ev in events:
            settled = settle(c["d"], s, ev["at"])
            s = apply(c["leading"], c["trailing"], c["d"], settled, ev)
            at_once += s["out"][len(settled["out"]):]
            ends.append("-" if s["timer"] is None else str(s["timer"]))
        fired = ["%d%s@%d" % (x["arg"], "+" if x in at_once else "", x["at"]) for x in run(c["leading"], c["trailing"], c["d"], events)]
        out.append(("%s of %d" % (" ".join(fired) or "-", calls_in(events)), " ".join(ends)))
    return out


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261225)
    cases = [some_case(rng) for _ in range(n)]
    lines = [line(c) for c in cases]
    rows = [r.split(" ; ") for r in lean_rows("ThrottleDiff", lines)]
    for text, row in zip(lines, rows):
        if len(row) != 3:
            sys.exit("lean says %r of the case %s" % (row[0], text))
    want, ends, histories = zip(*rows)
    for c, e in zip(cases, ends):
        c["late"] = late_timers(rng, c["d"], e)
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_json(["npx", "tsx", os.path.join(ROOT, "scripts", "throttle_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_go(cases)
    if shutil.which("cargo"):
        told = "".join("%d %d %d ; %s\n" % (c["leading"], c["trailing"], c["d"], h) for c, h in zip(cases, histories))
        langs["rust (model)"] = models_agree([r.split(" ; ") for r in rust_example("uncode-level1", "throttle_diff", told).splitlines()], ends)
    langs["lunna (model)"] = models_agree(run_lunna(cases, histories), ends)
    report(want, langs, lines, sum(len(h.split()) for h in histories))


if __name__ == "__main__":
    main()
