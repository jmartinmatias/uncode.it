"""Compare the pool with its Lean definitions, on random histories.

The rules of the pool (proofs/lean/Uncode/Level2.lean, section pool: never more resources than the
size, nobody waits needlessly, a resource given back goes to the first in line, a closed pool hands out
nothing and all it made is destroyed) are about two machines: `pStart`, `pAcquire`, `pRelease`,
`pGiveUp`, `pSound` count resources and keep the line; `plStart`, `plAcquire`, `plRelease`, `plClose`,
`plAccounted` follow every resource to the closing and have no line. This runs both on one history,
through Lean's interpreter (proofs/lean/diff/PoolDiff.lean), beside the real pool in Python (threads and
asyncio), TypeScript and Go, and beside the models in Rust and lunna. After every instant these must be
the same: who was served, gave up, was refused or saw the making fail; who is still in line; how many
resources lie idle, are out, were made and were destroyed. Where resources can be told apart, the drivers
also look for one with two holders and for a destroyed one handed out. The Python drivers check what the
pool's hooks were told, the TypeScript driver that no timer is left behind.
Not a proof that the code is right: a check that they agree on every case tried.

    python3 scripts/pool_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present

A case is a size of 0 to 4, some resources made beforehand, and up to 14 instants at which someone comes;
after a closing, often some more at which the rest is given back. At an instant the limits that run out
come first, as with debounce. Then one caller gives back, gives back what is not
out, or closes, a few times over, and may ask in the same breath, before anyone just served has had its
turn; others may ask with it, or close. The next instant begins when all is quiet. An asker's limit is
the pool's own or its own, 0 to 8 ticks or none. Making fails now and then.

The clocks: scripts/diff_clock.py and .ts. Python's threads are real, but `Turns` below lets one run at
a time and those just woken last, so no answer hangs on the machine. Go has no clock to move: a limit is
a context cancelled by hand, and `runtime.Stack` says when every asker is at rest. Where the limit is
the pool's own and one asks at a time, Go plays the case on the real clock (scripts/diff_clock_go).

Some cases add what only some languages have:
- asyncio: whoever gives up is cancelled instead of having a limit, also in the breath of a release,
  before one just served has had its turn (such a case goes to asyncio and lunna alone);
- Python: whoever comes after a closing was already at the pool's lock when it closed;
- threads: a resource held too long (`max_idle_time`) is destroyed when it comes back. The machines know
  no age, so the room it leaves is counted as idle;
- Python and TypeScript: destroying a resource fails. It counts as destroyed all the same;
- Go: resources that cannot be compared, or that are all equal;
- Go and Rust: a size of 0, which they take as 1, against the machines with a size of 1;
- the models in Rust and lunna: several in line under one name. In the other languages an asker has no
  name, and these cases are not given to them.

Not given: to TypeScript, limits that differ within one pool (it has one for all), and with them a
making that fails while others ask: they are not told that there is room again (the spec says so, as not
changed). To Go, a close (it has none) and a pool not filled beforehand (it makes all at the start). To
Rust, a close, and a making that fails (its maker cannot).
Left out, as the machines or the spec say nothing:
- which idle resource is taken next (Python and Go the oldest, TypeScript and Rust the newest);
- what becomes of the line when the pool closes. TypeScript and Python are held to what SPEC.md says:
  everyone in line is told at once that the pool closed;
- a making that takes time, health checks that say no, limits too long for a timer;
- in Go, which error a cancelled context gives on a pool with a limit, and a context cancelled before
  the asking;
- the order of the answers within one instant;
- one holder giving back what has already gone to another, which no pool here can tell.
"""
import asyncio
import os
import random
import shutil
import sys
import threading
import types

from diff_clock import TICK_MS, HandClock, run
from diff_common import ROOT, lean_rows, lunna_model, python_brick, report, run_json, rust_example

NEVER = 10 ** 6  # ticks: no limit


def some_case(rng):
    twins = rng.random() < 0.08  # two names for all who ask: for the models only
    filled = twins or rng.random() < 0.6  # and never closed: what Go's pool can play
    size = rng.choice([1, 1, 1, 2, 2, 3, 4] if filled else [0, 1, 1, 2, 2, 2, 3, 3, 4])
    pre = size if filled else rng.choice([0, 0, rng.randint(0, size), size])
    pools_own, slow = not twins and rng.random() < 0.7, rng.random() < 0.5
    cancels = not pools_own and not twins and rng.random() < 0.5  # asyncio: whoever gives up is cancelled
    common = rng.choice([None, None, 0, 1, 2, 3, 5, 8])
    count = rng.randint(1, 14)
    close_at = -1 if filled or rng.random() < 0.2 else rng.randrange(count)
    calm = filled and pools_own and common and rng.random() < 0.7  # one who asks at a time: Go can play it on the real clock
    busy = 1 if calm else 3 if twins else rng.choice([1, 2, 2, 3])  # how many ask, against how many give back
    groups, limits, t, n = [], {}, 0, 0
    for i in range(count):
        t += rng.choice([1 if calm else 0, 1, 1, 1, 2, 3])
        steps = [rng.choice(["r%d" % rng.randint(0, 3)] * 6 + ["x"]) for _ in range(rng.choice([0, 0, 0, 0, 1, 1, 2] if calm else [0, 0, 1, 1, 1, 2, 3]))]
        closing = i == close_at or (close_at >= 0 and i > close_at and rng.random() < 0.05)
        if closing:
            steps.insert(rng.randint(0, len(steps)), "c")
            steps[:0] = ["r%d" % rng.randint(0, 3)] * rng.randint(0, 1)
        elif cancels and not 0 <= close_at < i:
            steps = [x for s in steps for x in [s] + ["u%d" % rng.choice([0, 0, 1, 2])] * rng.choice([0, 1])]
        asks = rng.choice([0, 1, 1, busy, busy if filled or close_at >= 0 else 0]) if steps else rng.choice([1, 1, busy, busy])
        for _ in range(asks):
            n += 1
            fails = rng.random() < (0.1 if filled else 0.3) if asks == 1 else not pools_own and rng.random() < 0.15
            steps.append("%s%d" % ("f" if fails else "a", n))
            limits[n] = common if pools_own else rng.choice([None, None, 0, 1, 2, 3, 5, 8])
        if closing and asks and all(limits[n - k] != 0 for k in range(asks)) and rng.random() < 0.4:  # someone asked just before
            steps.remove("c")
            steps.insert(len(steps) - rng.randrange(asks), "c")
        groups.append([t, steps])
    if close_at >= 0 and rng.random() < 0.6:  # everything comes back
        groups += [[t + 1 + i, ["r%d" % rng.randint(0, 3)]] for i in range(5)]
    if twins:  # those still in line show in what order they stand
        groups += [[t, ["r0"]] for _ in range(12)]
    asked = {int(s[1:]): t for t, steps in groups for s in steps if s[0] in "af"}
    due = {}
    for k, d in limits.items():
        if d:
            due.setdefault(asked[k] + d, []).append("g%d" % k)
    out = [[t, [], []] for t in due if t not in {t for t, _ in groups}]  # nothing else happens then
    for t, steps in groups:
        at_once = ["g%s" % s[1:] for s in steps if s[0] in "af" and limits[int(s[1:])] == 0]
        out.append([t, steps, at_once])
    out.sort(key=lambda g: g[0])
    out = [[t, due.pop(t, []), steps, at_once] for t, steps, at_once in out]
    if twins:
        out = [[t] + [[s if s[0] not in "afg" else "%s%d" % (s[0], int(s[1:]) % 2 + 1) for s in steps] for steps in g] for t, *g in out]
    c = {"size": size, "pre": pre, "own": pools_own, "limit": common if pools_own else None,
         "limits": [limits[k] for k in sorted(limits)], "slow": slow, "cancels": cancels, "twins": twins, "groups": out,
         "stubborn": rng.random() < 0.7,  # destroying fails
         "kind": rng.choice([0, 0, 1, 2]),  # of Go's resources: pointers, not comparable, all equal
         "zero": size == 1 and rng.random() < 0.3}  # Go and Rust are given a size of 0
    c["old"] = filled and not has(c, "f") and rng.random() < 0.4  # a resource can be too old when it comes back
    return c


def line(c, size=None):
    return "%d %d ; %s" % (c["size"] if size is None else size, c["pre"], " ".join(",".join(due + steps + at_once) for _, due, steps, at_once in c["groups"]))


def has(c, step):
    return any(s[0] == step for g in c["groups"] for s in g[2])


def for_threads(c):
    return not c["twins"] and not has(c, "u")


def for_asyncio(c):
    return not c["twins"]


def for_ts(c):
    return c["own"] and not c["twins"]


def for_go(c):
    return for_threads(c) and c["size"] > 0 and c["pre"] == c["size"] and not has(c, "c")


def for_rust(c):
    return not has(c, "u") and c["size"] > 0 and not has(c, "c") and not (has(c, "f") and c["pre"] < c["size"])


class Book:
    """What the test sees of one pool: what was made and destroyed, who holds what, who said what.
    `me` tells who is running: the thread or the task."""

    def __init__(self, c, me):
        self.stubborn, self.me, self.failing, self.closed = c["stubborn"], me, set(), False
        self.made, self.gone, self.held, self.new, self.said, self.asked = [], [], [], [], {}, {}
        self.taken, self.back = [], []  # handed out, and given back before the closing
        self.heard = {"on_create": [], "on_acquire": [], "on_release": []}  # what the pool's hooks were told

    def options(self, **more):
        return dict(more, on_destroy=self.destroy, **{name: told.append for name, told in self.heard.items()})

    def make(self):
        if self.me() in self.failing:
            raise ValueError("no")
        self.made.append(object())
        return self.made[-1]

    def destroy(self, resource):
        self.gone.append(resource)
        if self.stubborn:
            raise OSError("it does not go quietly")

    def begin(self, steps):
        """An instant begins. Gives the steps, each with what it gives back and whether that is out."""
        self.new, self.said = [], {}
        out = [r for r in self.made if not any(r is x for _, x in self.held)]
        spare = out[0] if out else object()
        self.late = {s for i, s in enumerate(steps) if self.closed or "c" in steps[:i]}  # they come after the closing
        todo = []
        for s in steps:
            is_out = s[0] == "r" and len(self.held) > 0
            todo.append((s, self.held.pop(int(s[1:]) % len(self.held))[1] if is_out else spare, is_out))
        return todo

    def asks(self, step):
        if step[0] == "f":
            self.failing.add(self.me())
        n = int(step[1:])
        self.asked[n] = step in self.late
        return n

    def served(self, n, resource):
        del self.asked[n]
        self.said[n] = ""
        self.new.append((n, resource))
        self.taken.append(resource)

    def not_served(self, n, how):
        came_late = self.asked.pop(n)
        if how != "x" or came_late:  # else it was in line at the closing: the machines say nothing of it
            self.said[n] = how

    def gave(self, resource, is_out):
        if not self.closed and is_out:
            self.back.append(resource)
        elif not self.closed:
            self.said[0] = "?a release of nothing passed"

    def token(self, idle, out, made, gone, counted):
        """How things stand after an instant. `counted` is what the pool says it made and destroyed; it
        need not count one that failed to go."""
        self.held += sorted(self.new, key=lambda x: x[0])
        said = ",".join("%d%s" % (n, self.said[n]) for n in sorted(self.said)) or "-"
        in_line = "*" if self.closed else ",".join(map(str, sorted(self.asked))) or "-"
        odd = ""
        if counted[0] != len(self.made) or counted[1] != len(self.gone) and not self.stubborn:
            odd += "?counts"
        if len({id(r) for _, r in self.held}) != len(self.held) or any(r is g for _, r in self.held for g in self.gone):
            odd += "?shared"
        if [sorted(map(id, told)) for told in self.heard.values()] != [sorted(map(id, rs)) for rs in (self.made, self.taken, self.back)]:
            odd += "?hooks"
        if self.closed and self.asked:
            odd += "?in line at the closing, and not told of it at once"
        return "%s/%s/%d,%d,%d,%d%s" % (said, in_line, idle, out, made, gone, odd)


class Turns:
    """Real threads that run one at a time. `ask(f)` runs f in a new thread until it ends or waits; one
    that is notified, or whose wait runs out, goes on when `settle` lets it. With `door` the thread stops
    before it first takes the pool's lock, until `let_in`. `RLock` and `Future` are what the pool gets in
    place of those of `threading` and `concurrent.futures`; the waits run on the clock."""

    def __init__(self, clock):
        self.clock, self.back, self.ready, self.doors, self.at_the_door = clock, threading.Semaphore(0), [], {}, []
        turns = self

        class RLock:
            def __init__(self):
                self.real = threading.RLock()

            def __enter__(self):
                stop = turns.doors.pop(threading.current_thread(), None)
                if stop:
                    turns.at_the_door.append(stop)
                    turns.back.release()
                    stop.acquire()
                return self.real.__enter__()

            def __exit__(self, *e):
                return self.real.__exit__(*e)

        class Condition:
            def __init__(self, lock=None):
                self.lock, self.line = lock or RLock(), []

            def __enter__(self):
                return self.lock.__enter__()

            def __exit__(self, *e):
                return self.lock.__exit__(*e)

            def wait(self, timeout=None):
                me = types.SimpleNamespace(go=threading.Semaphore(0), told=False)
                self.line.append(me)
                timer = turns.clock.threading.Timer(NEVER if timeout is None else timeout, self._over, [me])
                timer.start()
                held = self.lock.real._release_save()
                turns.back.release()
                me.go.acquire()
                self.lock.real._acquire_restore(held)
                timer.cancel()
                return me.told

            def _over(self, me):
                if me in self.line:
                    self.line.remove(me)
                    turns.ready.append(me.go)

            def notify(self, n=1):
                for me in self.line[:n]:
                    me.told = True
                    turns.ready.append(me.go)
                del self.line[:n]

            def notify_all(self):
                self.notify(len(self.line))

        class Future:
            """A turn in the pool's line."""

            def __init__(self):
                self.turn, self.given = Condition(), []

            def done(self):
                return bool(self.given)

            def set_result(self, what):
                with self.turn:
                    assert not self.given, "told twice"
                    self.given.append(what)
                    self.turn.notify()

            def result(self, timeout=None):
                with self.turn:
                    if not self.given:
                        self.turn.wait(timeout)
                    if not self.given:
                        raise TimeoutError
                    return self.given[0]

        self.RLock, self.Future = RLock, Future

    def ask(self, f, door=False):
        def body():
            try:
                f()
            finally:
                self.back.release()
        thread = threading.Thread(target=body, daemon=True)
        if door:
            self.doors[thread] = threading.Semaphore(0)
        thread.start()
        self.back.acquire()

    def go_on(self, stopped):
        while stopped:
            stopped.pop(0).release()
            self.back.acquire()

    def let_in(self):
        self.go_on(self.at_the_door)

    def settle(self):
        self.go_on(self.ready)


def seconds(ticks):
    return (NEVER if ticks is None else ticks) * TICK_MS / 1000.0


def one_breath(steps):
    """The steps by who takes them: the caller does all up to its own asking; every other step is of someone else."""
    asks = [i for i, s in enumerate(steps) if s[0][0] in "af"]
    cut = asks[0] + 1 if asks else len(steps)
    return [steps[:cut]] + [[s] for s in steps[cut:]]


def python_one(module, c):
    clock, book = HandClock(), Book(c, threading.current_thread)
    turns = Turns(clock)
    clock.install(module)
    module.threading.RLock, module.ThreadFuture = turns.RLock, turns.Future
    module.logger.disabled = True  # it logs every destroying that fails
    options = book.options(size=c["size"], min_size=c["pre"], timeout=seconds(c["limit"]), max_idle_time=seconds(1.5 if c["old"] else 4 * NEVER))
    if c["slow"]:
        pool, take, give = module.pool(book.make, options), module.acquire, module.release
    else:
        pool, take, give = module.Pool(book.make, module.PoolOptions(**options)), module.Pool.acquire, module.Pool.release
    if c["slow"] and c["old"]:
        pool.options.min_size = 0  # one too old is not made anew before someone needs it

    def do(step, resource, is_out):
        try:
            if step == "c":
                book.closed = True
                pool.close()
            elif step[0] in "af":
                n = book.asks(step)
                try:
                    book.served(n, take(pool) if c["own"] else take(pool, seconds(c["limits"][n - 1])))
                except module.PoolTimeoutError:
                    book.not_served(n, "-")
                except module.PoolError as e:
                    book.not_served(n, "!" if isinstance(e.__cause__, ValueError) else "x")
            else:
                try:
                    give(pool, resource)
                    book.gave(resource, is_out)
                except module.PoolError:
                    if is_out:
                        book.said[0] = "?a release was refused"
        except Exception as e:
            book.said[0] = "?%r" % e

    row = []
    for t, due, steps, at_once in c["groups"]:
        todo = book.begin(steps)
        clock.run_to(t)
        turns.settle()
        closing = steps.index("c") + 1 if c["slow"] and "c" in steps else len(steps)
        for step in todo[closing:]:  # they saw an open pool, and get its lock after the closing
            turns.ask(lambda: do(*step), door=True)
        for part in one_breath(todo[:closing]):
            turns.ask(lambda: [do(*step) for step in part])
        turns.let_in()
        turns.settle()
        clock.run_to(t)
        turns.settle()
        s = pool.get_stats()
        idle, made, gone = s["available"], s["total_created"], len(book.gone)
        if c["old"]:  # the room left by one too old counts as idle
            idle, made, gone = idle + c["size"] - (made - gone), c["size"], 0
        row.append(book.token(idle, s["in_use"], made, gone, (s["total_created"], s["total_destroyed"])))
    while clock._due:  # let every thread end
        clock.run_out()
        turns.settle()
    return " ".join(row) + ("?never told" if book.asked else "")


async def python_async_one(loop, module, c):
    book = Book(c, asyncio.current_task)

    async def make():
        await asyncio.sleep(0)
        return book.make()

    pool = module.AsyncPool(make if c["slow"] else book.make, module.PoolOptions(**book.options(size=c["size"], timeout=seconds(c["limit"]))))
    first = [await pool.acquire() for _ in range(c["pre"])]
    for r in first:
        await pool.release(r)
    book.taken += first
    book.back += first

    task_of, cancelled = {}, set()

    def cancel(n):
        cancelled.add(n)
        task_of[n].cancel()

    async def do(step, resource, is_out):
        if step == "c":
            book.closed = True
            try:
                await pool.close()
            except OSError:
                pass
        elif step[0] in "af":
            n = book.asks(step)
            task_of[n] = asyncio.current_task()
            try:
                book.served(n, await (pool.acquire() if c["own"] or c["cancels"] else pool.acquire(seconds(c["limits"][n - 1]))))
            except (asyncio.CancelledError, module.PoolTimeoutError):
                book.not_served(n, "-")
            except module.PoolError:
                book.not_served(n, "x")
            except ValueError:
                book.not_served(n, "!")
        elif step[0] == "u":
            no_answer = [n for n in book.asked if n not in cancelled]
            if no_answer:
                cancel(no_answer[int(step[1:]) % len(no_answer)])
        else:
            try:
                await pool.release(resource)
                book.gave(resource, is_out)
            except module.PoolError:
                if is_out:
                    book.said[0] = "?a release was refused"
            except OSError:
                if not book.closed:
                    book.said[0] = "?destroyed by an open pool"

    async def do_all(steps):
        try:
            for step in steps:
                await do(*step)
        except Exception as e:
            book.said[0] = "?%r" % e

    async def give_up(gone):
        for g in gone if c["cancels"] else []:
            cancel(int(g[1:]))
        await loop.settle(40)

    row = []
    for t, due, steps, at_once in c["groups"]:
        todo = book.begin(steps)
        await loop.at(t)
        await give_up(due)
        closing = steps.index("c") if c["slow"] and "c" in steps else len(steps)
        tasks = [asyncio.ensure_future(do_all(part)) for part in one_breath(todo[:closing])]
        await loop.settle(40)
        if todo[closing:]:  # the closing, and who comes in the same breath
            tasks += [asyncio.ensure_future(do_all([step])) for step in todo[closing:]]
            await loop.settle(40)
        await give_up(at_once)
        row.append(book.token(len(pool._available), len(pool._in_use), pool._total_created, len(book.gone), (pool._total_created, pool._total_destroyed)))
    await loop.at(3 * NEVER)  # by then every limit has run out
    return " ".join(row) + ("?never told" if book.asked else "")


def run_python(cases):
    module = python_brick(2, "pool")
    return [python_one(module, c) for c in cases]


def run_python_async(cases):
    module = python_brick(2, "pool")
    return [run(lambda loop: python_async_one(loop, module, c)) for c in cases]


def run_lunna(cases):
    fn = lunna_model(2, "pool")

    def one(c):
        size, p, l = c["size"], fn("run")(1, 0, 0), fn("l_run")(1, 0, 0)  # both start with nothing
        for i in range(c["pre"]):
            p, l = fn("acquire")(size, p, i)["state"], fn("l_acquire")(size, l)
        for i in range(c["pre"]):
            p, l = fn("release")(p)["state"], fn("l_release")(l)
        held, row = [], []
        for _, due, steps, at_once in c["groups"]:
            new, said = [], []

            def give():
                nonlocal p, l
                l = fn("l_release")(l)
                if not l["closed"]:
                    got = fn("release")(p)
                    p = got["state"]
                    if got["to"] is not None:
                        l = fn("l_acquire")(size, l)
                        said.append((got["to"], ""))
                        new.append(got["to"])

            for s in due + steps + at_once:
                n = int(s[1:] or 0)
                if s[0] in "af":
                    after = fn("l_acquire")(size, l)
                    if l["closed"]:
                        said.append((n, "x" if after == l else ""))
                        l = after
                    elif s[0] == "f" and after["made"] > l["made"]:
                        said.append((n, "!"))
                    else:
                        got = fn("acquire")(size, p, n)
                        p, l = got["state"], after
                        if got["served"]:
                            said.append((n, ""))
                            new.append(n)
                elif s == "c":
                    l = fn("l_close")(l)
                elif s[0] == "g":
                    left = fn("give_up")(p, n)
                    if not l["closed"] and left != p:
                        p = left
                        said.append((n, "-"))
                elif s[0] == "u":
                    no_answer = new + list(p["waiting"])
                    if no_answer:
                        n = no_answer[n % len(no_answer)]
                        if n in new:
                            new.remove(n)
                            said.remove((n, ""))
                            give()
                        else:
                            p = fn("give_up")(p, n)
                        said.append((n, "-"))
                else:
                    if s != "x" and held:
                        held.pop(n % len(held))
                    elif l["in_use"]:
                        continue  # not out, and others are: the machines only count
                    give()
            held += sorted(new)
            odd = "" if l["closed"] or (p["idle"], p["in_use"]) == (l["idle"], l["in_use"]) else "?two-machines-differ"
            odd += "" if fn("sound")(size, p) else "?unsound"
            odd += "" if fn("accounted")(l) else "?lost"
            row.append("%s/%s/%d,%d,%d,%d%s" % (",".join("%d%s" % x for x in sorted(said, key=lambda x: x[0])) or "-",
                                                "*" if l["closed"] else ",".join(map(str, p["waiting"])) or "-",
                                                l["idle"], l["in_use"], l["made"], l["destroyed"], odd))
        return " ".join(row)
    return [one(c) for c in cases]


def run_ts(cases):
    return run_json(["npx", "tsx", os.path.join(ROOT, "scripts", "pool_diff_ts.ts")], ROOT, cases)


def run_go(cases):
    return run_json(["go", "run", "."], os.path.join(ROOT, "scripts", "pool_diff_go"), cases)


def run_rust(cases):
    return rust_example("uncode-level2", "pool_diff", "".join(line(c, 0 if c["zero"] else None) + "\n" for c in cases)).splitlines()


def some(cases, wanted, answer):
    """The answers for the cases that are `wanted`, and None for the others."""
    rows = iter(answer([c for c in cases if wanted(c)]))
    return [next(rows) if wanted(c) else None for c in cases]


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261225)
    cases = [some_case(rng) for _ in range(n)]
    lines = [line(c) for c in cases]
    langs = {"python": some(cases, for_threads, run_python), "python asyncio": some(cases, for_asyncio, run_python_async)}
    if shutil.which("node"):
        langs["typescript"] = some(cases, for_ts, run_ts)
    if shutil.which("go"):
        langs["go"] = some(cases, for_go, run_go)
    if shutil.which("cargo"):
        langs["rust (model)"] = some(cases, for_rust, run_rust)
    langs["lunna (model)"] = run_lunna(cases)
    sys.exit(1 if report(langs, lean_rows("PoolDiff", lines), lines.__getitem__, "%d events" % (sum(len(g[2]) for c in cases for g in c["groups"])), skipped=True) else 0)


if __name__ == "__main__":
    main()
