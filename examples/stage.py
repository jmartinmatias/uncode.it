"""What the examples with a broker share: a temporary place for the broker, a server on this machine
that stands for the outside world, and four users who are not each other. Nothing is installed, and
everything is removed at the end. The users are numbers that belong to nobody.

The broker, the setup file and the commands are the real ones. Only the places, the users and the
keys in the setup are changed, and the commands are shown without the place of this broker.
"""
import http.server
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import textwrap
import threading
import urllib.error
import urllib.request

try:
    import uncode
except ImportError:
    sys.exit("install the package first: catalog/use-cases.md begins with how")

USERS = {"broker": 62001, "agent": 62002, "ana": 62003, "ben": 62004}
TOKEN = "a-made-up-token-4711"


class Stage:
    def __init__(self, folder, world):
        """world(method, path, body) is what the outside does when the token is right; it gives a status and an answer."""
        if sys.platform != "linux" or os.getuid() != 0:
            sys.exit(f"this needs Linux and root, to be four users at once: sudo {sys.executable} {sys.argv[0]}")
        for by in (signal.SIGTERM, signal.SIGHUP):  # the same way out as Ctrl-C
            signal.signal(by, lambda *_: sys.exit("stopped"))
        os.umask(0o022)
        self.top, self.python = tempfile.mkdtemp(prefix="uncode-example-", dir="/tmp"), os.path.realpath(sys.executable)
        self.running, self.server, self.said = {}, None, 0
        try:
            self.build(folder, world)
        except BaseException:
            self.__exit__()
            raise

    def build(self, folder, world):
        os.chmod(self.top, 0o755)
        # The broker does not start from code that others can write to, so it gets a copy that belongs to root.
        shutil.copytree(os.path.dirname(uncode.__file__), self.top + "/code/uncode", ignore=shutil.ignore_patterns("__pycache__"))
        subprocess.run(["chmod", "-R", "go=rX", self.top + "/code"], check=True)
        if subprocess.run([self.python, "-c", "import uncode"], **self.as_user("agent"), capture_output=True).returncode:
            sys.exit(f"another user cannot start {self.python}: make the environment with a Python that everybody may run")
        for name, user, mode in (("lib", "broker", 0o700), ("lib-started", "broker", 0o700), ("run", "broker", 0o755), ("ana", "ana", 0o700), ("ben", "ben", 0o700)):
            os.mkdir(f"{self.top}/{name}")
            os.chown(f"{self.top}/{name}", USERS[user], USERS[user])
            os.chmod(f"{self.top}/{name}", mode)
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler(world))
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.address = f"http://127.0.0.1:{self.server.server_port}"
        with open(os.path.join(folder, "setup.py"), encoding="utf-8") as fh:
            setup = fh.read()
        setup = re.sub(r"https://[a-z.]+\.example", self.address, setup.replace("/var/lib/uncode", self.top + "/lib")) + f"\nSOCKET = {self.top + '/run/broker.sock'!r}\n"
        for user, uid in USERS.items():
            setup = setup.replace(f'"{user}":', f"{uid}:")
            if f"THE KEY OF {user}" in setup:
                setup = setup.replace(f"THE KEY OF {user}", self.command(user, "keygen", user + ".key").split("public key: ")[1].split()[0])
        for name, text in (("setup.py", setup), ("token", TOKEN + "\n")):
            path = f"{self.top}/lib/{name}"
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
            os.chown(path, USERS["broker"], USERS["broker"])
            os.chmod(path, 0o600)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        for p in self.running.values():
            p.kill()
            p.wait()
        if self.server:
            self.server.shutdown()
            self.server.server_close()
        shutil.rmtree(self.top, ignore_errors=True)

    def as_user(self, user):
        home = f"{self.top}/{user}"
        return {"user": USERS[user], "group": USERS[user], "extra_groups": [], "cwd": home if os.path.isdir(home) else "/", "text": True,
                "env": {"PATH": os.environ["PATH"], "PYTHONPATH": self.top + "/code"}}

    def start(self, user, *command):
        p = subprocess.Popen([self.python, "-B", "-m", "uncode", *command], **self.as_user(user), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.running[user] = p
        return p

    def command(self, user, *command):
        return subprocess.run([self.python, "-B", "-m", "uncode", *command], **self.as_user(user), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60).stdout

    # ---- what is shown ----
    def tell(self, text):
        print(("\n" if self.said else "") + text)
        self.said += 1

    def answer(self, text, says):
        for line in text.strip().split("\n"):
            print(textwrap.fill(line.replace(self.top + "/lib", "/var/lib/uncode"), 110, initial_indent="    ", subsequent_indent="    ", break_long_words=False))
        if says not in text:
            sys.exit(f"STOPPED: this should have said {says!r}")
        return text

    def outside(self, method, path, body=None, token=None, says=""):
        """The agent goes to the world by itself, with the token or without."""
        print(f"agent  {method} {path} {json.dumps(body) if body else ''}".rstrip() + (" with the token" if token else " without a token"))
        ask = urllib.request.Request(self.address + path, json.dumps(body).encode() if body else None, {"Authorization": f"Bearer {token}"} if token else {}, method=method)
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(ask, timeout=10) as got:
                return self.answer(got.read().decode(), says)
        except urllib.error.HTTPError as err:
            with err:
                return self.answer(f"{err.code} {err.read().decode()}", says)
        except OSError as err:
            return self.answer(f"no answer ({type(err).__name__})", says)

    def reads(self, file, says):
        """The agent, as its own user, tries to read a file of the broker."""
        print(f"agent$ cat /var/lib/uncode/{file}")
        return self.answer(subprocess.run(["cat", f"{self.top}/lib/{file}"], **self.as_user("agent"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout, says)

    def serve(self):
        """Start the broker, again after a kill too, and wait until it listens."""
        broker = self.start("broker", "serve", "--setup", self.top + "/lib/setup.py")
        first = broker.stdout.readline()
        if "listening" not in first:
            sys.exit("the broker did not start: " + first + broker.communicate()[0])

    def kill(self):
        self.running["broker"].kill()
        self.running["broker"].wait()

    def agent(self, tool, args, key, says):
        """The agent asks as any agent would that speaks the Model Context Protocol: through `uncode mcp`."""
        print(f"agent  {tool} {json.dumps(args)}, key {key}")
        ask = [{"id": 1, "method": "tools/call", "params": {"name": tool, "arguments": {"args": args, "key": key}}}]
        if "agent" not in self.running:
            self.start("agent", "mcp", "--socket", self.top + "/run/broker.sock")
            ask.insert(0, {"id": 0, "method": "initialize", "params": {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "example", "version": "1"}}})
        p = self.running["agent"]
        for m in ask:
            p.stdin.write(json.dumps({"jsonrpc": "2.0", **m}) + "\n")
            p.stdin.flush()
            got = json.loads(p.stdout.readline())
        return self.answer(got["result"]["content"][0]["text"], says)

    def person(self, user, *command, says):
        """A person types a command of uncode."""
        print(f"{user}$ uncode {' '.join(json.dumps(c) if ' ' in c else c for c in command)}")
        return self.answer(self.command(user, *command, "--socket", self.top + "/run/broker.sock"), says)

    def waits(self, user, says):
        """The person looks at what waits, and gets the id of the newest."""
        return re.findall(r"^([0-9a-f]{12})  ", self.person(user, "pending", says=says), re.M)[-1]


def handler(world):
    class Outside(http.server.BaseHTTPRequestHandler):
        def do(self):
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            good = self.headers.get("Authorization") == f"Bearer {TOKEN}"
            code, said = world(self.command, self.path, json.loads(body or "null")) if good else (401, "who are you?")
            if code is None:
                return self.close_connection  # it hangs up and says nothing
            said = json.dumps(said).encode() if not isinstance(said, str) else said.encode()
            try:
                self.send_response(code)
                self.send_header("Content-Length", str(len(said)))
                self.end_headers()
                self.wfile.write(said)
            except OSError:
                pass  # whoever asked is gone

        do_GET = do_POST = do_DELETE = do

        def log_message(self, *a):
            pass
    return Outside
