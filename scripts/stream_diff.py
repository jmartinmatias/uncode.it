"""Compare the stream with its Lean definitions, on random cases.

The rules of the stream (proofs/lean/Uncode/Level2.lean: `take n` gives exactly n and looks no further,
map, skip and zip work position by position, a filter lets only matches through, in order) are about
`iterate`, `repeatOf`, `sTake`, `sMap`, `sSkip`, `sZip` and `sFilterTake`. This runs those definitions,
through Lean's interpreter (proofs/lean/diff/StreamDiff.lean), beside the stream in Python, TypeScript, Go
and Rust and the model in lunna. For every read the elements must be the same, and so must how often the
functions given to the stream were called: the calls of every `next`, every map and the filter's test.
Not a proof that the code is right: a check that they agree on every case tried.

    python3 scripts/stream_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present

A case is 1 to 7 streams, each a source or made from earlier ones (map, skip, zip, also of a stream with
itself), then 1 to 5 reads. A read is one of these:
- take 0 to 8 elements of one stream;
- the same with 1 to 8, while the function of that stream, or of one below it, raises an error at its k-th call;
- filter one stream and take 0 to 6, perhaps after one more step: a skip, a map, a second filter, or a zip
  with another stream;
- the read before once more, on the same stream object (in Go also the same `Take`).
How the calls are known: the model has no calls. Its definitions work for any kind of element, so the
driver gives them elements that carry how far each stream below had been read to have them. A read must
call each function that often and no more, and making a stream must call nothing.
How an error is judged: the model has none. The error must reach whoever reads, and what had come out before
it must be all the elements that the model has with fewer than k calls. The calls of a read that ended this
way are not compared. The next read must be right again.
How the filter is bounded: `sFilterTake` looks at the first `fuel` elements only, and a filter that finds
nothing never ends in the code. So the test in the code raises an error when it is asked about one element
more than `fuel`; what had come out until then must be the definition's answer. `sFilterTake` gives a list;
for the step after the filter the driver gives the other definitions a stream that starts with this list, and
reads no further than the list goes. In a zip the filtered stream is on the left, and every language reads the
left stream first: when the filter stops, the right one must not have been read for that pair. SPEC.md does
not name this order.
Sources that can be read only once: about three in ten sources are, in Python and TypeScript, a generator
given to `from_iterable`, which keeps what was read. The calls of their `next` are compared once, at the end:
as many as the furthest of all the reads needs. Go and Rust have no such source: they are given a plain one,
and this last count is not asked of them. Above such a source only a filter's test raises an error: how far
the source was read when a `next` or a map raised one is not known from the model.
One case in seven begins with such a source in a zip with itself some elements further on, so that the two
sides read it in turns.
Clean-up: about half of the plain sources in Python and TypeScript are generators with a `finally`. After every
read, each one that was started must have ended. The model has no clean-up; SPEC.md names it under Fixed.

Left out, because the model does not have them: streams that end (what a zip still reads of its right stream
when the left one has ended differs between the languages), negative counts (Python refuses them in `take`,
TypeScript and Go give nothing), a read-once source that fails, and the extras of each language (scan, merge,
take_while, cycle, reduce, ...). Of what can stand above a filter, only one step is tried, and in a zip the
filter is on the left.
"""
import os
import random
import shutil
import sys

from diff_common import ROOT, lean_rows, lunna_model, python_brick, report, run_json, rust_example


def some_function(rng):
    return rng.choice(["i", "s", "a%d" % rng.randint(-4, 4), "a%d" % rng.randint(1, 4), "x%d" % rng.randint(-2, 3),
                       "k%d,%d,%d" % (rng.randint(1, 3), rng.randint(0, 5), rng.randint(2, 7))])


def some_step(rng):
    """The function of a source: mostly one that moves, so that a filter finds matches here and there. It never
    does more than double, so that every number stays far below 2^53, where TypeScript would round it."""
    return rng.choice(["a1", "a1", "a%d" % rng.randint(-4, 4), "k%d,%d,%d" % (rng.randint(1, 3), rng.randint(1, 5), rng.randint(3, 7)),
                       rng.choice(["i", "s", "x-1", "x2"])])


def some_test(rng):
    m = rng.choice([2, 2, 3])
    return rng.choice(["m%d,%d" % (m, rng.randrange(m))] * 6 + ["g%d" % rng.randint(-5, 8)] * 2 + ["y", "y", "n"])


def below(streams, j):
    """The numbers of stream j and of all it is made of."""
    kind, *w = streams[j]
    return {j}.union(*(below(streams, k) for k in w[:{"m": 1, "s": 1, "z": 2}.get(kind, 0)]))


def some_read(rng, streams):
    some = lambda: max(rng.randrange(len(streams)), rng.randrange(len(streams)))
    j, way = some(), rng.random()
    under = sorted(below(streams, j))
    fails = [k for k in under if streams[k][0] in "im"]
    if way < 0.2 and fails and not any(streams[k][0] == "g" for k in under):
        return ["b", j, rng.choice([1, 2, 3, 4, 6, 8]), rng.choice(fails), rng.choice([1, 2, 3, 4, 5, 7])]
    if way < 0.5:
        return ["t", j, rng.choice([0, 1, 1, 2, 3, 4, 6, 8])]
    after = rng.choice(["-", "-", "s%d" % rng.randint(0, 3), "m" + some_function(rng), "q" + some_test(rng), "z%d" % some()])
    return ["f", j, some_test(rng), rng.choice([0, 1, 2, 4, 5, 6, 8, 11, 15, 15, 15]), rng.choice([0, 1, 1, 2, 3, 4, 5, 6]), after]


def some_case(rng):
    streams, zips = [], 0
    if rng.random() < 0.15:  # a source that can be read once, beside itself further on: both sides read it in turns
        streams, zips = [["g", rng.randint(-3, 5), some_step(rng)], ["s", 0, rng.randint(1, 4)], ["z", *rng.sample([0, 1], 2)]], 1
    for j in range(len(streams), rng.randint(1, 7)):
        earlier = lambda: max(rng.randrange(j), rng.randrange(j))
        kind = rng.choice("iiiiiggr") if j == 0 else rng.choice("iiigrmmmmmssssszzzzz")
        if kind == "z" and zips == 3:
            kind = "m"  # every zip can double what one element holds
        zips += kind == "z"
        left = earlier() if j else 0
        near = [k for k in range(j) if below(streams, k) & below(streams, left)]  # made of the same source, or of it
        right = rng.choice(near) if j and rng.random() < 0.5 else rng.randrange(j) if j else 0
        streams.append({"r": lambda: ["r", rng.randint(-3, 9)], "m": lambda: ["m", earlier(), some_function(rng)],
                        "s": lambda: ["s", earlier(), rng.randint(0, 4)], "z": lambda: ["z", *rng.sample([left, right], 2)]
                        }.get(kind, lambda: [kind, rng.randint(-3, 5), some_step(rng)])())
    reads = [some_read(rng, streams)]
    for _ in range(rng.randint(0, 4)):
        reads.append(["again"] if rng.random() < 0.3 else some_read(rng, streams))
    return {"streams": [[str(w) for w in s] for s in streams], "reads": [[str(w) for w in r] for r in reads]}


def line(c):
    return " | ".join(" ; ".join(" ".join(ws) for ws in c[part]) for part in ("streams", "reads"))


# ---- the functions and tests of a case; a number is an int, a pair a tuple of two

def total(v):
    return total(v[0]) + total(v[1]) if isinstance(v, tuple) else v


def each(f, v):
    return (each(f, v[0]), each(f, v[1])) if isinstance(v, tuple) else f(v)


def function(w):
    k = [int(x) for x in w[1:].split(",") if x]
    return {"i": lambda v: v, "s": total, "a": lambda v: each(lambda x: x + k[0], v), "x": lambda v: each(lambda x: x * k[0], v),
            "k": lambda v: each(lambda x: (x * k[0] + k[1]) % k[2], v)}[w[0]]


def passes(w):
    k = [int(x) for x in w[1:].split(",") if x]
    return {"m": lambda v: total(v) % k[0] == k[1], "g": lambda v: total(v) > k[0], "y": lambda v: True, "n": lambda v: False}[w[0]]


def show(v):
    return "(%s:%s)" % (show(v[0]), show(v[1])) if isinstance(v, tuple) else str(v)


def show_all(vs):
    return ",".join(map(show, vs)) or "-"


def show_calls(c, calls, kinds="im"):
    """The calls of the `next` of every plain source and of every map; or of the read-once sources, `g`."""
    return ".".join(str(calls.get(j, 0)) for j, s in enumerate(c["streams"]) if s[0] in kinds) or "-"


class Stop(Exception):
    """What a function of the case raises when it is called once too often."""


class Again:
    """An iterable that can be read again and again, as a list can."""

    def __init__(self, start):
        self.start = start

    def __iter__(self):
        return self.start()


def python_case(m, c):
    calls, ever, made = {}, {}, []  # the calls of this read; those since the start
    stop, started = {}, [0]  # at which call a function raises; how many generators with a clean-up are open

    def counted(j, f):
        def call(v):
            for count in (calls, ever):
                count[j] = count.get(j, 0) + 1
            if calls[j] > 5000:
                sys.exit("python: a read does not end: " + line(c))
            if j in stop and calls[j] >= stop[j]:
                raise Stop
            return f(v)
        return call

    def steps(a, f):
        while True:
            yield a
            a = f(a)

    def closing(a, f):
        started[0] += 1
        try:
            yield from steps(a, f)
        finally:
            started[0] -= 1

    # A plain source is made in one of four ways. Where the brick has a function beside a method, both are used.
    for j, (kind, *w) in enumerate(c["streams"]):
        if kind == "r":
            made.append(m.repeat(int(w[0])))
        elif kind == "g":
            made.append(m.from_iterable(steps(int(w[0]), counted(j, function(w[1])))))
        elif kind == "i":
            a, f = int(w[0]), counted(j, function(w[1]))
            start = lambda a=a, f=f: closing(a, f)
            made.append([lambda: m.stream(a, f), lambda: m.iterate(f, a), lambda: m.from_iterable(Again(start)),
                         lambda: m.Stream(start)][(j + a) % 4]())
        else:
            s = made[int(w[0])]
            made.append(s.skip(int(w[1])) if kind == "s" else s.zip(made[int(w[1])]) if kind == "z"
                        else m.map_stream(counted(j, function(w[1])), s) if j % 2 else s.map(counted(j, function(w[1]))))

    def reader(kind, s, n, stops, after=""):
        got = []
        if stops:
            s = s.map(lambda v: (got.append(v), v)[1])  # writes down what came out, also when the read is stopped

        def read():
            got.clear()
            stop.update(stops)
            try:
                text = show_all(m.take(s, n) if n % 2 else s.take(n))
            except Stop:
                text = show_all(got) + "!"
            if kind != "b" or text[-1] != "!":
                text += ";" + show_calls(c, calls)
            if kind == "f":
                text += ";%d" % calls.get("test", 0) + (";%d" % calls.get("after", 0) if after[0] in "mq" else "")
            return text + (" and %d not cleaned up" % started[0] if started[0] else "")
        return read

    def filtered(s, p, fuel, after):
        test, kind, arg = counted("test", passes(p)), after[0], after[1:]
        s = m.filter_stream(test, s) if fuel % 2 else s.filter(test)
        return (s.skip(int(arg)) if kind == "s" else s.map(counted("after", function(arg))) if kind == "m"
                else s.filter(counted("after", passes(arg))) if kind == "q" else s.zip(made[int(arg)]) if kind == "z" else s)

    out, read = [show_calls(c, calls)], None
    for r in c["reads"]:
        calls.clear()
        stop.clear()
        if r[0] == "t":
            read = reader("t", made[int(r[1])], int(r[2]), {})
        elif r[0] == "b":
            read = reader("b", made[int(r[1])], int(r[2]), {int(r[3]): int(r[4])})
        elif r[0] == "f":
            read = reader("f", filtered(made[int(r[1])], r[2], int(r[3]), r[5]), int(r[4]), {"test": int(r[3]) + 1}, r[5])
        out.append(read())
    return " | ".join(out + [show_calls(c, ever, "g")])


def run_python(cases):
    m = python_brick(2, "stream")
    return [python_case(m, c) for c in cases]


def lunna_case(fn, lunna, c):
    """The lunna stream is the model: a function from a position to the element. As in the Lean driver, an
    element is a value and how far each stream below had been read to have it: {(place, number): how many}."""
    host = lambda f: lunna.Builtin(f, 1, "fn")
    value = lambda f: host(lambda x: (f(x[0]), x[1]))
    test = lambda w: host(lambda x: passes(w)(x[0]))
    pair = host(lambda x: ((x[0][0], x[1][0]), {**x[0][1], **x[1][1]}))

    def meter(place, j, s):
        seen = {}

        def get(i):
            if i not in seen:
                v, far = lunna.call(s, [i])
                seen[i] = (v, {**far, (place, j): i + 1})
            return seen[i]
        return host(get)

    def build(place, j):
        kind, *w = c["streams"][j]
        if kind == "r":
            return fn("repeat_of")((int(w[0]), {}))
        if kind in "ig":
            return meter(place, j, fn("iterate")((int(w[0]), {}), value(function(w[1]))))
        if kind == "m":
            return meter(place, j, fn("smap")(value(function(w[1])), build(place, int(w[0]))))
        if kind == "s":
            return fn("skip")(int(w[1]), build(place, int(w[0])))
        return fn("smap")(pair, fn("zip")(build(place + "l", int(w[0])), build(place + "r", int(w[1]))))

    ever = {}  # how far each read-once source was read, by all the reads

    def calls(xs):
        far, count = {}, {}
        for _, seen in xs:
            for k, n in seen.items():
                far[k] = max(far.get(k, 0), n)
        for (_, j), n in far.items():
            ever[j] = max(ever.get(j, 0), n - 1)
            count[j] = count.get(j, 0) + n - (c["streams"][j][0] == "i")
        return count

    def stopped(j, n, e, k):
        s = build("", j)
        ends = next((i for i in range(n + 1) if calls(fn("take")(i, s)).get(e, 0) >= k), n + 1)
        xs = fn("take")(min(ends - 1, n), s)
        return show_all([v for v, _ in xs]) + ("!" if ends <= n else ";" + show_calls(c, calls(xs)))

    def filtered(j, p, fuel, n, after):
        s, kind, arg = build("l", j), after[0], after[1:]
        right = build("r", int(arg)) if kind == "z" else None
        passed = lambda f, n: fn("filter_take")(test(p), s, f, n)

        def up_to(f):  # the answer when the filter looks at the first f elements
            xs = passed(f, n + int(arg) if kind == "s" else f if kind == "q" else n)
            listed = host(lambda i: xs[i] if i < len(xs) else (0, {}))
            if kind == "s":
                return fn("take")(max(len(xs) - int(arg), 0), fn("skip")(int(arg), listed))
            if kind == "q":
                return fn("filter_take")(test(arg), listed, len(xs), n)
            if kind == "m":
                return fn("take")(len(xs), fn("smap")(value(function(arg)), listed))
            return fn("take")(len(xs), fn("smap")(pair, fn("zip")(listed, right))) if kind == "z" else xs

        looked = next((f for f in range(fuel + 1) if len(up_to(f)) == n), fuel + 1)
        got = up_to(fuel)
        had = fn("take")(looked, s) + (fn("take")(len(got), right) if kind == "z" else ())
        return ";".join([show_all([v for v, _ in got]) + "!" * (looked > fuel), show_calls(c, calls(had)), str(looked)]
                        + ([str(len(got))] if kind == "m" else [str(len(passed(min(looked, fuel), fuel)))] if kind == "q" else []))

    out = [show_calls(c, {})]
    for r in c["reads"]:
        if r[0] == "t":
            xs = fn("take")(int(r[2]), build("", int(r[1])))
            out.append(show_all([v for v, _ in xs]) + ";" + show_calls(c, calls(xs)))
        elif r[0] == "b":
            out.append(stopped(*map(int, r[1:])))
        else:
            out.append(filtered(int(r[1]), r[2], int(r[3]), int(r[4]), r[5]) if r[0] == "f" else out[-1])
    return " | ".join(out + [show_calls(c, ever, "g")])


def run_lunna(cases):
    fn = lunna_model(2, "stream")
    return [lunna_case(fn, fn.lunna, c) for c in cases]


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261224)
    cases = [some_case(rng) for _ in range(n)]
    lines = [line(c) for c in cases]
    lean = lean_rows("StreamDiff", lines)
    unasked = lambda rows: [r + w[w.rindex(" | "):] for r, w in zip(rows, lean)]  # no read-once source: its count is Lean's
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_json(["npx", "tsx", os.path.join(ROOT, "scripts", "stream_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = unasked(run_json(["go", "run", "."], os.path.join(ROOT, "scripts", "stream_diff_go"), cases))
    if shutil.which("cargo"):
        langs["rust"] = unasked(rust_example("uncode-level2", "stream_diff", "".join(x + "\n" for x in lines)).splitlines())
    langs["lunna (model)"] = run_lunna(cases)
    plain = "no read-once source"
    events, notes = sum(len(c["reads"]) for c in cases), {"go": plain, "rust": plain}
    sys.exit(1 if report(langs, lean, lines.__getitem__, lambda lang: "; ".join(filter(None, ["%d events" % events, notes.get(lang, "")])), skipped=True) else 0)


if __name__ == "__main__":
    main()
