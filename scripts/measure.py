#!/usr/bin/env python3
"""Measure how long the chain, the gate, the keeper, the toolbox and verify/ take as a log grows.

    python3 scripts/measure.py --quick     lengths 100, 300 and 1000, under a minute, written to a temporary folder
    python3 scripts/measure.py             lengths 100 to 100 000, written to reports/measurements/<date>.json and .md
    python3 scripts/measure.py --lengths 1000000 --budget 600     one more length, each language stopped after 600 s

A full run can be stopped and started again: what is already in the json of that date is kept
(per language and length) unless --again is given. --report writes the .md again from the json.

What is measured, in Python, TypeScript and Go, on a log of n records:
  chain.append     one append to a chain of n links (the log itself, in memory)
  chain.verify     verify of the whole chain
  gate.request     one request on the log, in memory, no keeper
  keeper.load      the keeper's load of the log file
  keeper.request   one request through the keeper: lock, load, check, append, save with its syncs
  keeper.request.tmpfs   the same on a memory file system, where a sync costs nothing
  toolbox.call     one whole call of an allowed tool
and, as programs started from a shell: each of the three checkers of verify/, and verify/verify.sh.

Each figure is the median of 7 runs after 2 warm-ups (3 runs after 1 warm-up when one run takes
over 30 s; 1 run and no warm-up when it takes over 5 minutes), with the smallest and the largest.

The log is not built through the keeper (that is measured apart, at small lengths: it is slow).
It is built link by link with the level 0 hash brick, saved with the keeper's own save, and each
language's audit must accept it before anything is measured.
"""
import argparse
import datetime
import json
import os
import platform
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(ROOT, "scripts", "measure")
RULES = {"free": {"approval": False}}
WHO = "agent:a"
OPS = ["chain.append", "chain.verify", "gate.request", "keeper.load", "keeper.request", "keeper.request.tmpfs", "toolbox.call"]
VERIFY_OPS = ["verify.python", "verify.typescript", "verify.go", "verify.sh"]
LANGUAGES = ["python", "typescript", "go"]
SLOW, VERY_SLOW = 30.0, 300.0


# ---- shared by the driver and the Python worker ----
def bricks():
    sys.path.insert(0, os.path.join(ROOT, "implementations", "python"))  # this folder, never a level folder
    from bricks import brick
    return brick


def when_of(i: int) -> str:
    base = datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc)
    return (base + datetime.timedelta(seconds=i)).strftime("%Y-%m-%dT%H:%M:%SZ")


def timed(fn, setup=None, runs=7, warmups=2):
    """Time fn: {runs: [seconds], median, min, max, warmups}. setup runs before each call, untimed."""
    def once():
        if setup:
            setup()
        t = time.perf_counter()
        fn()
        return time.perf_counter() - t
    first = once()
    if first > VERY_SLOW or (warmups == 0 and runs == 1):
        times, warmups = [first], 0
    elif warmups == 0:
        times = [first] + [once() for _ in range(runs - 1)]
    else:
        if first > SLOW:
            runs, warmups = min(runs, 3), 1
        for _ in range(warmups - 1):
            once()
        times = [once() for _ in range(runs)]
    return {"runs": times, "median": statistics.median(times), "min": min(times), "max": max(times), "warmups": warmups}


def copy_synced(src: str, dst: str) -> None:
    """Copy the log into place and put it on disk, so that the copy is not written out during the
    measured call. fdatasync, not fsync: the bricks call fsync, and only fsync is counted by strace."""
    shutil.copyfile(src, dst)
    fd = os.open(dst, os.O_RDONLY)
    try:
        os.fdatasync(fd)
    finally:
        os.close(fd)


# ---- the Python worker ----
def worker(args) -> int:
    brick = bricks()
    chain, gate, keeper, toolbox = brick(1, "chain"), brick(3, "gate"), brick(4, "keeper"), brick(5, "toolbox")
    with open(args.rules, encoding="utf-8") as fh:
        rules = json.load(fh)
    only = set(args.only.split(",")) if args.only else set(OPS)
    began, out = time.perf_counter(), {}
    verdict = keeper.audit(args.log, rules)
    if not verdict["ok"]:
        print(json.dumps({"fault": f"audit refused the log: {verdict}"}))
        return 1
    log = keeper.load(args.log)
    n = len(log)
    entry = {"who": WHO, "what": "note", "rule": "free", "when": when_of(n), "detail": {"kind": "request", "data": {"tool": "note", "args": {"text": "measured"}, "key": "m"}}}
    data = {"tool": "note", "args": {"text": "measured"}, "key": "m"}
    count = [0]

    def run(name, fn, setup=None):
        if name not in only:
            return
        if args.budget and time.perf_counter() - began > args.budget:
            out[name] = {"skipped": f"the {args.budget:.0f} s given to this language at this length were used up"}
            return
        try:
            out[name] = timed(fn, setup, args.runs, args.warmups)
        except Exception as err:  # noqa: BLE001 - a brick that fails at a length is a finding, reported as one
            out[name] = {"fault": f"{type(err).__name__}: {err}"}

    def expect(got, want, what):
        if got != want:
            raise AssertionError(f"{what}: got {got!r}, expected {want!r}")

    run("chain.append", lambda: expect(len(chain.append(log, entry)), n + 1, "length after append"))
    run("chain.verify", lambda: expect(chain.verify(log), True, "verify"))
    run("gate.request", lambda: expect(len(gate.request(rules, log, WHO, "note", "free", when_of(n), data)), n + 1, "length after request"))
    for name, folder in (("keeper", args.work), ("keeper.tmpfs", args.tmpfs)):
        if not folder:
            continue
        path = os.path.join(folder, f"py-{n}.json")
        fresh = lambda path=path: copy_synced(args.log, path)  # noqa: E731
        if name == "keeper":
            fresh()
            run("keeper.load", lambda: expect(len(keeper.load(path)), n, "length loaded"))
        op = "keeper.request" if name == "keeper" else "keeper.request.tmpfs"
        run(op, lambda: expect(len(keeper.request(path, rules, WHO, "note", "free", data)), 64, "id length"), fresh)
        if op in out and "runs" in out[op]:
            out[op]["file_bytes_before"] = os.path.getsize(args.log)
            out[op]["file_bytes_after"] = os.path.getsize(path)
            expect(len(keeper.load(path)), n + 1, "length after the keeper's request")
        if name == "keeper":
            box = toolbox.toolbox(path, rules, WHO, {"note": {"fn": lambda a: {"ok": True}, "rule": "free"}})

            def call():
                count[0] += 1
                expect(box.call("note", {"text": "measured"}, key=f"m-{count[0]}")["status"], "done", "status of the call")
            run("toolbox.call", call, fresh)
        for left in (path, path + ".lock"):
            if os.path.exists(left):
                os.remove(left)
    print(json.dumps({"records": n, "ops": out}))
    return 0


# ---- building the logs ----
def build_links(n: int, hash_value):
    """n links of a log as a toolbox leaves it: request, start, done, again and again, one asker."""
    links, prev, rid = [], "0" * 64, ""
    for i in range(n):
        kind = i % 3
        if kind == 0:
            what, detail = "note", {"kind": "request", "data": {"tool": "note", "args": {"text": f"entry {i // 3}"}, "key": f"k-{i // 3}"}}
        elif kind == 1:
            what, detail = "start", {"kind": "start", "ref": rid}
        else:
            what, detail = "done", {"kind": "done", "ref": rid, "result": {"ok": True}}
        entry = {"who": WHO, "what": what, "rule": "free", "when": when_of(i), "detail": detail}
        seal = hash_value([prev, entry])
        if kind == 0:
            rid = seal
        links.append({"entry": entry, "prev": prev, "seal": seal})
        prev = seal
    return tuple(links)


def same_through_gate(n: int, brick) -> bool:
    """The first n links built directly are the links the gate brick itself makes for these calls."""
    gate, log, rid = brick(3, "gate"), (), ""
    for i in range(n):
        if i % 3 == 0:
            log = gate.request(RULES, log, WHO, "note", "free", when_of(i), {"tool": "note", "args": {"text": f"entry {i // 3}"}, "key": f"k-{i // 3}"})
            rid = log[-1]["seal"]
        elif i % 3 == 1:
            log = gate.start(RULES, log, rid, when_of(i))
        else:
            log = gate.done(RULES, log, rid, when_of(i), {"ok": True})
    return json.dumps(log, sort_keys=True) == json.dumps(build_links(n, brick(0, "hash").hash_value), sort_keys=True)


def ensure_log(n: int, folder: str, brick) -> dict:
    path = os.path.join(folder, f"log-{n}.json")
    made = {"path": path}
    if not os.path.exists(path):
        t = time.perf_counter()
        links = build_links(n, brick(0, "hash").hash_value)
        made["build_s"] = time.perf_counter() - t
        t = time.perf_counter()
        brick(4, "keeper").save(path, links)
        made["save_s"] = time.perf_counter() - t
    made["bytes"] = os.path.getsize(path)
    return made


def build_through_keeper(n: int, folder: str, brick) -> dict:
    """Build a log of n records with the Python keeper alone, one call per record, and time the whole."""
    keeper, gate = brick(4, "keeper"), brick(3, "gate")
    path = os.path.join(folder, f"through-keeper-{n}.json")
    for left in (path, path + ".lock"):
        if os.path.exists(left):
            os.remove(left)
    keeper.init(path)
    t, rid = time.perf_counter(), ""
    for i in range(n):
        if i % 3 == 0:
            rid = keeper.request(path, RULES, WHO, "note", "free", {"tool": "note", "args": {"text": f"entry {i // 3}"}, "key": f"k-{i // 3}"}, at=when_of(i))
        elif i % 3 == 1:
            keeper.update(path, lambda log: gate.start(RULES, log, rid, when_of(i)))
        else:
            keeper.update(path, lambda log: gate.done(RULES, log, rid, when_of(i), {"ok": True}))
    took = time.perf_counter() - t
    ok = keeper.audit(path, RULES)["ok"] and len(keeper.load(path)) == n
    os.remove(path)
    return {"seconds": took, "records": n, "audit_ok": ok}


# ---- the driver ----
def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def machine(work: str, tmpfs: str) -> dict:
    def first(cmd, cwd=None):
        try:
            return sh(cmd, cwd=cwd).stdout.strip().splitlines()[0]
        except (OSError, IndexError):
            return "not found"
    cpu, ram = "unknown", "unknown"
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as fh:
            cpu = next((line.split(":", 1)[1].strip() for line in fh if line.startswith("model name")), cpu)
        with open("/proc/meminfo", encoding="utf-8") as fh:
            ram = f"{int(fh.readline().split()[1]) / 1024 / 1024:.1f} GiB"
    except OSError:
        pass
    disk = {"folder": work, "file_system": "unknown", "device": "unknown", "rotational_flag": "unknown"}
    try:
        best = ""
        with open("/proc/mounts", encoding="utf-8") as fh:
            for line in fh:
                dev, mount, kind = line.split()[:3]
                if os.path.realpath(work).startswith(mount) and len(mount) >= len(best):
                    best, disk["device"], disk["file_system"] = mount, dev, kind
        name = os.path.basename(disk["device"]).rstrip("0123456789") or os.path.basename(disk["device"])
        for cand in (os.path.basename(disk["device"]), name):
            flag = f"/sys/block/{cand}/queue/rotational"
            if os.path.exists(flag):
                with open(flag, encoding="utf-8") as fh:
                    disk["rotational_flag"] = fh.read().strip()
                break
    except OSError:
        pass
    status = sh(["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT).stdout.strip()
    return {
        "date_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "commit": first(["git", "rev-parse", "HEAD"], ROOT) + (" with changes not committed" if status else ""),
        "cpu": cpu, "cores": os.cpu_count(), "ram": ram, "disk": disk, "tmpfs_folder": tmpfs or "none",
        "os": platform.platform(), "python": platform.python_version(),
        "node": first(["node", "--version"]), "go": first(["go", "version"]),
        "load_average_at_start": os.getloadavg()[0],
    }


def have_tsx() -> bool:
    """tsx can be started without a download, and the checkout has its node_modules."""
    try:
        return os.path.isdir(os.path.join(ROOT, "node_modules")) and sh(["npx", "--no", "tsx", "--version"], cwd=ROOT, stdin=subprocess.DEVNULL).returncode == 0
    except OSError:
        return False


def strace_works() -> bool:
    try:
        return sh(["strace", "-f", "-e", "trace=fsync", "-o", os.devnull, "true"]).returncode == 0
    except OSError:
        return False


def worker_command(lang: str, gobin: str):
    if lang == "python":
        return [sys.executable, os.path.abspath(__file__), "--worker"]
    if lang == "typescript":
        return ["npx", "--no", "tsx", os.path.join(HERE, "measure.ts")]
    return [gobin]


def run_worker(lang, gobin, log, rules, work, tmpfs, runs, warmups, budget, only="", trace=""):
    cmd = worker_command(lang, gobin) + ["--log", log, "--rules", rules, "--work", work, "--tmpfs", tmpfs,
                                         "--runs", str(runs), "--warmups", str(warmups), "--budget", str(budget), "--only", only]
    if trace:
        cmd = ["strace", "-f", "-T", "-e", "trace=fsync", "-o", trace] + cmd
    done = sh(cmd, cwd=ROOT)
    try:
        return json.loads(done.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"fault": f"the {lang} worker gave no answer (exit {done.returncode}): {done.stderr.strip()[-600:]}"}


def sync_time(lang, gobin, log, rules, work, calls: int) -> dict:
    """The time `calls` keeper requests spend inside fsync, as strace reports it for each call."""
    trace = os.path.join(work, f"strace-{lang}.txt")
    got = run_worker(lang, gobin, log, rules, work, "", calls, 0, 0, only="keeper.request", trace=trace)
    op = got.get("ops", {}).get("keeper.request", {})
    if "runs" not in op:
        return {"not_measured": got.get("fault") or op.get("fault") or "no answer"}
    spent, syncs = 0.0, 0
    with open(trace, encoding="utf-8") as fh:
        for line in fh:
            took = re.search(r"fsync.*<([0-9.]+)>\s*$", line)  # the line a call ends on carries its time
            if took:
                spent += float(took.group(1))
                syncs += 1
    os.remove(trace)
    n = len(op["runs"])
    return {"seconds_in_sync_per_request": spent / n, "sync_calls_per_request": syncs / n, "requests": n,
            "seconds_per_request_while_traced": statistics.mean(op["runs"])}


def measure_verify(n, log, rules, head, runs, warmups, whole=True) -> dict:
    out = {}
    env = dict(os.environ, GOFLAGS="-mod=mod")
    commands = {
        "verify.python": ([sys.executable, os.path.join(ROOT, "verify", "verify.py"), log, rules], ROOT),
        "verify.typescript": (["npx", "--no", "tsx", "verify/verify.ts", log, rules], ROOT),
        "verify.go": (["go", "run", ".", log, rules], os.path.join(ROOT, "verify", "go")),
        "verify.sh": (["bash", os.path.join(ROOT, "verify", "verify.sh"), log, rules, "--head", head], ROOT),
    }
    for name, (cmd, cwd) in commands.items():
        if name == "verify.sh" and not whole:
            continue
        said = []

        def once(cmd=cmd, cwd=cwd, said=said):
            done = sh(cmd, cwd=cwd, env=env)
            said[:] = [done.returncode, done.stdout.strip().splitlines()[-1] if done.stdout.strip() else done.stderr.strip()[-300:]]
            if done.returncode != 0:
                raise RuntimeError(f"exit {done.returncode}: {said[1]}")
        try:
            out[name] = timed(once, None, runs, warmups)
            out[name]["said"] = said[1]
        except (RuntimeError, OSError) as err:
            out[name] = {"fault": str(err)}
    return out


def save_json(path: str, data: dict) -> None:
    tmp = path + ".part"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1)
        fh.write("\n")
    os.replace(tmp, path)


def drive(args) -> int:
    began = time.perf_counter()
    brick = bricks()
    quick = args.quick
    lengths = [int(x) for x in args.lengths.split(",")] if args.lengths else ([100, 300, 1000] if quick else [100, 1000, 10000, 100000])
    runs, warmups = (3, 1) if quick else (7, 2)
    work = os.path.realpath(args.work or tempfile.mkdtemp(prefix="uncode-measure-"))
    os.makedirs(work, exist_ok=True)
    tmpfs = ""
    if os.path.isdir("/dev/shm") and os.access("/dev/shm", os.W_OK):
        tmpfs = tempfile.mkdtemp(prefix="uncode-measure-", dir="/dev/shm")
    date = args.date or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    out_dir = args.out or (work if quick else os.path.join(ROOT, "reports", "measurements"))
    os.makedirs(out_dir, exist_ok=True)
    json_path, md_path = os.path.join(out_dir, date + ".json"), os.path.join(out_dir, date + ".md")
    data = {}
    if os.path.exists(json_path):
        with open(json_path, encoding="utf-8") as fh:
            data = json.load(fh)
    if args.report:
        with open(md_path, "w", encoding="utf-8") as fh:
            fh.write(report(data))
        print(md_path)
        return 0
    data.setdefault("machine", machine(work, tmpfs))
    data.setdefault("runs_of", []).append({"began_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                           "load_average": os.getloadavg()[0], "lengths": lengths, "quick": quick})
    data.setdefault("method", {"runs": runs, "warmups": warmups, "over_30_s": "3 runs after 1 warm-up", "over_300_s": "1 run, no warm-up",
                               "log": "request, start, done in turn, one asker, built with the level 0 hash brick, saved by the Python keeper"})
    if args.note:
        data["note"] = args.note
    results = data.setdefault("results", {})
    if not same_through_gate(60, brick):
        print("the links built directly are not the links the gate makes: stopping")
        return 1
    rules = os.path.join(work, "rules.json")
    with open(rules, "w", encoding="utf-8") as fh:
        json.dump(RULES, fh)
    gobin = os.path.join(work, "measure-go")
    built = sh(["go", "build", "-o", gobin, "."], cwd=os.path.join(HERE, "go"), env=dict(os.environ, GOFLAGS="-mod=mod"))
    if built.returncode != 0:
        print("go: the worker did not build:", built.stderr.strip()[-600:])
        gobin = ""
    have_ts, traced = have_tsx(), strace_works()
    if not have_ts:
        print("typescript: tsx or node_modules is not here (run npm ci); TypeScript is left out")
    wanted = [x for x in (args.only.split(",") if args.only else LANGUAGES + ["verify", "build"]) if x]

    def todo(group, n):
        return group in wanted and (args.again or str(n) not in results.get(group, {}))

    for n in lengths:
        made = ensure_log(n, work, brick)
        log = made["path"]
        if "build_s" in made:
            data.setdefault("logs", {})[str(n)] = {"bytes": made["bytes"], "built_directly_s": made["build_s"], "saved_by_python_keeper_s": made["save_s"]}
        with open(log, encoding="utf-8") as fh:
            head = json.load(fh)["head"]
        for lang in LANGUAGES:
            if not todo(lang, n) or (lang == "go" and not gobin) or (lang == "typescript" and not have_ts):
                continue
            t = time.perf_counter()
            got = run_worker(lang, gobin, log, rules, work, tmpfs, runs, warmups, args.budget)
            if "ops" in got and traced and "runs" in got["ops"].get("keeper.request", {}):
                slow = got["ops"]["keeper.request"]["median"]
                got["ops"]["keeper.request"]["sync"] = sync_time(lang, gobin, log, rules, work, 1 if slow > SLOW else 3 if slow > 3 else 7)
            got["took_s"] = time.perf_counter() - t
            results.setdefault(lang, {})[str(n)] = got
            save_json(json_path, data)
            print(f"{lang:10} {n:>8} records: {got['took_s']:.1f} s" + (f"  FAULT {got['fault']}" if "fault" in got else ""), flush=True)
        if todo("verify", n) and not (quick and n == 300):
            t = time.perf_counter()
            got = {"records": n, "ops": measure_verify(n, log, rules, head, runs, warmups, whole=not quick)}
            got["took_s"] = time.perf_counter() - t
            results.setdefault("verify", {})[str(n)] = got
            save_json(json_path, data)
            print(f"{'verify':10} {n:>8} records: {got['took_s']:.1f} s", flush=True)
        if todo("build", n) and n <= (100 if quick else 1000):
            got = build_through_keeper(n, work, brick)
            results.setdefault("build", {})[str(n)] = got
            save_json(json_path, data)
            print(f"{'build':10} {n:>8} records through the Python keeper: {got['seconds']:.1f} s", flush=True)
    total = time.perf_counter() - began
    data["runs_of"][-1]["took_s"] = total
    save_json(json_path, data)
    with open(md_path, "w", encoding="utf-8") as fh:
        fh.write(report(data))
    if tmpfs:
        shutil.rmtree(tmpfs, ignore_errors=True)
    if not args.keep:
        for name in os.listdir(work):
            if name.startswith("log-") or name in ("rules.json", "measure-go"):
                os.remove(os.path.join(work, name))
    print(f"{json_path}\n{md_path}\ntotal time: {total:.1f} s")
    return 0


# ---- the report ----
def fit(points):
    """The best of: constant, linear, quadratic (t = a + b * n^p, p = 0, 1, 2), by least squares
    on the relative error. Returns {growth, a, b, p, worst}: worst is the largest relative miss."""
    best = None
    for p, name in ((0, "constant"), (1, "linear"), (2, "quadratic")):
        if p == 0:
            w = [1 / t ** 2 for _, t in points]
            a, b = sum(wi * t for wi, (_, t) in zip(w, points)) / sum(w), 0.0
        else:
            xs, ts = [n ** p for n, _ in points], [t for _, t in points]
            w = [1 / t ** 2 for t in ts]
            sw, sx, st = sum(w), sum(wi * x for wi, x in zip(w, xs)), sum(wi * t for wi, t in zip(w, ts))
            sxx, sxt = sum(wi * x * x for wi, x in zip(w, xs)), sum(wi * x * t for wi, x, t in zip(w, xs, ts))
            det = sw * sxx - sx * sx
            a, b = ((st * sxx - sx * sxt) / det, (sw * sxt - sx * st) / det) if det else (0.0, sxt / sxx)
            if a < 0 or b < 0:
                a, b = 0.0, max(sxt / sxx, 0.0)
        miss = [abs(a + b * n ** p - t) / t for n, t in points]
        err = sum(m * m for m in miss)
        if best is None or err < best["err"] * 0.999:
            best = {"growth": name, "a": a, "b": b, "p": p, "worst": max(miss), "err": err}
    return best


def secs(t: float) -> str:
    if t < 1e-3:
        return f"{t * 1e6:.0f} µs"
    if t < 1:
        return f"{t * 1e3:.1f} ms" if t < 0.1 else f"{t * 1e3:.0f} ms"
    if t < 3600:
        return f"{t:.2f} s" if t < 100 else f"{t:.0f} s"
    return f"{t / 3600:.1f} hours" if t < 48 * 3600 else f"{t / 86400:.1f} days"


def count(n: float) -> str:
    return f"{int(round(n)):,}".replace(",", " ")


def points_of(results, group, op):
    pts = []
    for n, got in sorted(results.get(group, {}).items(), key=lambda kv: int(kv[0])):
        m = got.get("ops", {}).get(op, {})
        if "median" in m:
            pts.append((int(n), m))
    return pts


def crossing(pts, limit: float) -> str:
    """Where the medians pass limit seconds: measured where reached, by the fitted growth where not."""
    f = fit([(n, m["median"]) for n, m in pts])
    over = [(n, m["median"]) for n, m in pts if m["median"] >= limit]
    if over:
        n, t = over[0]
        under = [(k, m["median"]) for k, m in pts if k < n]
        if not under:
            return f"already over at {count(n)} records, the smallest length measured ({secs(t)})"
        k, s = under[-1]
        return f"measured: {secs(s)} at {count(k)} records, {secs(t)} at {count(n)}"
    n, t = pts[-1][0], pts[-1][1]["median"]
    if f["p"] == 0 or f["b"] <= 0 or limit <= f["a"]:
        return f"not reached ({secs(t)} at {count(n)} records); the fitted growth is {f['growth']} and gives no length"
    at = ((limit - f["a"]) / f["b"]) ** (1 / f["p"])
    return f"not reached ({secs(t)} at {count(n)} records); by the fitted growth ({f['growth']}): about {count(float(f'{at:.2g}'))} records"


def report(data: dict) -> str:
    m, results, lines = data.get("machine", {}), data.get("results", {}), []
    add = lines.append
    if data.get("note"):
        add(data["note"])
        add("")
    add(f"# Measurements of {m.get('date_utc', '')[:10]}")
    add("")
    add("Written by `python3 scripts/measure.py`; the raw figures are in the `.json` beside this file. "
        "Every figure is tested on this one machine and says nothing about another.")
    add("")
    add("## The machine")
    add("")
    disk = m.get("disk", {})
    for label, value in (("Date (UTC)", m.get("date_utc")), ("Commit", m.get("commit")), ("CPU", f"{m.get('cpu')}, {m.get('cores')} cores"), ("RAM", m.get("ram")),
                         ("OS", m.get("os")), ("Python", m.get("python")), ("Node", m.get("node")), ("Go", m.get("go")),
                         ("Disk under the logs", f"{disk.get('file_system')} on {disk.get('device')}, in {disk.get('folder')}; the system's rotational flag is {disk.get('rotational_flag')}"),
                         ("Load average at the start", f"{m.get('load_average_at_start', 0):.2f}")):
        add(f"- {label}: {value}")
    add("")
    add("The disk is a virtual disk of a container host: what is under it is not knowable from inside, and the rotational flag of a "
        "virtual disk says nothing about the real one. The cost of a sync here says little about another machine. For that reason the "
        "keeper's request is given three ways: on this disk, with the time inside its sync calls counted apart (by `strace -T`, on "
        "separate runs, as a mean), and on a memory file system (`/dev/shm`), where a sync costs nothing.")
    add("")
    add("## Method")
    add("")
    md = data.get("method", {})
    add(f"- Each figure is the median of {md.get('runs', 7)} runs after {md.get('warmups', 2)} warm-up{'s' if md.get('warmups', 2) != 1 else ''}, with the smallest and the largest run. "
        "An operation whose first run takes over 30 s gets 3 runs after 1 warm-up; over 300 s, 1 run and no warm-up. The table says how many runs each figure has when it is not the usual number.")
    add("- The log holds requests of one asker for one tool, each followed by its start and its end (request, start, done, in turn), as a toolbox leaves them. "
        "It is built link by link with the level 0 hash brick and saved with the Python keeper's `save`; every language's audit accepts it before anything is timed. "
        "The first 60 links are compared with the links the gate brick makes for the same calls.")
    add("- Before each timed keeper or toolbox call the log file is copied back into place and put on disk, so every run sees a log of exactly that length. The file is in the system's cache when it is read.")
    add("- chain and gate are timed in memory on the loaded log. Each language is one process per length. verify/ is timed as a program started from a shell, with the start of the program in the figure (for Go: `go run .`, as `verify.sh` does it).")
    add("- Growth: of constant, linear and quadratic (time = a + b * length^p, p = 0, 1, 2), the one with the smallest relative error over the measured points; \"miss\" is its largest relative error at a measured point.")
    add("")
    lengths = sorted({int(n) for g in results.values() for n in g})
    usual = md.get("runs", 7)

    def cell(mm):
        if "median" not in mm:
            return ("FAULT: " + mm["fault"]) if "fault" in mm else ("not run: " + mm["skipped"]) if "skipped" in mm else ""
        few = f" [{len(mm['runs'])} run{'s' if len(mm['runs']) > 1 else ''}]" if len(mm["runs"]) != usual else ""
        return f"{secs(mm['median'])} ({secs(mm['min'])} to {secs(mm['max'])}){few}"

    def table(title, group, ops, label=lambda op: op):
        rows = [(op, points_of(results, group, op)) for op in ops]
        if not any(pts for _, pts in rows) and group not in results:
            return
        add(f"### {title}")
        add("")
        add("| Operation | " + " | ".join(count(n) for n in lengths) + " | Growth (miss) |")
        add("|---|" + "---|" * (len(lengths) + 1))
        for op, pts in rows:
            cells = [cell(results.get(group, {}).get(str(n), {}).get("ops", {}).get(op, {})) for n in lengths]
            if not any(cells):
                continue
            g = ""
            if len(pts) >= 3:
                f = fit([(n, mm["median"]) for n, mm in pts])
                g = f"{f['growth']} ({f['worst'] * 100:.0f}%)"
            add(f"| {label(op)} | " + " | ".join(cells) + f" | {g} |")
        for n in lengths:
            fault = results.get(group, {}).get(str(n), {}).get("fault")
            if fault:
                add("")
                add(f"At {count(n)} records: FAULT: {fault}")
        add("")

    add("## The figures")
    add("")
    if lengths and lengths[-1] < 1000000:
        tb = results.get("python", {}).get(str(lengths[-1]), {}).get("ops", {}).get("toolbox.call", {})
        add(f"The longest log measured has {count(lengths[-1])} records. 1 000 000 records was not run"
            + (f": at ten times the time measured at {count(lengths[-1])} records, one Python toolbox call would take about {secs(tb['median'] * 10)}, "
               "and each figure needs several." if "median" in tb else ".")
            + " `--lengths 1000000 --budget 600` runs it, each language stopped after 600 s.")
        add("")
    add("Median (smallest to largest), by the length of the log in records.")
    add("")
    for lang in LANGUAGES:
        table(lang.capitalize() if lang != "typescript" else "TypeScript", lang, OPS)
    table("verify/", "verify", VERIFY_OPS)

    add("## The keeper's request, taken apart")
    add("")
    add("\"In sync\" is the mean time one request spends inside `fsync`, counted by `strace -T` on separate runs (strace slows the whole call a little, so it is not subtracted from the median). "
        "\"Syncs\" is how many `fsync` calls one request makes. \"File\" is the size of the log file before the request.")
    add("")
    add("| Language | Records | On this disk | In sync (mean) | Syncs | On tmpfs | Load alone | File |")
    add("|---|---|---|---|---|---|---|---|")
    for lang in LANGUAGES:
        for n in lengths:
            ops = results.get(lang, {}).get(str(n), {}).get("ops", {})
            k = ops.get("keeper.request", {})
            if "median" not in k:
                continue
            s = k.get("sync", {})
            in_sync = secs(s["seconds_in_sync_per_request"]) if "requests" in s else "not measured"
            syncs = f"{s['sync_calls_per_request']:.1f}" if "requests" in s else ""
            t, ld = ops.get("keeper.request.tmpfs", {}), ops.get("keeper.load", {})
            add(f"| {lang} | {count(n)} | {secs(k['median'])} | {in_sync} | {syncs} | {secs(t['median']) if 'median' in t else 'not measured'} | "
                f"{secs(ld['median']) if 'median' in ld else ''} | {count(k.get('file_bytes_before', 0))} bytes |")
    add("")
    sizes = [(n, results.get("python", {}).get(str(n), {}).get("ops", {}).get("keeper.request", {})) for n in lengths]
    sizes = [(n, k) for n, k in sizes if k.get("file_bytes_before")]
    if sizes:
        n, k = sizes[-1]
        add(f"The log file: {count(k['file_bytes_before'])} bytes for {count(n)} records, {k['file_bytes_before'] / n:.0f} bytes a record with these records "
            "(a request with a short text, its start, its end). After one more request, by language: "
            + "; ".join(f"{lang} {count(results[lang][str(n)]['ops']['keeper.request']['file_bytes_after'])}" for lang in LANGUAGES
                        if results.get(lang, {}).get(str(n), {}).get("ops", {}).get("keeper.request", {}).get("file_bytes_after")) + " bytes.")
        add("")

    b = results.get("build", {})
    if b:
        add("## Building a log through the keeper")
        add("")
        add("One keeper call per record (request, start, done in turn), Python, one run each:")
        add("")
        add("| Records | Whole build | Per record |")
        add("|---|---|---|")
        for n, got in sorted(b.items(), key=lambda kv: int(kv[0])):
            add(f"| {count(int(n))} | {secs(got['seconds'])} | {secs(got['seconds'] / int(n))} |")
        add("")
        pts = points_of(results, "python", "keeper.request")
        if len(pts) >= 3:
            f = fit([(n, mm["median"]) for n, mm in pts])
            top = pts[-1][0]
            est = f["a"] * top + f["b"] * top ** (f["p"] + 1) / (f["p"] + 1)
            add(f"Every call loads, checks and saves the whole log, so the build takes the sum of the request times at every length up to the last. "
                f"By the fitted growth of the Python request ({f['growth']}) a build of {count(top)} records through the keeper would take about {secs(est)}; "
                "this was not run, and the build measured above took longer than the same sum gives for its length. The logs measured here were built another way (see Method).")
            add("")

    add("## What this says about the long log")
    add("")
    add("One request through the keeper (lock, load, check, append, save with its syncs), on this machine and this disk. "
        "\"Measured\" names the two lengths the limit lies between; \"by the fitted growth\" is a length that was not measured.")
    add("")
    add("| Language | Passes 100 ms | Passes 1 s | Passes 10 s |")
    add("|---|---|---|---|")
    for lang in LANGUAGES:
        pts = points_of(results, lang, "keeper.request")
        if len(pts) >= 2:
            add(f"| {lang} | " + " | ".join(crossing(pts, limit) for limit in (0.1, 1.0, 10.0)) + " |")
    add("")
    for lang in LANGUAGES:
        pts = points_of(results, lang, "keeper.request")
        if len(pts) >= 3:
            f = fit([(n, mm["median"]) for n, mm in pts])
            add(f"- {lang}: the request grows as {f['growth']} over the measured lengths (largest miss {f['worst'] * 100:.0f}%): "
                f"{secs(f['a'])} + {f['b'] * 1e6:.3g} µs * records" + ("^2" if f["p"] == 2 else "") + "." if f["p"] else f"- {lang}: the request does not grow over the measured lengths.")
    add("")
    add("The same on the memory file system, where no sync is paid:")
    add("")
    add("| Language | Passes 100 ms | Passes 1 s | Passes 10 s |")
    add("|---|---|---|---|")
    for lang in LANGUAGES:
        pts = points_of(results, lang, "keeper.request.tmpfs")
        if len(pts) >= 2:
            add(f"| {lang} | " + " | ".join(crossing(pts, limit) for limit in (0.1, 1.0, 10.0)) + " |")
    add("")
    add("A toolbox call of an allowed tool makes several keeper calls (it asks, starts, records the end, and reads the log between them), so its time is a multiple of the request's: see the tables.")
    add("")
    runs = data.get("runs_of", [])
    if runs:
        add("## The runs")
        add("")
        for r in runs:
            add(f"- began {r.get('began_utc')}, load average {r.get('load_average', 0):.2f}, lengths {r.get('lengths')}: " + (f"{r['took_s']:.0f} s" if "took_s" in r else "not finished"))
        add("")
    return "\n".join(lines)


def main(argv) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--quick", action="store_true", help="lengths 100, 300 and 1000, 3 runs after 1 warm-up, verify/ without verify.sh, output in the work folder")
    p.add_argument("--lengths", default="", help="comma separated lengths instead of the usual ones")
    p.add_argument("--only", default="", help="comma separated groups: python,typescript,go,verify,build")
    p.add_argument("--again", action="store_true", help="measure again what the json already holds")
    p.add_argument("--report", action="store_true", help="only write the .md again from the json")
    p.add_argument("--work", default="", help="folder for the logs (default: a new temporary folder)")
    p.add_argument("--out", default="", help="folder for the json and the md")
    p.add_argument("--date", default="", help="the date in the file names (default: today, UTC)")
    p.add_argument("--note", default="", help="a first line for the .md")
    p.add_argument("--keep", action="store_true", help="keep the built logs in the work folder")
    p.add_argument("--budget", type=float, default=0, help="seconds one language may use at one length; operations not begun by then are left out")
    # the worker's own arguments
    p.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("--log", default="", help=argparse.SUPPRESS)
    p.add_argument("--rules", default="", help=argparse.SUPPRESS)
    p.add_argument("--tmpfs", default="", help=argparse.SUPPRESS)
    p.add_argument("--runs", type=int, default=7, help=argparse.SUPPRESS)
    p.add_argument("--warmups", type=int, default=2, help=argparse.SUPPRESS)
    args = p.parse_args(argv)
    return worker(args) if args.worker else drive(args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
