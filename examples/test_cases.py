#!/usr/bin/env python3
"""Every case of catalog/use-cases.md as a person meets it: the package is built and installed in a new
environment, and every example that stands on that page is run with it. An example stops by itself
at the first answer that is not the expected one; here is checked what it leaves at its end.

  sudo python3 examples/test_cases.py

With the official Python SDK of the Model Context Protocol installed (pip install mcp), case 1 is
also done by a client of that SDK.
"""
import glob
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(HERE)
NOBODY = 62009  # one more number that no user has: an ordinary user
# What the output has to end with, and what must be in it.
CASES = {
    "production": ("At the host: {'prod-db': '220 GB, 30 backups'}", ["Permission denied", "A person said no"]),
    "first-payment": ("At the bank: 1 payment of invoice 1042.", ["At the bank: 2 payments", "its end is not recorded"]),
    "outbox": ("Sent to: cho@shop.example", ["Sent to: someone@elsewhere.example", "already used for a different call"]),
    "audit": ("records are missing or added", ["refused: broken link", "refused: bad signature"]),
}


def installed(top):
    """The package, built and installed as a person would; not in packages/, where another test may be building."""
    spec = importlib.util.spec_from_file_location("build", os.path.join(ROOT, "scripts", "build_python_package.py"))
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    build.OUT = top + "/wheel"
    wheel = build.build()[1]
    subprocess.run([sys.executable, "-m", "venv", top + "/env"], check=True)
    subprocess.run([top + "/env/bin/python", "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "--no-index", "--no-deps", wheel], check=True)
    return top + "/env/bin/python"


def run(*command, env=None, **who):
    p = subprocess.run([command[0], "-B", *command[1:]], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=100, env={"PATH": os.environ["PATH"], **(env or {})}, **who)
    return p.returncode, p.stdout


def with_the_sdk():
    """Case 1 with a client that somebody else wrote: the tools, a call that waits, ana's yes, done, and once more."""
    import asyncio

    import mcp
    sys.path.insert(0, HERE)
    from stage import USERS, Stage
    deleted = []

    def host(method, path, body):
        if method == "DELETE":
            deleted.append(path)
        return 200, "gone"

    async def talk(s):
        become = f"import os, sys; os.setgroups([]); os.setgid({USERS['agent']}); os.setuid({USERS['agent']}); os.execv(sys.argv[1], sys.argv[1:])"
        server = mcp.StdioServerParameters(command=s.python, env={"PYTHONPATH": s.top + "/code"},
                                           args=["-c", become, s.python, "-B", "-m", "uncode", "mcp", "--socket", s.top + "/run/broker.sock"])

        async def steps(client):
            async def call(name, args, key):
                return (await client.call_tool(name, {"args": args, "key": key})).content[0].text
            print("tools", [t.name for t in (await client.list_tools()).tools])
            print(await call("volumes", {}, "look"))
            print(await call("delete_volume", {"name": "staging-db"}, "k"))
            s.person("ana", "approve", s.waits("ana", says="staging-db"), "--key", "ana.key", says="now allowed")
            print(await call("delete_volume", {"name": "staging-db"}, "k"))
            print(await call("delete_volume", {"name": "staging-db"}, "k"))
            print("deleted", deleted)
        if hasattr(mcp, "Client"):  # version 2 of the SDK
            async with mcp.Client(server) as client:
                await steps(client)
        else:
            async with mcp.stdio_client(server) as (read, write), mcp.ClientSession(read, write) as client:
                await client.initialize()
                await steps(client)
    with Stage(HERE + "/production", host) as s:
        s.serve()
        asyncio.run(talk(s))


def main():
    if sys.platform != "linux" or os.getuid() != 0:
        print("test_cases: this needs Linux and root, to be several users at once: sudo python3 examples/test_cases.py")
        return 1
    failed = []

    def ok(name, good, more=""):
        print(f"{'ok  ' if good else 'FAIL'} {name}{'' if good else ': ' + str(more)[-1500:]}", flush=True)
        if not good:
            failed.append(name)

    os.umask(0o022)
    top = tempfile.mkdtemp(prefix="uncode-cases-", dir="/tmp")
    os.chmod(top, 0o755)
    before = set(glob.glob("/tmp/uncode-example-*"))
    try:
        python = installed(top)
        with open(os.path.join(ROOT, "catalog", "use-cases.md"), encoding="utf-8") as fh:
            page = fh.read()
        ok("the page has the four cases, in the order they are run here", re.findall(r"examples/([a-z-]+)/run\.py$", page, re.M) == list(CASES), page[:300])
        for case, (end, words) in CASES.items():
            code, said = run(python, f"{HERE}/{case}/run.py")
            ok(f"{case}: does what the page says", code == 0 and said.rstrip().endswith(end) and all(w in said for w in words), (code, said))
        shutil.copytree(HERE, top + "/examples", ignore=shutil.ignore_patterns("__pycache__"))
        subprocess.run(["chmod", "-R", "a+rX", top + "/examples"], check=True)
        ordinary = {"user": NOBODY, "group": NOBODY, "extra_groups": [], "cwd": "/"}
        code, said = run(python, top + "/examples/audit/run.py", **ordinary)
        ok("audit: an ordinary user can run it", code == 0 and said.rstrip().endswith(CASES["audit"][0]), said)
        code, said = run(python, top + "/examples/production/run.py", **ordinary)
        ok("production: without root it says what it needs", code == 1 and "needs Linux and root" in said and "sudo" in said, said)
        if importlib.util.find_spec("mcp"):
            library = run(python, "-c", "import os, uncode; print(os.path.dirname(os.path.dirname(uncode.__file__)))")[1].strip()
            code, said = run(sys.executable, os.path.realpath(__file__), "sdk", env={**os.environ, "PYTHONPATH": library})
            left = said
            for words in ("tools ['volumes', 'delete_volume']", "Done.", "waits for a person's yes", "now allowed", "Done.", "Done.", "deleted ['/volumes/staging-db']"):
                left = left.partition(words)[2]  # each after the one before it, and nothing left when one is missing
            ok("production: a client of the official SDK goes through the whole case", code == 0 and left == "\n", said)
        else:
            print("NOT RUN  the client of the official SDK: pip install mcp")
        ok("nothing is left behind", set(glob.glob("/tmp/uncode-example-*")) == before, glob.glob("/tmp/uncode-example-*"))
    finally:
        shutil.rmtree(top, ignore_errors=True)
    print(f"\n{'FAIL' if failed else 'PASS'}  cases: {len(failed)} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(with_the_sdk() if sys.argv[1:] == ["sdk"] else main())
