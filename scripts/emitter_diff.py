"""Compare the emitter with its Lean definitions, on random cases.

The rules of the emitter (proofs/lean/Uncode/Level2.lean: an emit tells the listeners of its event, in
the order they subscribed, and nobody else; a once-only listener is gone afterwards; one that was taken
out is never told again, and nobody else notices; a listener of every event is told each event once,
after the listeners of that event) are about `eOn`, `eOff`, `eCalled`, `eAfter`, `eCalledAll` and
`wCalled`. This runs those definitions, through Lean's interpreter (proofs/lean/diff/EmitterDiff.lean),
beside the real emitter in Python (`emit`, that of `TypedEmitter`, and `emit_async` with listeners that
wait), TypeScript and Go, and beside the models in Rust and lunna. Compared: every call in order, with its
data and, for a listener of every event, the name of the event; every count, asked from outside and by a listener; every
error the emitter reports, and when; and who is left at the end, shown by emitting every event twice.
Not a proof that the code is right: a check that they agree on every case tried.

    python3 scripts/emitter_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present

A case is 1 to 7 subscriptions, some for once, some of the same function twice, some to every event, and 2
to 10 steps after them: subscribe, unsubscribe (twice, or before there is anything to take out, too), take
out a function or everyone, count, emit with data, with null or with none. In a quarter of the cases
everyone is then taken out and the emitter is used again, with the old unsubscribe functions at hand. Every
case ends by counting who listens to each event it uses. In about seven cases of ten the listeners do such
steps themselves while they are being told, and emit from inside, up to 3 times each. A quarter of the
listeners throw, whatever else they do, and not all the same kind of error. Python's listeners are functions
and methods; for `emit_async` some are plain, some are coroutine functions and some hand back a task. In
TypeScript one emitter in three has no `onError`. Go's are closures of one loop, and one method of several
objects that is written again for each `On` and `Off`. Answers are read when all cases are over, so that a
listener told by another case's emitter shows.

What a listener does while it is being told is outside the Lean definitions, and no theorem is about it.
The Lean driver plays it with them all the same: who is told is `eCalled` (or `wCalled`) of the list as it
stood when that emit started, and each step a listener takes is one of the definitions on the list as it
stands. That first half is SPEC.md's choice ("An emit tells those who were subscribed when it started").
The driver adds one rule: a once-only listener is taken out at its own turn, and passed over if an emit
from inside has told it already. SPEC.md says "Listen once, then auto-unsubscribe"; that this happens at
its own turn, and not as the emit starts, is how Python, TypeScript and Go do it, and the spec does not say.

Not every language can be given every case (the number left out is printed):
- TypeScript and the Rust model have no listener of every event.
- In Python a listener of every event cannot be for once, be counted, or be taken out by its function. In
  Go it can, and Go is asked to.
- In Go whoever listens to the event called "*" listens to every event, so that event has no listeners of
  its own there; and `Once` gives no unsubscribe function, so a case that calls one is not Go's.
- The models take every once-only listener of an event out as the emit starts, as `eAfter` does. That can
  be told apart from the code only when a listener does something: a case with both is not given to them.
Go tells nobody of a listener's panic, and TypeScript nobody without `onError`: there the listener writes it
down itself. No data and null count as the same to a listener of every event.

Left out, and a user can meet each of them:
- Emits that overlap (two tasks, two goroutines).
- Python: a listener of `emit_async` that waits for work that was cancelled. The CancelledError comes out of
  `emit_async` and the listeners after it are not told.
- TypeScript: a listener that is an async function and fails. `onError` is not told, and Node ends the program.
- Go: `Off` with a function made anew (a closure, a method of a plain value or of an interface). It takes
  out nobody; SPEC.md says so.
"""
import asyncio
import logging
import os
import random
import shutil
import sys

from diff_common import ROOT, lean_rows, lunna_model, python_brick, report, run_json, rust_example

# The events, by number. "*" is an event like any other in Python and TypeScript; the last is never listened to.
NAMES = ["a", "", "__proto__", "*", "nobody"]


# -- cases ---------------------------------------------------------------------------------------------

def some_steps(rng, c, kinds, how_many, start=(), f=None):
    """Steps of the kinds given. c: what the case may use ("off once": the unsubscribe function of a
    once-only listener, which Go does not give); start: the subscriptions it begins with; f: the listener
    whose steps these are, None for the steps made from outside."""
    steps = []
    for k in rng.choices(kinds, k=how_many):
        if k == "1" and not c["once"]:
            k = "+"
        g, e = rng.randrange(c["functions"]), rng.choice(c["events"])
        if k in "+1" and rng.random() < {"+": c["every"], "1": c["every"] * c["go"] / 2}[k] or k in "xX?" and rng.random() < 0.3 * c["go"]:
            e = "*"
        if k == "-":
            some = [i for i, s in enumerate(start) if s[0] == "+" or c["off once"]] + [len(start), len(start) + 1]
            own = [i for i in some[:-2] if start[i][1] == str(f)]
            steps.append("-%d" % rng.choice(own if own and rng.random() < 0.3 else some))
        elif k == "x" and rng.random() < 0.7 and (c["go"] or "*" not in start[0]):
            steps.append("x" + start[0][1:])
        elif k in "+1x":
            steps.append("%s%d%s" % (k, g, e))
        elif k == "C":
            steps.append(k)
        elif k == ">":
            steps.append("%s%d" % (rng.choice(">>>>>~0"), rng.choice(c["events"] + [c["other"]])))
        else:
            steps.append("%s%s" % (k, e))
    return steps


def some_case(rng):
    busy, wild = rng.random() < 0.75, rng.random() < 0.4
    c = {"functions": rng.randint(2, 6), "once": rng.random() < 0.75, "off once": rng.random() < 0.5,
         "every": 0.5 * wild, "go": wild and rng.random() < 0.25,
         "events": [0, 0, 0, 0, 1, 1, 2], "other": rng.choice([3, 4])}
    if not c["go"] and rng.random() < 0.15:
        c["events"].append(3)  # some listen to the event called "*"
    start = some_steps(rng, c, "+++11", rng.randint(1, 7))
    scripts, budgets = [], []
    for f in range(c["functions"]):
        steps = some_steps(rng, c, ">>>>>>>>>>++++1111--------xxxXC????", rng.randint(1, 3), start, f) if busy and rng.random() < 0.7 else []
        if rng.random() < 0.25:
            steps.append("!")
        scripts.append(steps)
        budgets.append(99 if steps in ([], ["!"]) else rng.randint(1, 3))
    ops = some_steps(rng, c, ">" * 28 + "++++++111111---------xxxxxxxxXXXXX????C", rng.randint(2, 10), start)
    if rng.random() < 0.25:  # used again after everyone was taken out, with the old unsubscribe functions at hand
        ops += ["C"] + some_steps(rng, c, "+++1", rng.randint(1, 4)) + some_steps(rng, c, "-->", rng.randint(2, 4), start[:1])
    ops += ["?%d" % e for e in (0, 1, 2, 4)] + ["?3"] * (3 in c["events"]) + ["?*"] * c["go"]
    return {"wild": wild, "budgets": budgets, "scripts": scripts, "ops": start + ops}


def line(c):
    return "%d ; %s ; %s ; %s" % (c["wild"], " ".join(map(str, c["budgets"])), "|".join(" ".join(s) for s in c["scripts"]), " ".join(c["ops"]))


def steps_of(c):
    return c["ops"] + [s for script in c["scripts"] for s in script]


def is_busy(c):
    return any(s != "!" for script in c["scripts"] for s in script)


def for_python(c):
    """Python's listener of every event (on_any) is never for once, and is taken out only by its own
    unsubscribe function or with everyone."""
    return not any(s in ("X*", "?*") or s[0] in "1x" and s[2] == "*" for s in steps_of(c))


def for_typescript(c):
    return not any("*" in s for s in steps_of(c))  # it has no listener of every event


def for_go(c):
    """In Go whoever listens to the event called "*" listens to every event."""
    return not any(s[0] in "+1x" and s[2] == "3" or s in ("X3", "?3") for s in steps_of(c))


def for_models(c):
    """The models take every once-only listener out as the emit starts, the code each at its turn."""
    return not (is_busy(c) and any(s[0] == "1" for s in steps_of(c)))


# -- playing a case in Python --------------------------------------------------------------------------

ERRORS = [RuntimeError, ValueError, KeyError, TypeError, OSError, ZeroDivisionError]  # function f throws the f-th


class PythonEmitter:
    def __init__(self, module, waits, typed=False):
        self.m, self.waits, self.turn = module, waits, 0
        self.e = module.AsyncEmitter() if waits else module.TypedEmitter({name: int for name in NAMES}) if typed else module.emitter()

    def spec(self):
        """Every other time the functions the spec names, and between them the methods."""
        self.turn += 1
        return self.turn % 2

    def on(self, e, handler, once):
        if e == "*":
            return self.e.on_any(handler)
        if once:
            return self.m.once(self.e, NAMES[e], handler) if self.spec() else self.e.once(NAMES[e], handler)
        return self.m.on(self.e, NAMES[e], handler) if self.spec() else self.e.on(NAMES[e], handler)

    def off(self, e, handler=None):
        if handler is None and self.spec():
            self.e.remove_all_listeners(NAMES[e])
        else:
            self.e.off(NAMES[e], handler)

    def clear(self):
        self.e.remove_all_listeners()

    def count(self, e):
        n, listed = {name: self.e.listener_count(name) for name in NAMES}, self.e.list_events()
        return n[NAMES[e]] if sorted(listed) == sorted(name for name in n if n[name]) else "%d, but listed are %s" % (n[NAMES[e]], listed)

    def emit(self, e, *data):
        if self.waits:
            return self.e.emit_async(NAMES[e], *data)
        return self.m.emit(self.e, NAMES[e], *data) if self.spec() else self.e.emit(NAMES[e], *data)


class LunnaEmitter:
    """The lunna model holds no state and calls nobody: it says who is told and who is left."""

    def __init__(self, fn, wild, told):
        self.fn, self.wild, self.told, self.s, self.made = fn, wild, told, (), []

    def key(self, e):
        return "any" if e == "*" else e

    def on(self, e, handler, once):
        i = len(self.made)
        self.made.append(handler)
        self.s = self.fn("e_on")(self.s, self.fn("listener")(i, self.key(e), once))
        return lambda: self.take_out([i])

    def take_out(self, ids):
        for i in ids:
            self.s = self.fn("e_off")(self.s, i)

    def off(self, e, handler=None):
        self.take_out([i for i in self.fn("called")(self.s, self.key(e)) if handler in (None, self.made[i])])

    def clear(self):
        self.s = ()

    def count(self, e):
        return len(self.fn("called")(self.s, self.key(e)))

    def emit(self, e, *data):
        ids = self.fn("w_called" if self.wild else "called")(self.s, e)
        every = self.fn("called")(self.s, "any")
        self.s = self.fn("after")(self.s, e)
        if self.wild:
            self.s = self.fn("after")(self.s, "any")
        for i in ids:
            d = data[0] if data else None
            try:
                if i in every:
                    self.made[i]({"event": NAMES[e], "data": d})
                else:
                    self.made[i](*data)
            except Exception as err:
                self.told(err)

    def emit_all(self, events):
        """Emit them one after the other, with the function the model has for that (it knows no listener of every event)."""
        for i in self.fn("called_all")(self.s, tuple(events)):
            self.made[i](None)


class Person:
    """Someone whose method listens: Python makes a new method object each time it is asked for."""

    def __init__(self, hear):
        self.hear = hear

    def listen(self, *args):
        return self.hear(*args)


class Play:
    def __init__(self, c, make, waits=False):
        self.c, self.out, self.left, self.offs = c, [], list(c["budgets"]), []
        self.emits, self.now, self.called = 0, [], None
        self.plain = [self.hearing(f, waits) for f in range(len(c["scripts"]))]
        self.people = [Person(hear) for hear in self.plain]
        self.e = make(self)

    def handler(self, f):
        return self.people[f].listen if f % 2 else self.plain[f]

    def hearing(self, f, waits):
        """Listener function f. With `waits` it is a coroutine function, or one that hands back a task, or,
        when it emits nothing itself, a plain function that gives nothing to wait for."""
        def hear(*args):
            for step in self.hear(f, args):
                self.step(step)

        async def hear_and_wait(*args):
            for step in self.hear(f, args):
                await asyncio.sleep(0)
                out = self.step(step)
                if out is not None:
                    await out

        def hear_in_a_task(*args):
            return asyncio.ensure_future(hear_and_wait(*args))

        if not waits or f % 3 and not any(step[0] in ">~0" for step in self.c["scripts"][f]):
            return hear
        return hear_in_a_task if f in (2, 4) else hear_and_wait

    def hear(self, f, args):
        """Function f was called: write it down, give the steps of its script one by one, or throw."""
        if self.called is not None:
            self.called.append(f)
            return
        self.out.append("%d%s" % (f, self.show(args)))
        if self.left[f]:
            self.left[f] -= 1
            for step in self.c["scripts"][f]:
                if step == "!":
                    raise ERRORS[f](f)
                yield step

    def show(self, args):
        if not args:
            return "=n"
        if isinstance(args[0], dict):  # what a listener of every event is given
            e, d = args[0]["event"], args[0]["data"]
            args[0].clear()  # it is this listener's own: the next one is given another
            return "*%d=%s" % (NAMES.index(e), "n" if d is None else d)
        return "=%s" % ("z" if args[0] is None else args[0])

    def failed(self, err, event=None):
        """The emitter said that a listener failed and, for a listener of one event, at which event."""
        right = event is None or event == NAMES[self.now[-1]]
        self.out.append("!%s" % err if right else "!%s at %s" % (err, event))

    def step(self, step):
        """One step. When there is something to wait for, it is given back."""
        k, e = step[0], step[-1] if step[-1] in "*C" else int(step[-1])
        if k in "+1":
            self.offs.append(self.e.on(e, self.handler(int(step[1])), k == "1"))
        elif k == "-":
            if int(step[1:]) < len(self.offs):
                self.offs[int(step[1:])]()
        elif k == "x":
            self.e.off(e, self.handler(int(step[1])))
        elif k == "X":
            self.e.off(e)
        elif k == "C":
            self.e.clear()
        elif k == "?":
            self.out.append("?%s=%s" % (e, self.e.count(e)))
        else:
            self.emits += 1
            return self.emit(e, *{">": (self.emits - 1,), "~": (), "0": (None,)}[k])

    def emit(self, e, *data):
        self.now.append(e)
        out = self.e.emit(e, *data)
        if out is not None:
            return self.wait(out)
        self.now.pop()

    async def wait(self, out):
        await out
        self.now.pop()

    async def run(self):
        for step in self.c["ops"]:
            out = self.step(step)
            if out is not None:
                await out
        self.called = []  # from here on nobody does anything: who is called, and no more
        everything = list(range(len(NAMES))) * 2
        if isinstance(self.e, LunnaEmitter) and not self.c["wild"]:
            self.e.emit_all(everything)
            return
        for e in everything:
            out = self.emit(e, None)
            if out is not None:
                await out

    def answer(self):
        """Asked for when every case is over: a listener told by the emitter of a later case shows."""
        return " ".join(self.out) + " / " + " ".join(map(str, self.called))


def play_all(plays):
    """Play them one after the other; None stays None."""
    async def all_of_them():
        for play in plays:
            if play:
                Play.current = play
                await play.run()
    asyncio.run(all_of_them())
    return [play.answer() if play else None for play in plays]


def run_python(cases, waits, typed=False):
    module = python_brick(2, "emitter")

    class Log(logging.Handler):
        def emit(self, record):
            Play.current.failed(record.args[-1], *record.args[:-1])

    module.logger.propagate = False
    module.logger.handlers = [Log()]

    return play_all([Play(c, lambda p: PythonEmitter(module, waits, typed), waits) if for_python(c) else None for c in cases])


def run_lunna(cases):
    fn = lunna_model(2, "emitter")
    return play_all([Play(c, lambda p, c=c: LunnaEmitter(fn, c["wild"], p.failed)) if for_models(c) else None for c in cases])


# -- the rest ------------------------------------------------------------------------------------------

def some_of(cases, given, run):
    """Run the cases it can be given; None for the others."""
    rows = iter(run([c for c in cases if given(c)]))
    return [next(rows) if given(c) else None for c in cases]


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261225)
    cases = [some_case(rng) for _ in range(n)]
    lines = [line(c) for c in cases]
    langs = {"python": run_python(cases, False), "python (typed)": run_python(cases, False, typed=True), "python (async)": run_python(cases, True)}
    if shutil.which("node"):
        langs["typescript"] = some_of(cases, for_typescript, lambda cs: run_json(["npx", "tsx", os.path.join(ROOT, "scripts", "emitter_diff_ts.ts")], ROOT, cs))
    if shutil.which("go"):
        langs["go"] = some_of(cases, for_go, lambda cs: run_json(["go", "run", "."], os.path.join(ROOT, "scripts", "emitter_diff_go"), cs))
    if shutil.which("cargo"):
        langs["rust (model)"] = some_of(cases, lambda c: for_typescript(c) and for_models(c), lambda cs: rust_example(
            "uncode-level2", "emitter_diff", "".join(line(c) + "\n" for c in cs)).splitlines())
    langs["lunna (model)"] = run_lunna(cases)
    want = lean_rows("EmitterDiff", lines)
    said = {lang: sum(len(w.split()) - 1 for w, g in zip(want, got) if g is not None) for lang, got in langs.items()}
    sys.exit(1 if report(langs, want, lines.__getitem__, lambda lang: "%d calls, counts and errors" % said[lang], skipped=True) else 0)


if __name__ == "__main__":
    main()
