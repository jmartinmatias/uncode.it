"""Compare retry with its Lean definitions, on random cases.

The rules of retry (proofs/lean/Uncode/Level1.lean: at least one attempt and never more than the limit;
what comes out is the last attempt's; every earlier attempt failed with an error worth another; an error
comes out only when the attempts ran out or the caller said stop; one wait between two attempts, none
after the last, each as long as its strategy says) are about `retryFrom` and `retryRun`, `waitAfter` and
`waits`. This runs those definitions, through Lean's interpreter (proofs/lean/diff/RetryDiff.lean), beside
the real retry: Python's `retry`, its four helpers and `retry_async`, TypeScript's `retry`, Go's `Retry`
and `RetryWithContext`, and the models in Rust and lunna. The whole story of each use must be the same, in
order: every attempt, every question to `shouldRetry` and every note to `onRetry` with its error and its
number, every wait, how long it is and that it comes after the note, no wait before the first attempt and
nothing after the end, and which result or error comes out.
Not a proof that the code is right: a check that they agree on every case tried.

    python3 scripts/retry_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present

A case is one set of options and 1 to 3 uses of it, which overlap where the language can. The limit is
-3 to 6, now and then 51 to 58 with no wait; the base delay is -5 to 3 ticks, now and then 29 days, or one
tick that doubles up to 2^32. An attempt gives an error or a result of its own number, or a result that is
nothing (None, undefined), and takes 0 to 2 ticks; the wait is counted from its end. The caller refuses
some errors, or all from some attempt on. Any option may be left out, and in Python and TypeScript the
limit may be NaN: Lean is then given the default the spec names (3 attempts, 1000 ms = 8 ticks,
exponential), since it knows none. Some cases give no options at all. In Python the strategy is given as a
member of the enum or by the spec's word for it. The clocks are those of scripts/diff_clock.py: moved by
hand in Python and TypeScript, the real one in Go.

Held to common ground, or left out:
- A limit or a base delay below 0 counts as 0 in Lean, whose numbers start there. The spec says the same.
- Whether `shouldRetry` is asked after the last allowed attempt, where the answer changes nothing: the
  spec does not say. Python and Rust ask, TypeScript and Go do not. That one question is not shown for
  Python and Rust; TypeScript and Go are held to not asking. A user can tell: a `should_retry` that raises
  there replaces the work's error in Python.
- The questions are shown in most cases, not in all, and never for `retry_on_specific_errors`, which
  takes error types: it gets cases where nobody's are shown.
- TypeScript makes at most 50 attempts whatever the limit, as the spec says. Lean knows no cap, so a case
  with a higher limit is run by Lean once more with 50, and TypeScript is held to that answer.
- Go is not given a limit below 1 (there it means the default), nor options without a base delay (there
  it means none): both are in the spec, the first for 0 only. Nor waits too long for a real clock.
- Not in Lean, so not here: a cancelled context, a callback that throws, a limit with a fraction, a
  strategy the spec does not name (Python and TypeScript take it as exponential, Go as fixed).
"""
import asyncio
import os
import random
import shutil
import sys

from diff_clock import TICK_MS, HandClock, run
from diff_common import ROOT, lean_rows, lunna_model, python_brick, report, run_json, rust_example

LONG = 20_000_000  # ticks: 29 days, more than one JavaScript timer holds
TS_CAP = 50  # the most attempts TypeScript makes
LONGEST_IN_GO = 120  # ticks of 16 ms and more


def some_case(rng):
    bare = rng.random() < 0.05
    c = {"limit": None if bare else rng.choice([None, -3, -1, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6]),
         "base": None if bare else rng.choice([None, -5, -1, 0, 1, 1, 1, 2, 2, 2, 3, 3]),
         "backoff": None if bare else rng.choice([None, "fixed", "fixed", "linear", "linear", "exponential"]),
         "should": None, "notes": not bare and rng.random() < 0.5}
    works = rng.choice([0.0, 0.15, 0.15, 0.4])
    if not bare and rng.random() < 0.06:
        c["limit"], c["base"], works = rng.randint(51, 58), 0, 0.01
    elif not bare and rng.random() < 0.06:
        c["base"] = LONG
    elif not bare and rng.random() < 0.05:
        c["limit"], c["base"], c["backoff"], works = rng.randint(33, 34), 1, "exponential", 0.0  # up to 2 ** 32 ticks
    c["nan"] = not bare and c["limit"] is None and rng.random() < 0.5
    allowed = 3 if c["limit"] is None else max(1, c["limit"])
    sizes = [allowed + 1] * rng.randint(1, 3)  # one more than allowed: an attempt too many is seen
    ids = rng.sample(range(sum(sizes)), sum(sizes))
    c["uses"] = [{"start": rng.randint(0, 3),
                  "outs": [{"id": ids.pop(), "ok": rng.random() < works, "took": rng.choice([0, 0, 1, 2])} for _ in range(n)]}
                 for n in sizes]
    if not bare and rng.random() < 0.65:
        errors = [o["id"] for u in c["uses"] for o in u["outs"] if not o["ok"]]
        c["should"] = {"refused": rng.sample(errors, min(len(errors), rng.choice([0, 1, 1, 2, 4]))),
                       "from": rng.choice([0, 0, 0, rng.randint(1, allowed + 1)]), "shown": rng.random() < 0.8}
        if rng.random() < 0.15:  # what `retry_on_specific_errors` can say
            c["backoff"], c["notes"], c["should"]["from"], c["should"]["shown"] = None, False, 0, False
    return c


def filled(c):
    """The limit, the base delay in ticks and the strategy, with the spec's defaults for what is left out."""
    return (3 if c["limit"] is None else c["limit"], 1000 // TICK_MS if c["base"] is None else c["base"], c["backoff"] or "exponential")


def limit_given(c):
    """The limit as Python is given it: nothing when it is left out."""
    return {"max_attempts": float("nan")} if c["nan"] else {} if c["limit"] is None else {"max_attempts": c["limit"]}


def line(c):
    should = c["should"] or {"refused": [], "from": 0, "shown": False}
    marks = ("a" if should["shown"] else "") + ("n" if c["notes"] else "") or "-"
    head = "%d %d %s %s %d %s" % (*filled(c), ",".join(map(str, should["refused"])) or "-", should["from"], marks)
    return " ; ".join([head] + [" ".join("%s%d" % ("v" if o["ok"] else "e", o["id"]) for o in u["outs"]) for u in c["uses"]])


class Fine(ValueError):
    """An error of the work."""


class Finer(Fine):
    """One of its subclasses: `retry_on_specific_errors` is given `Fine` and must take this one too."""


class Refused(ValueError):
    """An error of the work that the caller does not want tried again."""


def worth(o):
    """What an attempt that succeeds gives: its number, or None for every fourth number."""
    return None if o["id"] % 4 == 3 else o["id"]


class Use:
    """What is seen of one use of retry. `ended` is when the last attempt ended, or when the use began."""

    def __init__(self, outs):
        self.outs, self.made, self.ended, self.trace = outs, 0, 0, []

    def say(self, now, said):
        """Time that has gone by since the last attempt ended comes first."""
        self.trace += (["+%s" % (now - self.ended)] if now != self.ended else []) + [said]
        self.ended = now

    def begin(self, now):
        if self.made and now == self.ended:
            self.trace.append("+0")
        self.made += 1
        self.say(now, str(self.made))
        return self.outs[self.made - 1]

    def over(self, now, said):
        self.say(now, "= " + said)

    def result(self, got):
        """The number of the result, if it is the one the last attempt gave."""
        o = self.outs[self.made - 1] if self.made else None
        return "v%s" % (o["id"] if o and o["ok"] and got is None and worth(o) is None else got)


class PythonCase:
    """One case for the Python brick: the uses, the errors and the options. `now()` is the time in ticks."""

    def __init__(self, module, c, by_name, now):
        refused = c["should"]["refused"] if c["should"] else []
        self.uses = [Use(u["outs"]) for u in c["uses"]]
        self.errors = {o["id"]: (Refused if o["id"] in refused else (Fine, Finer)[o["id"] % 2])(o["id"]) for u in c["uses"] for o in u["outs"] if not o["ok"]}
        self.use_of = {o["id"]: use for use in self.uses for o in use.outs}
        given = limit_given(c)
        if c["base"] is not None:
            given["delay_ms"] = c["base"] * TICK_MS
        if c["backoff"] is not None:
            given["backoff"] = c["backoff"] if by_name else module.BackoffStrategy(c["backoff"])
        if c["should"]:
            def should(err, k):
                e = self.number(err)
                if c["should"]["shown"] and k < filled(c)[0]:  # after the last allowed attempt: not shown
                    self.use_of[e].say(now(), "?%d:%d" % (k, e))
                return e not in refused and (c["should"]["from"] == 0 or k < c["should"]["from"])
            given["should_retry"] = should
        if c["notes"]:
            given["on_retry"] = lambda err, k: self.note(now(), k, self.number(err))
        self.options = (module.RetryOptions(**given),) if given else ()

    def note(self, now, k, e):
        self.use_of[e].say(now, "!%s:%s" % (k, e))

    def number(self, err):
        """The number of the error, if it is the very one the work raised."""
        return next(n for n, e in self.errors.items() if e is err)

    def came_out(self, err):
        return next(("e%d" % n for n, e in self.errors.items() if e is err), "another error: %r" % err)

    def show(self):
        return " ; ".join(" ".join(u.trace) for u in self.uses)


def run_python(module, cases, way):
    """`way(module, case, its PythonCase, clock)` gives the function to call with the work, or None: not for this case."""
    out = []
    for i, c in enumerate(cases):
        clock = HandClock().install(module)
        p = PythonCase(module, c, i % 2 == 0, lambda: clock.now)
        call = way(module, c, p, clock)
        for use in p.uses if call else []:
            def operation(use=use):
                o = use.begin(clock.now)
                clock.time.sleep(o["took"] * TICK_MS / 1000)
                use.ended = clock.now
                if o["ok"]:
                    return worth(o)
                raise p.errors[o["id"]]
            use.ended = clock.now
            try:
                said = use.result(call(operation))
            except Exception as err:
                said = p.came_out(err)
            use.over(clock.now, said)
        out.append(p.show() if call else None)
    return out


def plain(module, c, p, clock):
    return lambda operation: module.retry(operation, *p.options)


def helper(module, c, p, clock):
    """The helper that says the same as the options of the case, if one does."""
    delay = {} if c["base"] is None else {"delay_ms": c["base"] * TICK_MS}
    limit = limit_given(c)
    if c["should"] is None and not c["notes"] and c["backoff"] == "fixed":
        return lambda operation: module.retry_with_fixed_delay(operation, **limit, **delay)
    if c["backoff"] not in (None, "exponential"):
        return None
    if c["should"] is None and not c["notes"]:
        return lambda operation: module.retry_with_exponential_backoff(operation, **limit, **{"initial_" + k: v for k, v in delay.items()})
    if c["should"] is None:
        def log(message):  # "Retry attempt 1 failed with Fine: 7"
            words = message.split()
            p.note(clock.now, words[2], int(words[-1]))
        return lambda operation: module.retry_with_logging(operation, **limit, **delay, logger=log)
    if not c["notes"] and not c["should"]["shown"] and c["should"]["from"] == 0:
        return lambda operation: module.retry_on_specific_errors(operation, (Fine,), **limit, **delay)
    return None


def run_python_async(module, cases):
    async def one(loop, p, use, start, as_async):
        async def work(o):
            if o["took"]:
                await asyncio.sleep(o["took"] * TICK_MS / 1000)
            use.ended = loop.now
            if o["ok"]:
                return worth(o)
            raise p.errors[o["id"]]

        async def coroutine():
            return await work(use.begin(loop.now))

        def function():  # returns or raises at once, or hands back a coroutine or a task
            o = use.begin(loop.now)
            if o["took"] or o["id"] % 2:
                return work(o) if o["id"] % 3 else asyncio.ensure_future(work(o))
            use.ended = loop.now
            if o["ok"]:
                return worth(o)
            raise p.errors[o["id"]]

        await loop.at(start)
        use.ended = loop.now
        try:
            said = use.result(await module.retry_async(coroutine if as_async else function, *p.options))
        except Exception as err:
            said = p.came_out(err)
        use.over(loop.now, said)

    async def case(loop, p, c):

        def time():  # far beyond this even a hair is lost, and the loop would spin without end
            if loop.now > 2 ** 43:
                sys.exit("python async: a wait is far too long: " + line(c))
            return loop._now_s
        loop.time = time
        await asyncio.gather(*(one(loop, p, use, u["start"], i % 2 == 1) for i, (use, u) in enumerate(zip(p.uses, c["uses"]))))
        await loop.at(loop.now + 100)  # an attempt after the end would be in the trace
        return p.show()

    return [run(lambda loop: case(loop, PythonCase(module, c, i % 2 == 1, lambda: loop.now), c)) for i, c in enumerate(cases)]


def run_lunna(cases):
    fn, out = lunna_model(1, "retry"), []
    builtin = fn.lunna.Builtin
    for c in cases:
        limit, base, backoff = filled(c)
        should, uses = c["should"] or {"refused": [], "from": 0, "shown": False}, []
        ask = builtin(lambda e, k: e not in should["refused"] and (should["from"] == 0 or k < should["from"]), 2, "should")
        for u in c["uses"]:
            outs = tuple({"ok": o["ok"], "value": o["id"]} for o in u["outs"])
            r = fn("retry_run")(limit, ask, outs)
            k, value, trace = r["attempts"], r["out"]["value"], []
            for i, wait in enumerate(fn("waits")(backoff, base, k)):
                trace += [str(i + 1)] + ["%s%d:%d" % (sign, i + 1, outs[i]["value"]) for sign, shown in (("?", should["shown"]), ("!", c["notes"])) if shown]
                trace.append("+%d" % wait)
            told = should["shown"] and not r["out"]["ok"] and k < limit
            uses.append(" ".join(trace + [str(k)] + (["?%d:%d" % (k, value)] if told else []) + ["= %s%d" % ("v" if r["out"]["ok"] else "e", value)]))
        out.append(" ; ".join(uses))
    return out


def for_go(c):
    """A limit below 1 and a base delay left out mean something else in Go; and its clock is the real one."""
    bare = all(c[k] is None for k in ("limit", "base", "backoff", "should")) and not c["notes"]
    if bare:
        return True
    if c["limit"] is not None and c["limit"] < 1 or c["base"] is None:
        return False
    limit, base, backoff = filled(c)
    waits = [max(0, base) * (1 if backoff == "fixed" else k if backoff == "linear" else 2 ** (k - 1)) for k in range(1, limit)]
    return sum(waits) + 2 * limit <= LONGEST_IN_GO


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261225)
    cases = [some_case(rng) for _ in range(n)]
    lines = [line(c) for c in cases]
    module = python_brick(1, "retry")
    langs = {"python": run_python(module, cases, plain), "python helpers": run_python(module, cases, helper),
             "python async": run_python_async(module, cases)}
    if shutil.which("node"):
        langs["typescript"] = run_json(["npx", "tsx", os.path.join(ROOT, "scripts", "retry_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        rows = iter(run_json(["go", "run", "."], os.path.join(ROOT, "scripts", "retry_diff_go"), [c for c in cases if for_go(c)]))
        both = [next(rows) if for_go(c) else (None, None) for c in cases]
        langs["go"], langs["go context"] = [b[0] for b in both], [b[1] for b in both]
    if shutil.which("cargo"):
        langs["rust (model)"] = rust_example("uncode-level1", "retry_diff", "".join(x + "\n" for x in lines)).splitlines()
    langs["lunna (model)"] = run_lunna(cases)
    uses = {lang: "%d uses" % sum(len(c["uses"]) for c, row in zip(cases, got) if row is not None) for lang, got in langs.items()}
    want = lean_rows("RetryDiff", lines)
    if "typescript" in langs:
        high = [i for i, c in enumerate(cases) if (c["limit"] or 0) > TS_CAP]
        capped = lean_rows("RetryDiff", [line({**cases[i], "limit": TS_CAP}) for i in high]) if high else []
        for i, row in zip(high, capped):  # the same as Lean's capped answer: shown as agreeing with the full one
            langs["typescript"][i] = want[i] if langs["typescript"][i] == row else "capped at %d: %s" % (TS_CAP, langs["typescript"][i])
    sys.exit(1 if report(langs, want, lines.__getitem__, lambda lang: uses.get(lang, ""), skipped=True) else 0)


if __name__ == "__main__":
    main()
