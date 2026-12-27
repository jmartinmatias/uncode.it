#!/usr/bin/env python3
"""Build the Python bricks of levels 0 to 5 into one installable package, and prove it installs.

    python3 scripts/build_python_package.py            build packages/python/uncode-<version>-py3-none-any.whl
    python3 scripts/build_python_package.py --verify   also install it in a new environment and, from an empty
                                                       folder, import every brick, run a small program, and run
                                                       the bricks' own tests against the installed copy

One package, `uncode`, with one module per brick:  from uncode.queue import queue
Three bricks are named after Python keywords, so their modules end in an underscore: not_, and_, or_.

Nothing here publishes. Publishing is `twine upload` of the wheel, by a person with the PyPI account.
The output folder is generated and not committed. The wheel is written by hand (a wheel is a zip file with
three small text files), so building needs nothing but Python.

How it is laid out: the bricks find the bricks they build on by their place in the folders, so the package
carries the folders as they are, under `uncode/_tree/`, and each module `uncode/<brick>.py` is a few lines
that load the brick from there and hand on its names.
"""
import base64
import hashlib
import keyword
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "implementations", "python")
OUT = os.path.join(ROOT, "packages", "python")
LEVELS = (0, 1, 2, 3, 4, 5)
NAME, VERSION = "uncode", "0.2.0rc1"
# The oldest Python 3 the package says it runs on. It said 3.9 until 25 Dec 2026, where 25 of the 83
# bricks do not import: dataclass(slots=True) came with 3.10. 3.11 is the oldest it was tried on.
OLDEST = 11
TREE = ("_tree", "implementations", "python")
# What a person installs to run the broker (27 Dec 2026): the command, and the programs it starts, each at its
# place in the folders, because they find the bricks by it.
PROGRAMS = {"command/uncode.py": f"{NAME}/__main__.py", "broker/ready.py": f"{NAME}/ready.py", **{f: f"{NAME}/_tree/{f}" for f in (
    "broker/broker.py", "broker/agent.py", "broker/example_setup.py", "broker/operate.py", "broker/README.md", "verify/verify.py", "OPERATE.md")}}

LOADER = '''"""uncode.it: small building blocks whose rules are proved in Lean on models.

One module per brick:  from uncode.queue import queue
Or by level and name:  import uncode;  keeper = uncode.brick(4, "keeper")

`uncode.BRICKS` lists them: {module name: (level, brick name)}.
"""
import importlib.util
import os
import sys
import threading

__version__ = "%(version)s"
BRICKS = %(bricks)r

_HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), *%(tree)r)
_LOADING = threading.RLock()  # re-entrant: loading one brick may load another


def brick(level, name):
    """The module of one brick, loaded once. Raises LookupError when there is no such brick."""
    key = "uncode._brick_l%%d_%%s" %% (level, name.replace("-", "_"))
    with _LOADING:
        if key not in sys.modules:
            path = os.path.join(_HERE, "level-%%d" %% level, name, "__init__.py")
            if not os.path.isfile(path):
                raise LookupError("uncode: no brick %%r at level %%d" %% (name, level))
            spec = importlib.util.spec_from_file_location(key, path)
            module = importlib.util.module_from_spec(spec)
            sys.modules[key] = module
            try:
                spec.loader.exec_module(module)
            except BaseException:
                del sys.modules[key]
                raise
        return sys.modules[key]
'''

STUB = '''"""%(name)s (level %(level)d). The brick itself is loaded from the package's own copy of the folders."""
from uncode import brick as _brick

_m = _brick(%(level)d, %(name)r)
globals().update({k: v for k, v in vars(_m).items() if not k.startswith("__")})
__doc__ = _m.__doc__ or __doc__
__all__ = list(getattr(_m, "__all__", [k for k in vars(_m) if not k.startswith("_")]))
'''

# A brick that is also a command (keeper is the only one) is one in the package too: python -m uncode.keeper.
# Until this was added the module above was all there was, so the command loaded the brick, did nothing, and
# ended with exit code 0: an approval that was not recorded, an audit that found nothing wrong.
COMMAND = '''
if __name__ == "__main__":
    import sys
    sys.exit(_m.main(sys.argv[1:]))
'''


def module_name(brick):
    name = brick.replace("-", "_")
    return name + "_" if keyword.iskeyword(name) else name


def bricks():
    """[(level, name)] for every brick that has a spec and a Python __init__.py."""
    out = []
    for level in LEVELS:
        specs = os.path.join(ROOT, "specs", f"level-{level}")
        for name in sorted(os.listdir(specs)):
            if not os.path.isdir(os.path.join(specs, name)):
                continue
            # A Python folder cannot have a dash in its name: the spec `valid-text` is the folder
            # `valid_text`. Until 7 Dec 2026 only folders named as the spec were packed, so `is-type`
            # was left out of the package, and `valid-text`, which hash needs, would have been.
            for folder in (name, name.replace("-", "_")):
                if os.path.isfile(os.path.join(SRC, f"level-{level}", folder, "__init__.py")):
                    out.append((level, folder))
                    break
    names = [module_name(n) for _, n in out]
    clash = sorted({n for n in names if names.count(n) > 1})
    if clash:
        sys.exit(f"two levels hold a brick with the same name: {clash}")
    return out


def files(found):
    """{path inside the wheel: bytes}."""
    table = {module_name(n): (lv, n) for lv, n in found}
    out = {f"{NAME}/__init__.py": (LOADER % {"version": VERSION, "bricks": table, "tree": TREE}).encode()}
    for level, name in found:
        folder = os.path.join(SRC, f"level-{level}", name)
        with open(os.path.join(folder, "__init__.py"), encoding="utf-8") as fh:
            command = COMMAND if '\nif __name__ == "__main__":' in fh.read() else ""
        out[f"{NAME}/{module_name(name)}.py"] = (STUB % {"level": level, "name": name} + command).encode()
        for base, dirs, names in os.walk(folder):
            dirs[:] = sorted(d for d in dirs if d != "__pycache__")
            for f in sorted(names):
                if f.startswith("test_") or f == "conftest.py" or not f.endswith((".py", ".json", ".txt")):
                    continue
                rel = os.path.relpath(os.path.join(base, f), SRC).replace(os.sep, "/")
                with open(os.path.join(base, f), "rb") as fh:
                    out["/".join((NAME,) + TREE) + "/" + rel] = fh.read()
    for source, place in PROGRAMS.items():
        with open(os.path.join(ROOT, source), "rb") as fh:
            out[place] = fh.read()
    return out


def build():
    found = bricks()
    content = files(found)
    info = f"{NAME}-{VERSION}.dist-info"
    content[f"{info}/METADATA"] = (
        f"Metadata-Version: 2.1\nName: {NAME}\nVersion: {VERSION}\n"
        "Summary: uncode.it: small building blocks whose rules are proved in Lean on models\n"
        f"License: Apache-2.0\nRequires-Python: >=3.{OLDEST}\n").encode()
    for text in ("LICENSE", "NOTICE"):  # the licence asks that both go with every copy
        with open(os.path.join(ROOT, text), "rb") as fh:
            content[f"{info}/{text}"] = fh.read()
    content[f"{info}/entry_points.txt"] = b"[console_scripts]\nuncode = uncode.__main__:start\n"
    content[f"{info}/WHEEL"] = b"Wheel-Version: 1.0\nGenerator: uncode build_python_package\nRoot-Is-Purelib: true\nTag: py3-none-any\n"
    record = []
    for path in sorted(content):
        digest = base64.urlsafe_b64encode(hashlib.sha256(content[path]).digest()).rstrip(b"=").decode()
        record.append(f"{path},sha256={digest},{len(content[path])}")
    record.append(f"{info}/RECORD,,")
    content[f"{info}/RECORD"] = ("\n".join(record) + "\n").encode()

    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    wheel = os.path.join(OUT, f"{NAME}-{VERSION}-py3-none-any.whl")
    with zipfile.ZipFile(wheel, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(content):
            z.writestr(zipfile.ZipInfo(path, date_time=(2026, 1, 1, 0, 0, 0)), content[path])
    return found, wheel


SMOKE = '''
import asyncio, os, sys, tempfile
assert not any("uncode.it" in p and "implementations" in p for p in sys.path), sys.path
import uncode
from uncode import keeper
from uncode.worker import worker
from uncode.retry import retry, RetryOptions
from uncode.queue import queue
from uncode.not_ import not_ as _n  # a brick named after a keyword
import queue as stdlib_queue
assert hasattr(stdlib_queue, "SimpleQueue")
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(2) as ex:
    assert ex.submit(lambda: 1).result() == 1

work = tempfile.mkdtemp()
log, inbox, out = os.path.join(work, "log.json"), os.path.join(work, "inbox"), os.path.join(work, "out.txt")
rules = {"small": {"approval": False}}
keeper.init(log)
for i in range(3):
    keeper.submit(inbox, "agent:a", "errand %d" % i, "small", {"n": i})
assert len(keeper.ingest(log, rules, inbox)["taken"]) == 3
tries = {}

def effect(req):
    def once():
        tries[req["id"]] = tries.get(req["id"], 0) + 1
        if tries[req["id"]] < 2:
            raise RuntimeError("not yet")
        with open(out, "a") as fh:
            fh.write(req["what"] + "\\n")
        return tries[req["id"]]
    return retry(once, RetryOptions(max_attempts=3, delay_ms=0))

async def main():
    async def task(rid):
        return await asyncio.to_thread(keeper.act, log, rules, rid, effect)
    w = worker(task, concurrency=2)
    w.start()
    ids = [r["id"] for r in keeper.requests(log, rules) if r["status"] == "allowed"]
    await asyncio.gather(*(w.submit(i) for i in ids))
    await w.stop()

asyncio.run(main())
asyncio.run(main())  # a second run repeats nothing
assert sorted(open(out).read().split("\\n")[:-1]) == ["errand 0", "errand 1", "errand 2"]
assert keeper.audit(log, rules)["ok"] and all(r["status"] == "done" for r in keeper.requests(log, rules))
print("smoke ok")
'''

# The keeper as a command, from the installed package: what a person who approves or audits types.
COMMAND_SMOKE = '''
import json, os, subprocess, sys, tempfile
os.chdir(tempfile.mkdtemp())

def run(*args):
    r = subprocess.run([sys.executable, "-m", "uncode.keeper"] + list(args), capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr

code, out = run("keygen", "ana.key")
assert code == 0, out
rule = {"approval": True, "approvers": ["person:ana"], "keys": {"person:ana": out.split("public key: ")[1].strip()}}
with open("rules.json", "w") as fh:
    json.dump({"money": rule}, fh)
assert run("log.json", "rules.json", "init")[0] == 0
code, out = run("log.json", "rules.json", "request", "--as", "agent:a", "--what", "pay 10", "--rule", "money")
assert code == 0 and out.split()[1] == "waiting", (code, out)
rid = out.split()[0]
assert run("log.json", "rules.json", "approve", rid, "--as", "person:ana")[0] == 1
code, out = run("log.json", "rules.json", "approve", rid, "--as", "person:ana", "--key", "ana.key")
assert code == 0 and out.split()[1] == "allowed", (code, out)
assert run("log.json", "rules.json", "audit") == (0, "ok: 2 record(s)\\n")
text = open("log.json").read()
with open("log.json", "w") as fh:
    fh.write(text.replace("pay 10", "pay 99"))
assert run("log.json", "rules.json", "audit")[0] == 1
assert run()[0] == 2
print("command ok")
'''


def run(cmd, cwd, env=None):
    p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit(f"FAILED: {' '.join(cmd)}\n{(p.stdout + p.stderr)[-3000:]}")
    return p.stdout


def verify(found, wheel):
    """Install the wheel in a new environment and use it from an empty folder outside the checkout."""
    with tempfile.TemporaryDirectory() as tmp:
        env_dir, empty = os.path.join(tmp, "env"), os.path.join(tmp, "empty")
        os.makedirs(empty)
        # The new environment sees the system's pytest, and nothing of this checkout.
        run([sys.executable, "-m", "venv", "--system-site-packages", env_dir], tmp)
        py = os.path.join(env_dir, "bin", "python")
        run([py, "-m", "pip", "install", "--quiet", "--no-index", "--no-deps", wheel], tmp)
        env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
        where = run([py, "-c", "import uncode, os; print(os.path.dirname(uncode.__file__))"], empty, env).strip()
        if os.path.commonpath([where, ROOT]) == ROOT:
            sys.exit(f"the installed package was not used: uncode came from {where}")

        # 1. every brick imports, as a module and by level and name
        names = [module_name(n) for _, n in found]
        run([py, "-c", "import importlib, uncode\n"
             f"names = {names!r}\n"
             "assert sorted(uncode.BRICKS) == sorted(names)\n"
             "for n in names:\n"
             "    m = importlib.import_module('uncode.' + n)\n"
             "    assert m.__all__ is not None and uncode.brick(*uncode.BRICKS[n]) is m._m, n\n"], empty, env)

        # 1b. and with every other Python from the oldest one named in the metadata that is on this machine
        for version in range(OLDEST, OLDEST + 6):
            other = shutil.which(f"python3.{version}")
            if other:
                run([other, "-B", "-c", "import importlib, sys\n"
                     f"sys.path.insert(0, {os.path.dirname(where)!r})\n"
                     f"for n in {names!r}:\n"
                     "    importlib.import_module('uncode.' + n)\n"], empty, env)

        # 2. a small program: slips, the keeper, a worker two at a time, retry inside the effect
        out = run([py, "-c", SMOKE], empty, env)
        if "smoke ok" not in out:
            sys.exit("the small program did not finish:\n" + out)

        # 2a. the keeper as a command, as a person who approves uses it
        out = run([py, "-c", COMMAND_SMOKE], empty, env)
        if "command ok" not in out:
            sys.exit("python -m uncode.keeper did not do its work:\n" + out)

        # 2b. a whole program written by an outside user against this package: the agent harness
        harness = os.path.join(tmp, "agent-harness")
        shutil.copytree(os.path.join(ROOT, "examples", "agent-harness"), harness, ignore=shutil.ignore_patterns("__pycache__", "run-*"))
        out = run([py, "-B", "test_harness.py"], harness, env)
        if "ALL PASSED" not in out:
            sys.exit("examples/agent-harness did not pass against the installed package:\n" + out[-2000:])

        # 2c. the third outside user's program: the release bot, with a few of its random-kill trials
        bot = os.path.join(tmp, "release-bot")
        shutil.copytree(os.path.join(ROOT, "examples", "release-bot"), bot, ignore=shutil.ignore_patterns("__pycache__", "work"))
        out = run([py, "-B", "test_releasebot.py", "6"], bot, env)
        if " 0 failed" not in out:
            sys.exit("examples/release-bot did not pass against the installed package:\n" + out[-2000:])

        # 3. the bricks' own tests, against the installed copy: the test files are copied next to it
        tree = os.path.join(where, *TREE)
        shutil.copy(os.path.join(SRC, "conftest.py"), tree)
        ran = skipped = total = 0
        for level, name in found:
            src, dst = os.path.join(SRC, f"level-{level}", name), os.path.join(tree, f"level-{level}", name)
            tests = [f for f in os.listdir(src) if f.startswith("test_") and f.endswith(".py")]
            if not tests:
                continue
            body = "".join(open(os.path.join(src, f), encoding="utf-8").read() for f in tests)
            if "specs" in body and "level-" in body and ("FIXTURE" in body or "fixture" in body):
                skipped += 1  # reads shared fixture files from the checkout's specs folder
                continue
            for f in tests:
                shutil.copy(os.path.join(src, f), dst)
            report = run([py, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--import-mode=importlib", "--rootdir", tree, "-c", os.devnull,
                          "-o", "asyncio_mode=auto", dst], empty, env)
            passed = re.search(r"(\d+) passed", report)
            if not passed or int(passed.group(1)) == 0:
                sys.exit(f"no test of {name} ran against the installed copy:\n{report[-800:]}")
            total += int(passed.group(1))
            ran += 1
        return len(names), ran, skipped, total


def main(argv):
    found, wheel = build()
    print(f"built {os.path.relpath(wheel, ROOT)}: {len(found)} bricks of levels {LEVELS[0]} to {LEVELS[-1]}, {os.path.getsize(wheel) // 1024} KB")
    if "--verify" in argv:
        n, ran, skipped, total = verify(found, wheel)
        print(f"verified from an empty folder: {n} bricks import; a small program with keeper, worker, queue and retry runs; python -m uncode.keeper approves and audits; examples/agent-harness and examples/release-bot pass; "
              f"the own tests of {ran} bricks pass against the installed copy, {total} tests ({skipped} not run: they read fixture files from the checkout)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
