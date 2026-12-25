"""Compare the circuit breaker with its Lean definitions, on random cases.

The 12 rules of the breaker (proofs/lean/Uncode/Level2.lean, section breaker) are about `bCall` (made of
`bTick` before the work and `bRecord` after it), `bReset`, `bSound` and `bFailures`. This runs those
definitions from `bStart`, through Lean's interpreter (proofs/lean/diff/CircuitBreakerDiff.lean), beside
the real breaker in Python, TypeScript and Go, and beside the models in Rust and lunna.
Not a proof that the code is right: a check that they agree on every case tried.

    python3 scripts/circuit_breaker_diff.py [cases] [seed]     needs lean on PATH; node, go and cargo when present

Compared, in the order it happened: every call whose work ran, what the caller got back (the value, the
work's own error, or the refusal), every change of state the listener was told of and when, what the
listener saw when it looked at the breaker just then, and what somebody who looks sees: the state, the
failures counted while closed, and the good trials counted while half-open. TypeScript and Rust have
no way to ask for the good trials, so there that number is not compared. In the real breakers the
failures are not compared while open or half-open: the model has 0 there, TypeScript and Python still
show those that opened it, and the spec does not say. The Rust and lunna models have 0 there too, and
are held to it.

A case is a limit of failures, a limit of good trials, a wait in ticks, a listener and one of the forms
below. About one case in eight gives no limits and no wait: then the defaults are compared, 5 failures,
1 good trial and 60 s, which Python, TypeScript and Go share and the model does not know. The listener is none, one
that is told, one that also looks, or one that also calls.
- alone: calls one at a time, some of them over at once and some that take time, looks and resets. An
  event is often a tick before, at, or a tick after the instant the wait is over.
- side by side: the same with calls that are out together and end in any order, also after the state has
  moved on. The model has one call at a time. What it says of a result that lands on an open breaker
  (`bRecord`: nothing changes) is used as it is. For the rest the Lean driver adds two rules of SPEC.md
  that have no Lean definition: in half-open one trial at a time, and a call that began before the state
  changed is passed on and not counted. It takes a reset of a breaker that is closed already as such a
  change; SPEC.md does not speak of that. So this form checks the rules as the driver writes them,
  around `bTick` and `bRecord`.
- in a row: failures only (`bFailures`), and the state at the end.

In some cases somebody also forces the breaker open (`force_open`, `forceOpen`), when it is not open
already. Neither SPEC.md nor the model has this. The driver takes it as a reset and then the failure
that reaches a limit of 1 (`bReset`, `bRecord`).

Clocks. TypeScript takes one as an option. Python's `time` is that of scripts/diff_clock.py. Go has one
in a private field, for its tests; the Go driver sets that field, and reads the private counts, because
the real clock cannot be stopped at the boundary. In Go about a third of the failing calls panic.

Held to common ground:
- Python also forgets a failure older than `failure_timeout` (10 s unless said), which the model has not
  and SPEC.md names as a difference. Here that window is made longer than any case, also when the other
  options are left out.
- Python also tells the listener "closed, closed" when a closed breaker is reset. The others do not, and
  SPEC.md does not say. The Python driver drops that.
- `force_open` of a breaker that is open starts the wait again in Python and Rust, not in TypeScript. No
  case does it.
- In Go a limit or a wait of 0 means the default, not 0. Go is not given those cases. It has no way to
  force the breaker open either.
- The listener that calls makes a good call when it is told of half-open, and a bad one when it is told
  of closed. In Python and TypeScript its good call is the trial. In Go, when it was a call that found
  the wait over, that call is the trial already and the listener's own is refused. Go is not given these
  cases, and the wait in them is never 0.
- Rust has a breaker that a running call borrows: calls that take time cannot be written there, and Rust
  is not given them. lunna is given those alone, not those side by side, and has nothing to force the
  breaker open. Neither model has a listener: their drivers tell a change by the state before and after,
  and are not given the listener that calls.

Not here at all: Python's `failure_exceptions`, `on_success`, `on_failure` and the instants in
`get_stats`; limits and waits that are below 0 or not numbers; a listener that throws; work that is
cancelled or that ends its goroutine; several threads at the same instant.
"""
import os
import random
import re
import shutil
import sys

from diff_clock import TICK_MS, HandClock
from diff_common import ROOT, lean_rows, lunna_model, python_brick, report, run_json, rust_example

FAR = 1000  # ticks between the failures of the lunna model's `failures_in_a_row`
DEFAULTS = {"fail": 5, "succ": 1, "wait": 480}  # 5 failures, 1 good trial, 60 s: what Python, TypeScript and Go take when told nothing


def some_case(rng):
    c = {"fail": rng.choice([1, 1, 2, 2, 3, 4]), "succ": rng.choice([1, 1, 2, 2, 3]), "wait": rng.choice([1, 2, 3, 5, 8]),
         "listener": rng.choice([0, 1, 1, 2, 2]), "before": 0, "times": [], "defaults": False}
    form = rng.choice(["alone"] * 9 + ["side by side"] * 8 + ["in a row"] * 3)
    options = rng.random()
    if options < 0.15:
        c[rng.choice(["fail", "succ"] + ["wait"] * (form != "in a row"))] = 0
    elif options < 0.28:
        c.update(DEFAULTS, defaults=True)
    t, w, n, events = 1, c["wait"], 0, []
    if form == "in a row":
        c["before"] = rng.randrange(max(1, c["fail"]))
        many = rng.choice([c["fail"] - c["before"], rng.randint(0, 9)])
        for i in range(many):
            t += rng.choice([0, 1, 1, 2, w - 1, w, w, w + 1])
            c["times"].append(t)
        if rng.random() < 0.4:  # the instants the lunna model has for its own `failures_in_a_row`
            c["times"] = [FAR * i for i in range(many)]
            t = max(c["times"], default=0)
        events = [["x", 0, 0]] * c["before"] + [["x", t, n + 1] for n, t in enumerate(c["times"])] + [["l", t, 0]]
        return dict(c, form=form, listener=0, events=events)
    forced = rng.random() < 0.15
    if forced and w and rng.random() < 0.6:
        c["listener"] = 3

    def add(kind, number=None):
        """One more event at t: a call with the next number, or the end of a call that is out."""
        nonlocal n
        n += number is None
        events.append([kind, t, n if number is None else number])
        return n

    out, bad, start, fails = [], rng.choice([0.2, 0.4, 0.6, 0.8]), rng.random(), max(1, c["fail"])
    if start < (0.8 if c["defaults"] else 0.35):  # it opens at once
        for _ in range(fails):
            add("x")
        if form == "side by side" and rng.random() < 0.6:
            # A trial is out when somebody resets the breaker, or forces it open. It opens again, the
            # next trial goes out, the first one ends, and somebody calls.
            t += w
            first = add("b")
            add("p" if forced else "r", 0)
            for _ in range(0 if forced else fails):
                add("x")
            t += rng.choice([w, w, w + 1])
            out.append(add("b"))
            add(rng.choice("gf"), first)
            add(rng.choice("oxb"))
            out += [n] * (events[-1][0] == "b")
    elif start < 0.55:
        # Somebody resets a breaker that is closed: the failures so far, and a call that is out, are from before.
        first = add("b") if form == "side by side" else None
        for _ in range(fails - 1):
            add("x")
        add("r", 0)
        if first:
            add(rng.choice("ffg"), first)
        add("l", 0)
    at_once = 0.4 if form == "side by side" else rng.choice([0.6, 1])  # of the calls when alone, a share or all
    for _ in range(rng.randint(1, 16)):
        t += rng.choice([0, 0, 1, 2, w // 2, max(0, w - 1), w, w, w + 1])
        what = rng.random()
        if forced and rng.random() < 0.15:
            add("p", 0)
        elif what < 0.12:
            add("l", 0)
        elif what < 0.17:
            add("r", 0)
        elif what < at_once:
            add("x" if rng.random() < bad else "o")
        elif form == "alone":
            add("b")
            t += rng.choice([0, 1, w])
            if rng.random() < 0.2:
                add("l", 0)
            add("f" if rng.random() < bad else "g", n)
        elif out and (what < 0.7 or len(out) >= 4):
            add("f" if rng.random() < bad else "g", out.pop(rng.randrange(len(out))))
        else:
            out.append(add("b"))
    t += rng.choice([0, w])
    add("l", 0)
    return dict(c, form=form, events=events)


def line(c):
    if c["form"] == "in a row":
        return "n %d %d %d %d ; %s" % (c["fail"], c["succ"], c["wait"], c["before"], " ".join(map(str, c["times"])))
    return "r %d %d %d %d ; %s" % (c["fail"], c["succ"], c["wait"], c["listener"], " ".join("%s%d:%d" % tuple(e) for e in c["events"]))


class Boom(Exception):
    """The work's own error; it carries the number of its call."""


class Out:
    """Work that is out until the driver says how it ends."""

    def __init__(self, n):
        self.n = n

    def __await__(self):
        ok = yield
        if not ok:
            raise Boom(self.n)
        return self.n


def made(module, c, i, told):
    """A breaker, made in one of the four ways the brick has, in turn. The options are left out when the
    case is about the defaults."""
    given = {} if c["defaults"] else {"failure_threshold": c["fail"], "success_threshold": c["succ"], "timeout": c["wait"] * TICK_MS / 1000}
    given.update(failure_timeout=1e9, on_state_change=told if c["listener"] else None)
    if i % 4 == 0:
        return module.circuit_breaker(**given)
    options = module.CircuitBreakerOptions(**given)
    if i % 4 == 1:
        return module.CircuitBreaker(options)
    return module.get_circuit_breaker("case %d" % i, options) if i % 4 == 2 else module.BulkheadCircuitBreaker(options).get_breaker("it")


def one_python(module, c, i):
    clock, log, out = HandClock(), [], {}
    clock.install(module)

    def look():
        if len(log) % 2:  # the two ways to look
            seen = cb.get_stats()
            state, count, good = seen["state"], seen["failure_count"], seen["success_count"]
        else:
            state, count, good = cb.get_state().value, cb.get_failure_count(), cb.success_count
        if state == "closed":
            return "closed:%d%s%s" % (count, "+%d" % good if good else "", "" if count < c["fail"] else "!")
        return "half-open+%d" % good if state == "half_open" else state

    def told(old, new):
        if old == new:
            return  # a reset of a closed breaker: only Python tells of it
        log.append("%s>%s@%s" % (old.value.replace("_", "-"), new.value.replace("_", "-"), clock.now))
        if c["listener"] == 2:
            log.append("(%s)" % look())
        if c["listener"] == 3 and new != module.CircuitBreakerState.OPEN:
            ok = new == module.CircuitBreakerState.HALF_OPEN
            attempt(0, lambda: cb.call(work, 0, ok))

    def work(n, ok):
        log.append("run%d" % n)
        if not ok:
            raise Boom(n)
        return n

    def hands_back(n):
        log.append("run%d" % n)
        return Out(n)

    async def slow(n):
        log.append("run%d" % n)
        return await Out(n)

    def attempt(n, go):
        """What the caller of call n gets back; nothing yet when `go` gives None, for the call is out."""
        try:
            got = go()
        except StopIteration as done:
            got = done.value
        except Boom as error:
            log.append("err%d" % error.args[0])
            return
        except module.CircuitBreakerOpenError:
            log.append("no%d" % n)
            return
        if got is not None:
            log.append("ok%d" % got)

    def begin(n):
        # the three ways to call work that takes time
        call = cb.call(hands_back, n) if n % 3 == 0 else cb.call_async(slow, n) if n % 3 == 1 else cb(slow)(n)
        call.send(None)
        out[n] = call

    cb = made(module, c, i, told)
    for kind, t, n in c["events"]:
        clock.run_to(t)
        if kind in "ox":
            attempt(n, (lambda: cb.call(work, n, kind == "o")) if n % 2 else (lambda: cb(work)(n, kind == "o")))
        elif kind == "b":
            attempt(n, lambda: begin(n))
        elif kind in "gf":
            if n in out:
                call = out.pop(n)
                attempt(n, lambda: call.send(kind == "g"))
        elif kind == "r":
            cb.reset()
        elif kind == "p":
            if cb.get_state() != module.CircuitBreakerState.OPEN:
                cb.force_open()
        else:
            log.append("[%s]" % look())
    for call in out.values():
        call.close()
    return log


def shown(c, log):
    """For failures in a row only the state at the end, as `bFailures` gives it."""
    return log[-1] if c["form"] == "in a row" else " ".join(log)


def run_python(cases):
    module = python_brick(2, "circuit-breaker")
    return [shown(c, one_python(module, c, i)) for i, c in enumerate(cases)]


def alone(c):
    """Nothing but a look happens while a call is out: the ground of the model."""
    out = None
    for kind, _, n in c["events"]:
        if out is not None and kind != "l" and n != out:
            return False
        out = n if kind == "b" else None if kind in "gf" else out
    return True


def common(c):
    """Nobody forces the breaker open, and the listener makes no calls: what Go and lunna can be given."""
    return c["listener"] < 3 and all(kind != "p" for kind, _, _ in c["events"])


def one_lunna(fn, c):
    s, log, out = fn("reset")({"failures": 0, "mode": "closed", "opened_at": 0, "successes": 0}), [], None

    def seen(s):
        failures = ":%d" % s["failures"] if s["mode"] == "closed" or s["failures"] else ""
        good = "+%d" % s["successes"] if s["mode"] == "half-open" or s["successes"] else ""
        return s["mode"] + failures + good + ("" if fn("sound")(c["fail"], s) else "!")

    def go(old, new, t):
        if old["mode"] == new["mode"]:
            return new
        if c["listener"]:
            log.append("%s>%s@%d" % (old["mode"], new["mode"], t))
        if c["listener"] == 2:
            new = go(new, fn("tick")(c["wait"], t, new), t)
            log.append("(%s)" % seen(new))
        return new

    if c["form"] == "in a row" and c["times"] == [FAR * i for i in range(len(c["times"]))]:
        for _ in range(c["before"]):
            s = fn("call")(c["fail"], c["succ"], c["wait"], 0, s, False)["state"]
        return ["[%s]" % seen(fn("failures_in_a_row")(c["fail"], c["succ"], c["wait"], len(c["times"]), s))]
    for kind, t, n in c["events"]:
        if kind in "ox":
            did = fn("call")(c["fail"], c["succ"], c["wait"], t, s, kind == "o")
            s = go(s, fn("tick")(c["wait"], t, s), t)
            if did["ran"]:
                log.append("run%d" % n)
                s = go(s, did["state"], t)
            log.append(("no%d" if not did["ran"] else "ok%d" if kind == "o" else "err%d") % n)
        elif kind == "b":
            s = go(s, fn("tick")(c["wait"], t, s), t)
            out = n if s["mode"] != "open" else None
            log.append(("run%d" if out else "no%d") % n)
        elif kind in "gf" and out == n:
            s, out = go(s, fn("record")(c["fail"], c["succ"], t, s, kind == "g"), t), None
            log.append(("ok%d" if kind == "g" else "err%d") % n)
        elif kind == "r":
            s = go(s, fn("reset")(s), t)
        elif kind == "l":
            s = go(s, fn("tick")(c["wait"], t, s), t)
            log.append("[%s]" % seen(s))
    return log


def run_lunna(cases):
    fn = lunna_model(2, "circuit_breaker")
    return [shown(c, one_lunna(fn, c)) if alone(c) and common(c) else None for c in cases]


def filled(rows, got):
    """For a language that does not show how many good trials it counted: the number is put in from Lean's
    answer where the rest is the same."""
    return [want if answer == re.sub(r"half-open\+\d+", "half-open", want) else answer for want, answer in zip(rows, got)]


def only(cases, fits, run):
    """Run the cases that fit; None for the others."""
    rows = iter(run([c for c in cases if fits(c)]))
    return [next(rows) if fits(c) else None for c in cases]


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261225)
    cases = [some_case(rng) for _ in range(n)]
    lines = [line(c) for c in cases]
    rows, extra = zip(*(row.split(" | ") for row in lean_rows("CircuitBreakerDiff", lines)))
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = filled(rows, [shown(c, log) for c, log in zip(cases, run_json(
            ["npx", "tsx", os.path.join(ROOT, "scripts", "circuit_breaker_diff_ts.ts")], ROOT, cases))])
    if shutil.which("go"):
        langs["go"] = only(cases, lambda c: c["fail"] and c["succ"] and c["wait"] and common(c), lambda some: [
            shown(c, log) for c, log in zip(some, run_json(["go", "run", "."], os.path.join(ROOT, "scripts", "circuit_breaker_diff_go"), some))])
    if shutil.which("cargo"):
        langs["rust (model)"] = filled(rows, only(cases, lambda c: c["listener"] < 3 and all(kind in "oxlrp" for kind, _, _ in c["events"]), lambda some: rust_example(
            "uncode-level2", "circuit_breaker_diff", "".join(line(c) + "\n" for c in some)).splitlines()))
    langs["lunna (model)"] = run_lunna(cases)
    count = [sum(int(x.split()[i]) for x in extra) for i in range(3)]
    print("%d cases with calls one at a time, %d with calls side by side (%d refused because a trial was out, %d ended on an open breaker, %d ended too late to count), %d of failures in a row, %d with the default options"
          % (sum(alone(c) and c["form"] != "in a row" for c in cases), sum(not alone(c) for c in cases), *count, sum(c["form"] == "in a row" for c in cases), sum(c["defaults"] for c in cases)))
    sys.exit(1 if report(langs, list(rows), lines.__getitem__, "%d events" % (sum(len(c["events"]) for c in cases)), skipped=True) else 0)


if __name__ == "__main__":
    main()
