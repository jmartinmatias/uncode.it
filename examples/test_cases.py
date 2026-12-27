#!/usr/bin/env python3
"""Every case of catalog/use-cases.md as a person meets it: the package is built and installed in a new
environment, and every example that stands on that page is run with it. An example stops by itself
at the first answer that is not the expected one; here is checked what it leaves at its end.

  sudo python3 examples/test_cases.py

Then one person follows the written steps for real use, for case 1: those of that page, of OPERATE.md and of
the agent's side in broker/README.md. That is done at the real places, in a view of the file system of its own,
which ends with the test.
With the official Python SDK of the Model Context Protocol installed (pip install mcp), case 1 is
also done by a client of that SDK.
"""
import glob
import http.server
import importlib.util
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading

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
    p = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=100, env={"PATH": os.environ["PATH"], **(env or {})}, **who)
    return p.returncode, p.stdout


def stopped(python, case, line, by):
    """End an example with a signal once it has printed that line: its last words, and which of its programs live on."""
    with subprocess.Popen([python, "-B", "-u", f"{HERE}/{case}/run.py"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env={"PATH": os.environ["PATH"]}) as p:
        next((said for said in p.stdout if line in said), None)
        with open(f"/proc/{p.pid}/task/{p.pid}/children") as fh:
            children = fh.read().split()
        p.send_signal(by)
        return p.communicate(timeout=60)[0].rstrip().split("\n")[-1], [c for c in children if os.path.exists("/proc/" + c)]


def written_steps(top):
    """What the pages say, in their order, from a checkout to a signed call, with the setup of case 1. The reader
    types the commands as they stand and changes what the text tells them to: the key, the setup, the id."""
    def mount(*how):
        subprocess.run(["mount", *how], check=True)

    def as_user(user, *command, **more):
        clean = ["env", "-i", f"HOME=/home/{user}", "PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"]
        return subprocess.run(["runuser", "-u", user, "--", *clean, *command], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=90, **more).stdout

    def types(command, **more):
        said = as_user("ana", "bash", "-c", "cd ~/uncode.it\n" + command, **more)
        print("$ " + command.strip() + "\n" + said, flush=True)
        return said

    mount("-t", "tmpfs", "t", top)
    for n, place in enumerate(("/etc", "/opt", "/home", "/var/lib", "/usr/local")):
        os.makedirs(f"{top}/{n}/new"), os.makedirs(f"{top}/{n}/work")
        mount("-t", "overlay", "o", "-o", f"lowerdir={place},upperdir={top}/{n}/new,workdir={top}/{n}/work", place)
    mount("-t", "tmpfs", "-o", "mode=755", "t", "/run")
    subprocess.run(["useradd", "--create-home", "ana"], check=True)
    with open("/etc/sudoers.d/ana", "w") as fh:
        fh.write("ana ALL=(ALL) NOPASSWD: ALL\n")
    os.mkdir("/home/ana/uncode.it")
    subprocess.run(["cp", "-r", "--parents", "LICENSE", "NOTICE", "OPERATE.md", "scripts", "specs", "implementations/python", "broker", "command", "verify", "examples", "/home/ana/uncode.it"], cwd=ROOT, check=True)
    subprocess.run(["chown", "-R", "ana:", "/home/ana/uncode.it"], check=True)
    deleted = []

    class Host(http.server.BaseHTTPRequestHandler):
        def do_DELETE(self):
            deleted.append((self.path, self.headers["Authorization"]))
            self.send_response(200)
            self.end_headers()
    server = http.server.HTTPServer(("127.0.0.1", 0), Host)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def blocks(page, title):
        with open(os.path.join(ROOT, page), encoding="utf-8") as fh:
            return re.findall(r"^```\w+\n(.*?)^```", fh.read().split(f"# {title}\n")[1].split("\n## ")[0], re.M | re.S)
    install, own_setup = blocks("catalog/use-cases.md", "Use cases")
    (keygen, setup), (_, check, _), _ = (block.strip().split("\n") for block in blocks("OPERATE.md", "Set up"))
    types(install)
    key = types(keygen).partition("public key: ")[2][:64]
    types(setup.replace("--agent bot", "--agent agent").replace("PUBLIC", key))
    types(own_setup, input="the-password\n")
    types(f"sudo sed -i 's/THE KEY OF ana/{key}/; s#https://api.host.example#http://127.0.0.1:{server.server_port}#' /var/lib/uncode/setup.py")
    types(check)
    types("sudo -u uncode-broker uncode serve > ~/broker.out 2>&1 &\nuntil grep . ~/broker.out; do sleep 0.1; done")  # systemd is not in this view
    client = json.loads(blocks("broker/README.md", "The agent's side")[-1])["mcpServers"]["uncode"]
    ask = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "delete_volume", "arguments": {"args": {"name": "staging-db"}, "key": "k"}}}) + "\n"
    print(as_user("agent", client["command"], *client["args"], input=ask, cwd="/"))
    pending, approve = blocks("OPERATE.md", "Answer")[0].strip().split("\n")
    ours, theirs = os.openpty()  # approve asks at a terminal, and the reader types yes
    os.write(ours, b"yes\n")
    types(approve.replace("1a2b3c4d5e6f", types(pending)[:12]), stdin=theirs)
    print(as_user("agent", client["command"], *client["args"], input=ask * 2, cwd="/"))
    print("deleted", deleted)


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
            s.person("ana", "approve", s.waits("ana", says="staging-db"), "--key", "ana.key", "--yes", says="now allowed")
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

    def not_run(name, needs):
        """Left out on a machine that cannot, and never without a word in CI."""
        if os.environ.get("CI"):
            ok(name, False, f"in CI it has to run, and it needs {needs}")
        else:
            print(f"NOT RUN  {name}: it needs {needs}")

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
            code, said = run(python, "-B", f"{HERE}/{case}/run.py")
            ok(f"{case}: does what the page says", code == 0 and said.rstrip().endswith(end) and all(w in said for w in words), (code, said))
        shutil.copytree(HERE, top + "/examples", ignore=shutil.ignore_patterns("__pycache__"))
        subprocess.run(["chmod", "-R", "a+rX", top + "/examples"], check=True)
        ordinary = {"user": NOBODY, "group": NOBODY, "extra_groups": [], "cwd": "/"}
        code, said = run(python, "-B", top + "/examples/audit/run.py", **ordinary)
        ok("audit: an ordinary user can run it", code == 0 and said.rstrip().endswith(CASES["audit"][0]), said)
        code, said = run(python, "-B", top + "/examples/production/run.py", **ordinary)
        ok("production: without root it says what it needs", code == 1 and "needs Linux and root" in said and "sudo" in said, said)
        for case, line, by in (("production", "cat /var/lib/uncode/token", signal.SIGTERM), ("first-payment", "is killed before", signal.SIGHUP), ("audit", "WITH UNCODE", signal.SIGTERM)):
            said, left = stopped(python, case, line, by)
            ok(f"{case}: ended by {by.name} it stops what it started", said == "stopped" and not left, (said, left))
        steps, apart = "the written steps lead from nothing to a signed call", ("unshare", "--mount", "--propagation", "private", "--pid", "--fork", "--mount-proc", "--kill-child")
        if run(*apart, "true")[0]:
            not_run(steps, "a kernel that lets root make a mount namespace")
        else:
            os.mkdir(top + "/view")
            code, said = run(*apart, sys.executable, "-B", os.path.realpath(__file__), "steps", top + "/view")
            ok(steps, code == 0 and "nothing unsafe was found" in said and "waits for a person" in said and "now allowed" in said
               and said.endswith("deleted [('/volumes/staging-db', 'Bearer the-password')]\n"), said)
        client = "production: a client of the official SDK goes through the whole case"
        if importlib.util.find_spec("mcp"):
            library = run(python, "-B", "-c", "import os, uncode; print(os.path.dirname(os.path.dirname(uncode.__file__)))")[1].strip()
            code, said = run(sys.executable, "-B", os.path.realpath(__file__), "sdk", env={**os.environ, "PYTHONPATH": library})
            left = said
            for words in ("tools ['volumes', 'delete_volume']", "Done.", "waits for a person's yes", "now allowed", "Done.", "Done.", "deleted ['/volumes/staging-db']"):
                left = left.partition(words)[2]  # each after the one before it, and nothing left when one is missing
            ok(client, code == 0 and left == "\n", said)
        else:
            not_run(client, f"pip install mcp for {sys.executable}")
        ok("nothing is left behind", set(glob.glob("/tmp/uncode-example-*")) == before, glob.glob("/tmp/uncode-example-*"))
    finally:
        shutil.rmtree(top, ignore_errors=True)
    print(f"\n{'FAIL' if failed else 'PASS'}  cases: {len(failed)} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(with_the_sdk() if sys.argv[1:] == ["sdk"] else written_steps(sys.argv[2]) if sys.argv[1:2] == ["steps"] else main())
