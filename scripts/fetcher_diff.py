"""Compare fetcher with its Lean definitions, on random cases.

The rules of fetcher (proofs/lean/Uncode/Level2.lean: at least one attempt and never more than the limit;
what comes out is what the last attempt gave; the fallback decides only after a failure; one limit over
the whole chain, or a fresh limit for each attempt) are about `fetchAttempts`, `fetchRun`,
`fetchWithFallback`, `chainTime`, `fetchWholeLimit` and `perAttempt`. This runs those definitions, through
Lean's interpreter (proofs/lean/diff/FetcherDiff.lean), beside the real fetcher in Python, TypeScript and
Go and the models in Rust and lunna. Compared for every fetch: the answer (which value, which attempt's own
error, "slow" for the limit on an attempt, "late" for the limit on the chain) and its instant, the instant
of every attempt sent (so their number too), whether the fallback was used, and not twice, and what
`onRetry` was told: which attempt, its error, when.
Not a proof that the code is right: a check that they agree on every case tried.

    python3 scripts/fetcher_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present

A case is one set of options and one or two fetches with it, the second 0 to 6 ticks after the first.
Up to 5 attempts; each gives a value or an error of its own number (an answer in the 400s or the 500s, the
first and the last of each among them, a failure of the network, a timeout error the request itself raised)
and takes 0 to 5 ticks. The pauses are fixed, linear or exponential. The limits lie near the end of an
attempt or of the chain, so many fall exactly on it: then the limit comes first, as in Lean (Python is given
it some hairs short, Go half a tick; TypeScript's timer for it is the older one). In some cases the first
attempt is cut and the last fails in time with its own error. The network is a stand-in: `open_url` in
Python, `requestFn` in TypeScript, the HTTP client's transport in Go. The clocks are those of
scripts/diff_clock.py: moved by hand in Python and TypeScript, the real one in Go. A clock moved by hand
cannot wait for a thread, so in Python the brick's `_on_thread` is replaced too; its own tests cover it.

What this script says and Lean does not: an attempt cut at its limit lasts as long as that limit; the
caller is answered at the end of the chain or at the limit, whichever comes first; what would begin at or
after the limit over the chain does not happen. A fallback behind that limit is `fetchWithFallback` again,
with the limited chain as its one attempt.

The ways in: TypeScript `createFetcher`, with the options as defaults, in the call over wrong defaults, or
shared between the two, and its fallback option or `fallback()`; Python `fetcher`, and `retry()` and
`timeout()` where every error is retried, and `fallback()`; Go `Fetch`, `WithTimeout`, the option
`FallbackFn` and `Fallback()`.

Compared too, though Lean does not speak of it: in Python the type of an error (network, timeout or HTTP),
"retry exhausted" after the last of several attempts and only then, and the limit handed to `open_url`; in
Go the URL handed to `FallbackFn`, and that no goroutine is left at the end.

Held to common ground, or left out:
- Which errors are worth another attempt: the caller's word in TypeScript, Rust and lunna; in Go and in
  Python's `fetcher` everything but the 400s, which cannot be changed, so they get no other cases.
- A fallback that looks at the error it is given: TypeScript, Rust and lunna. Python's and Go's get none.
- Python has no `onRetry` and gets no case with one.
- Go has exponential pauses only, takes a base pause of 0 or less as 100 ms, and has other defaults than
  the other two: it gets no such cases.
- A limit of 0. In Lean it is over at once, as in Rust, lunna and Go's `WithTimeout`, which get such cases.
  TypeScript's `timeout` and Go's `TimeoutMs` say that 0 is no limit: where Lean has none, Go is given 0, and
  TypeScript 0 or nothing.
  Python gets no 0. There SPEC.md is silent and the answers differ: `total_timeout` 0 is no limit, `timeout`
  0 makes a real request fail at once with a network error, and `timeout()` with 0 is over at once.
- Go's `WithTimeout` cannot stop the chain it was handed: attempts go on being sent after the caller has
  been told "timeout". They are not in the row; how many fetches did so is printed. TypeScript and Python
  send none, and are held to that.
- Not in Lean, so not here: jitter and the longest pause (Python), URL checks, headers, body, size limits,
  validation, `mapResponse`, `fetch_all`, and TypeScript's ready-made `fetcher` over the real `fetch`.
"""
import asyncio
import math
import os
import random
import shutil
import sys
from urllib.error import HTTPError, URLError

from diff_clock import HAIR, TICK_MS, run
from diff_common import ROOT, lean_rows, lunna_model, python_brick, report, run_json, rust_example

TICK = TICK_MS / 1000.0
PAUSE = {"fixed": lambda base, k: base, "linear": lambda base, k: base * k, "exponential": lambda base, k: base * 2 ** (k - 1)}


# -- cases ---------------------------------------------------------------------

def some_net(rng, attempts):
    """What each attempt gives, `v` a value or `e` an error, and how long it takes. No two are alike: they carry the
    attempt's number, or are at an edge of the 400s or the 500s."""
    good, edges, outs = rng.choice([0, 0.1, 0.3]), [400, 499, 500, 599], []
    rng.shuffle(edges)
    for k in range(1, attempts + 1):
        if rng.random() < good:
            outs.append("v%d" % k)
        elif edges and rng.random() < 0.3:
            outs.append("e%d" % edges.pop())
        else:
            outs.append("e%d" % (rng.choice([400, 500, 500, 600, 600, 600, 700, 700, 700]) + k))
    return {"outs": outs, "durs": [rng.choice([0, 0, 1, 1, 2, 3, 5]) for _ in outs]}


def some_case(rng):
    hooks = rng.random() < 0.3  # what Python cannot be asked, and Go in part
    odd = rng.random() < 0.3  # pauses and defaults that Go does not have
    c = {"max": rng.choice([None, None, -2, 0, 1, 2, 3, 4, 5] if odd else [0, 1, 2, 2, 3, 3, 4, 4, 5, 5]), "base": rng.choice([None, -1, 0, 1, 2] if odd else [1, 1, 2]),
         "kind": rng.choice([None, "fixed", "linear", "exponential"]) if odd else "exponential", "all": rng.random() < 0.3, "tell": hooks,
         "stop": rng.choice([0, 0, 0, 0, 1, 2, 3]) if hooks else 0, "per": None, "whole": None, "fb": None, "option": rng.random() < 0.6,
         "gap": rng.choice([0, 0, 1, 2, 4, 6]), "place": rng.randrange(3)}  # place: which options TypeScript gets as defaults
    attempts = max(1, 3 if c["max"] is None else c["max"])
    base = 8 if c["base"] is None else max(0, c["base"])
    c["pauses"] = [PAUSE[c["kind"] or "exponential"](base, k) for k in range(1, attempts)]
    c["nets"] = [some_net(rng, attempts) for _ in range(rng.choice([1, 1, 2]))]
    if rng.random() < 0.5:
        c["per"] = 0 if rng.random() < 0.05 else rng.choice([1, 2, 2, 3, 3, 4, 5])
    if attempts > 1 and rng.random() < 0.15:  # the first attempt is cut, and the last fails in time with an error of its own
        c["per"] = rng.choice([1, 2, 3])
        for net in c["nets"]:
            net["outs"] = ["e%d" % (rng.choice([500, 600, 700]) + k) for k in range(1, attempts + 1)]
            net["durs"] = [c["per"] + rng.choice([0, 1])] + [rng.randrange(c["per"]) for _ in net["durs"][1:]]
    if rng.random() < 0.5:  # near the end of some attempt, if the chain gets that far
        k = rng.randint(1, attempts)
        spent = [d if c["per"] is None else min(d, c["per"]) for d in rng.choice(c["nets"])["durs"]]
        c["whole"] = 0 if rng.random() < 0.05 else max(1, sum(spent[:k]) + sum(c["pauses"][:k - 1]) + rng.choice([-1, 0, 0, 1]))
    if rng.random() < 0.35:  # a value, an error, or either one made from the error it is given
        c["fb"] = rng.choice(["V", "E"]) if hooks and rng.random() < 0.6 else rng.choice(["v77", "v77", "e877"])
        c["option"] = c["option"] or c["fb"] in "VE"
    return c


def line(c):
    head = [max(0, 3 if c["max"] is None else c["max"]), int(c["all"]), c["stop"]] + ["-" if c[k] is None else c[k] for k in ("per", "whole")]
    return "%s %d %s ; %s ; %s" % (" ".join(map(str, head)), c["tell"], c["fb"] or "-", " ".join(map(str, c["pauses"])),
                                   " ; ".join("%s / %s" % (" ".join(n["outs"]), " ".join(map(str, n["durs"]))) for n in c["nets"]))


def limits(c):
    return 0 not in (c["per"], c["whole"])


def for_python(c):
    return limits(c) and not c["tell"] and c["fb"] not in ("V", "E")


def for_go(c):
    runs = c["max"] is not None and c["kind"] == "exponential" and (c["base"] or 0) > 0  # pauses and defaults that Go has
    rule = c["stop"] == 0 and not (c["all"] and any(o[:2] == "e4" for n in c["nets"] for o in n["outs"]))
    # a limit of 0 over the chain goes to WithTimeout, when the chain takes any time: else both are ready at once
    zero = c["per"] != 0 and (c["whole"] != 0 or all(n["durs"][0] for n in c["nets"]))
    return runs and rule and zero and c["fb"] not in ("V", "E")


def row(answer, at, starts, told, used):
    return "%s@%d | %s | %s | %s" % (answer, at, " ".join(map(str, starts)) or "-", " ".join(told) or "-", ["-", "fallback", "fallback twice"][used])


def name(code):
    return {0: "slow", 1: "late"}.get(code, "e%s" % code)


# -- Python ----------------------------------------------------------------------

class Lost(ConnectionError):  # the network failed
    def __init__(self, code):
        super().__init__("lost %d" % code)
        self.code = code


class LostInTime(TimeoutError):  # a timeout, but the request's own
    code = 0


def give(out, k, url):
    """What the stand-in for open_url does on attempt k. An even one fails while the body is read."""
    kind, code = out[0], int(out[1:])
    late = LostInTime("the request's own")
    late.code = code
    fault = None if kind == "v" else late if code // 100 == 7 else HTTPError(url, code, "no", {}, None) if code < 600 else Lost(code)
    if fault is not None and (k % 2 or code < 600):
        raise URLError(fault) if isinstance(fault, Lost) else fault

    class Response:
        headers = {}

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def getcode(self):
            return 200

        def read(self):
            if fault is not None:
                raise fault
            return str(code).encode()
    return Response()


def python_error(m, e, sent, most):
    """The name of an error. `most` is how many attempts the fetcher may make: it says "retry exhausted" after the last of
    two or more that were worth another, and only then."""
    if type(e) is asyncio.TimeoutError:  # timeout()'s own
        return "late"
    if isinstance(e, Lost):  # the fallback's
        return "e%d" % e.code
    exhausted = e.type is m.FetchErrorType.RETRY_EXHAUSTED
    if exhausted:
        if e.attempt != sent:
            return "exhausted after %s, not %d" % (e.attempt, sent)
        e = e.original_error
    if e.type is m.FetchErrorType.TIMEOUT and e.original_error is None:
        name = "late" if e.message.startswith("Request chain") else "slow"
    elif e.type is m.FetchErrorType.HTTP_ERROR:
        name = "e%d" % e.status_code
    else:
        own = e.original_error.reason if isinstance(e.original_error, URLError) else e.original_error
        name = "e%s" % getattr(own, "code", repr(own))
        if e.type is not (m.FetchErrorType.TIMEOUT if name[:2] == "e7" else m.FetchErrorType.NETWORK):
            return "%s called %s" % (name, e.type.value)
    if exhausted != (most > 1 and sent == most and name != "late" and name[:2] != "e4"):
        return "%s, exhausted: %s" % (name, exhausted)
    return name


async def play(m, c, loop):
    starts, used = [[] for _ in c["nets"]], [0] * len(c["nets"])
    takes, per = [0], None if c["per"] is None else c["per"] * TICK - HAIR

    def now(n):  # a limit ends some hairs before its tick, and so may all that follows it
        return math.ceil(loop.now) - n * c["gap"]

    def open_url(req, timeout=None, follow_redirects=True):
        n = int(req.full_url[-1])
        starts[n].append(now(n))
        k, net = len(starts[n]), c["nets"][n]
        takes[0] = net["durs"][k - 1] if k <= len(net["durs"]) else 0
        if timeout != per:  # or a request given up on would keep its thread for good
            return give("e998", k, req.full_url)
        return give(net["outs"][k - 1] if k <= len(net["outs"]) else "e999", k, req.full_url)

    def on_thread(work):  # what the brick's thread does with work that takes so long: the answer comes then
        done, answer = loop.create_future(), work()
        loop.call_later(takes[0] * TICK, lambda: done.cancelled() or done.set_result(answer))
        return done

    async def second(n):
        used[n] += 1
        return m.Ok(77) if c["fb"] == "v77" else m.Err(Lost(877))

    async def fetch(n):
        await asyncio.sleep(n * c["gap"] * TICK)
        url = "http://x/%d" % n
        whole = None if c["whole"] is None else c["whole"] * TICK - 8 * HAIR  # before the end of any chain of 5 limits
        given = {"attempts": c["max"], "base_delay": None if c["base"] is None else c["base"] * TICK, "backoff": "constant" if c["kind"] == "fixed" else c["kind"]}
        retry = m.RetryOptions(jitter=False, **{k: v for k, v in given.items() if v is not None})

        async def every_error():  # retry() and timeout() from this brick, around one attempt each
            chain = m.retry(lambda: m.fetcher(url, m.FetchOptions(timeout=per, retry=None)), retry)
            if whole is None:
                return await chain
            r = await m.timeout(chain, whole)
            return r.value if r.is_ok() else r

        no_retry = c["max"] == 1 and c["option"]
        first = every_error() if c["all"] else m.fetcher(url, m.FetchOptions(timeout=per, total_timeout=whole, retry=None if no_retry else retry))
        r = await (first if c["fb"] is None else m.fallback(first, second(n)))
        return ("v%s" % getattr(r.value, "data", r.value) if r.is_ok() else python_error(m, r.error, len(starts[n]), 1 if c["all"] else len(c["pauses"]) + 1)), now(n)

    m.open_url, m._on_thread = open_url, on_thread
    answers = await asyncio.gather(*(fetch(n) for n in range(len(c["nets"]))))
    await loop.at(loop.now + sum(c["pauses"]) + sum(sum(n["durs"]) for n in c["nets"]) + 2)  # what was still under way has ended
    return " ; ".join(row(a, at, starts[n], [], used[n]) for n, (a, at) in enumerate(answers))


def run_python(cases):
    m = python_brick(2, "fetcher")
    return [run(lambda loop: play(m, c, loop)) if for_python(c) else None for c in cases]


# -- lunna -------------------------------------------------------------------------

def run_lunna(cases):
    fn = lunna_model(2, "fetcher")
    attempts, plain, with_fallback, took, limited, per_attempt = (fn(f) for f in ("fetch_attempts", "fetch_run", "fetch_with_fallback", "chain_time", "fetch_whole_limit", "per_attempt"))
    builtin = fn.lunna.Builtin

    def given(f, arity):  # a function made here, for lunna to call
        return builtin(f, arity, "given")

    def out(w):
        return {"ok": w[0] == "v", "value": int(w[1:])}

    def fetch(c, net):
        most, per, whole = max(0, 3 if c["max"] is None else c["max"]), c["per"], c["whole"]
        should = given(lambda e, k: (c["all"] or not 400 <= e < 500) and (c["stop"] == 0 or k < c["stop"]), 2)
        dur, pause = given(lambda k: net["durs"][k - 1], 1), given(lambda k: c["pauses"][k - 1], 1)
        spent = dur if per is None else given(lambda k: min(net["durs"][k - 1], per), 1)
        outs, told, used = given(lambda k: out(net["outs"][k - 1]), 1), [], []
        if per is not None:
            outs = per_attempt(per, 0, dur, outs)

        def second(e):
            used.append(e)
            return {"ok": c["fb"] == "V", "value": e + 1000} if c["fb"] in "VE" else out(c["fb"])

        made = attempts(most, should, outs)
        starts = [took(spent, pause, k) - (net["durs"][k - 1] if per is None else min(net["durs"][k - 1], per)) for k in range(1, made + 1)]
        ends = [took(spent, pause, k) for k in range(1, made + 1)]
        if whole is None:
            at = ends[-1]
            r = plain(most, should, outs) if c["fb"] is None else with_fallback(most, should, outs, given(second, 1))
        else:
            o = limited(whole, most, should, outs, spent, pause)
            one = given(lambda k: {"ok": o["kind"] == "value", "value": 1 if o["kind"] == "timed_out" else o["value"] if o["kind"] == "value" else o["error"]}, 1)
            never = given(lambda e, k: False, 2)
            r = plain(1, never, one) if c["fb"] is None else with_fallback(1, never, one, given(second, 1))
            at, starts = min(ends[-1], whole), [s for s in starts if s < whole]
        if c["tell"]:
            call = fn.lunna.call
            told = ["%d:%s@%d" % (k, name(call(outs, [k])["value"]), t) for k, t in enumerate(ends[:-1], 1) if whole is None or t < whole]
        return row("v%d" % r["value"] if r["ok"] else name(r["error"]), at, starts, told, len(used))

    return [" ; ".join(fetch(c, net) for net in c["nets"]) for c in cases]


# -- all of them ---------------------------------------------------------------------

def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261225)
    cases = [some_case(rng) for _ in range(n)]
    lines, notes = [line(c) for c in cases], {}
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        rows = iter(run_json(["npx", "tsx", os.path.join(ROOT, "scripts", "fetcher_diff_ts.ts")], ROOT, [c for c in cases if limits(c)]))
        langs["typescript"] = [next(rows) if limits(c) else None for c in cases]
    if shutil.which("go"):
        got = run_json(["go", "run", "."], os.path.join(ROOT, "scripts", "fetcher_diff_go"), [c for c in cases if for_go(c)])
        rows, after = iter(got), sum(a["after"] for a in got)
        langs["go"] = [next(rows)["row"] if for_go(c) else None for c in cases]
        notes["go"] = "%d fetches sent more after WithTimeout had answered" % after
    if shutil.which("cargo"):
        langs["rust (model)"] = rust_example("uncode-level2", "fetcher_diff", "".join(x + "\n" for x in lines)).splitlines()
    langs["lunna (model)"] = run_lunna(cases)
    events = sum(len(c["nets"]) for c in cases)
    sys.exit(1 if report(langs, lean_rows("FetcherDiff", lines), lines.__getitem__, lambda lang: "; ".join(filter(None, ["%d events" % events, notes.get(lang, "")])), skipped=True) else 0)


if __name__ == "__main__":
    main()
