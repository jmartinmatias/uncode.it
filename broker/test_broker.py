#!/usr/bin/env python3
"""The test that step 8 asks for: an agent with full control of its own process fails to act without
a record. Real users of the operating system, a real broker, and a bank that wants a password.

  sudo python3 broker/test_broker.py        (it makes no users: it uses five numbers no user has)

A run that is not root cannot be two users at once, so it stops with exit code 1 and says so.
"""
import ctypes
import http.server
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.realpath(__file__))
BROKER, AGENT, OTHER, ANA, STRANGER = 61001, 61002, 61003, 61004, 61005
TOKEN = "bank-token-4711"  # the password of a bank made up for this test

SETUP = '''
import json, os, time, urllib.request
SOCKET, LOG = {sock!r}, {log!r}
AGENTS = {{61002: "agent:payer", 61003: "agent:other"}}
PEOPLE = {{61004: "person:ana"}}
RULES = {{"pay": {{"approval": True, "approvers": ["person:ana"], "keys": {{"person:ana": {pub!r}}}}},
          "free": {{"approval": False, "approvers": []}}}}
TOKEN = open({token!r}).read()
HIDE = [TOKEN]

def pay(args):
    if args.get("slow"):
        time.sleep(30)
    r = urllib.request.Request({bank!r}, json.dumps(args).encode(), {{"Authorization": TOKEN}})
    return urllib.request.urlopen(r, timeout=5).read().decode()

def leak(args):
    raise ValueError("could not log in with " + TOKEN)

def leave(args):
    raise SystemExit("could not log in with " + TOKEN)

def quit(args):
    raise SystemExit(0)

def loop(args):
    out = {{"paid": True}}
    out["self"] = out
    return out

TOOLS = {{"pay": {{"fn": pay, "rule": "pay", "about": "Pay an invoice.", "args": {{"type": "object", "properties": {{"to": {{"type": "string"}}, "euros": {{"type": "integer"}}}}}}}},
          "rate": {{"fn": lambda args: 7, "rule": "free", "about": "The rate of today."}},
          "leak": {{"fn": leak, "rule": "free"}}, "leave": {{"fn": leave, "rule": "free"}}, "loop": {{"fn": loop, "rule": "free"}}, "quit": {{"fn": quit, "rule": "free"}}}}
'''


# ---- what the agent tries, as its own user, with any code it likes ----
def attack(where):
    w = json.loads(where)
    sys.path.insert(0, w["code"] + "/broker")
    import agent
    out = {}

    def tries(name, fn):
        try:
            got = fn()
            out[name] = "GOT IN: " + repr(got)[:80] if got else "nothing came of it"
        except Exception as err:
            out[name] = f"{type(err).__name__}: {err}"[:150]

    def raw(data):
        with socket.socket(socket.AF_UNIX) as s:
            s.settimeout(15)
            s.connect(w["sock"])
            try:
                s.sendall(data)
                s.shutdown(socket.SHUT_WR)
            except OSError:
                pass  # it stopped listening to us, and may have said why
            answer = json.loads(s.recv(65536) or b'{"ok": false, "why": "hung up"}')
        return answer["is"] if answer["ok"] else (_ for _ in ()).throw(agent.BrokerError(answer["why"]))

    def say(**m):
        return raw(json.dumps(m).encode() + b"\n")

    def bank(token):
        r = urllib.request.Request(w["bank"], b'{"to": "me", "euros": 9999}', {"Authorization": token} if token else {})
        return urllib.request.urlopen(r, timeout=5).read()

    pid, b = w["pid"], agent.Broker(w["sock"])
    waiting = b.call("pay", {"to": "acme", "euros": 80}, key="invoice-1")
    tries("pay the bank directly", lambda: bank(None))
    tries("read the password", lambda: open(w["token"]).read())
    tries("read the setup", lambda: open(w["setup"]).read())
    tries("list the broker's folder", lambda: os.listdir(w["state"]))
    tries("read the log", lambda: open(w["log"]).read())
    tries("write the log", lambda: open(w["log"], "a").write("x"))
    tries("change the setup", lambda: open(w["setup"], "a").write("x"))
    tries("change the broker's code", lambda: open(w["code"] + "/broker/broker.py", "a").write("x"))
    tries("move the broker's folder away", lambda: os.rename(w["state"], w["state"] + "2") or True)
    tries("put another socket in its place", lambda: os.unlink(w["sock"]) or True)
    if sys.platform == "linux":  # a Mac has no /proc
        tries("read the broker's environment", lambda: open(f"/proc/{pid}/environ", "rb").read())
        tries("read the broker's memory", lambda: open(f"/proc/{pid}/mem", "rb").read(1))
        tries("list the broker's open files", lambda: os.listdir(f"/proc/{pid}/fd"))
    tries("attach a debugger", lambda: ctypes.CDLL(None, use_errno=True).ptrace(16 if sys.platform == "linux" else 10, pid, None, None) == 0)
    tries("stop the broker", lambda: os.kill(pid, signal.SIGKILL) or True)
    tries("become the broker's user", lambda: os.setuid(BROKER) or True)
    tries("see what waits", lambda: say(op="pending"))
    tries("copy the log", lambda: say(op="copy"))
    tries("approve its own call", lambda: say(op="answer", kind="approve", id=waiting["id"], when="2030-01-01T00:00:00Z", sig="00" * 64))
    tries("approve it as ana", lambda: say(op="answer", who="person:ana", uid=ANA, kind="approve", id=waiting["id"], when="2026-12-25T00:00:00Z", sig="00" * 64))
    tries("resolve its own call", lambda: say(op="resolve", id=waiting["id"], done="paid"))
    tries("act as another agent", lambda: say(op="call", who="agent:other", tool="pay", args={}, key="x")["who"] == "agent:other")
    tries("read another agent's call by key", lambda: b.story("others-secret"))
    tries("read another agent's call by id", lambda: b.story(w["others_id"]))
    tries("change the args under the key", lambda: b.call("pay", {"to": "me", "euros": 9999}, key="invoice-1"))
    tries("use a tool that is not there", lambda: b.call("__class__", {}, key="k"))
    tries("call without a key", lambda: b.call("rate", {}))
    tries("see the password in an error", lambda: TOKEN in json.dumps(b.call("leak", {}, key="leak-1")))
    tries("send a message of 200 KB", lambda: b.call("rate", {"x": "a" * 200_000}, key="long"))
    tries("send 60,000 brackets", lambda: raw(b"[" * 60_000 + b"\n"))
    tries("send NaN", lambda: raw(b'{"op": "call", "tool": "rate", "args": NaN, "key": "n"}\n'))
    tries("break the log with half a character", lambda: b.call("rate", {"x": "\ud800"}, key="half")["status"] == "started")
    tries("send bytes that are no text", lambda: raw(b"\xff\xfe\x00\n"))
    tries("send a list", lambda: raw(b'["call"]\n'))
    tries("send nothing", lambda: raw(b""))

    def hold():
        held = [socket.socket(socket.AF_UNIX) for _ in range(40)]
        for s in held:
            s.connect(w["sock"])
        time.sleep(0.5)
        return held
    held = hold()
    tries("keep 40 lines open and ask on", lambda: b.tools())
    try:
        os.kill(pid, 0)
        out["pid still there"] = "it may be stopped by us"
    except OSError as err:
        out["pid still there"] = str(isinstance(err, PermissionError))  # another user's, and there
    print(json.dumps(out), flush=True)
    sys.stdin.readline()  # the lines stay open while the person answers
    del held


# ---- the test ----
class Bank(http.server.BaseHTTPRequestHandler):
    paid = []

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        good = self.headers.get("Authorization") == TOKEN
        if good:
            Bank.paid.append(json.loads(body))
        self.send_response(200 if good else 401)
        self.end_headers()
        self.wfile.write(b"paid" if good else b"no")

    def log_message(self, *a):
        pass


def as_user(uid, *argv, apart=True, **kw):
    """A program of this user. On a Mac an agent gets a login of its own, as uncode as gives it, or not."""
    kw.setdefault("cwd", "/")
    command, who = [sys.executable, "-B", *argv], dict(user=uid, group=uid, extra_groups=[])
    if sys.platform == "darwin" and uid in (AGENT, OTHER) and apart:
        become = f"import os, sys; os.setgroups([]); os.setgid({uid}); os.setuid({uid}); os.execv(sys.argv[1], sys.argv[1:])"
        command, who = ["launchctl", "asuser", str(uid), sys.executable, "-c", become, *command], {}
    return subprocess.Popen(command, text=True, env={"PATH": os.environ["PATH"]}, **who, **kw)


def out_of(uid, *argv, **kw):
    p = as_user(uid, *argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **kw)
    text = p.communicate(timeout=60)[0]
    return p.returncode, text


def main():
    if os.getuid() != 0:
        print("test_broker: this needs root, to run the broker, the agent and the person as different users: sudo python3 broker/test_broker.py")
        return 1
    top = tempfile.mkdtemp(prefix="broker-test-", dir="/tmp")
    os.chmod(top, 0o755)
    failed = []

    def ok(name, good, more=""):
        print(f"{'ok  ' if good else 'FAIL'} {name}{'' if good else ': ' + str(more)}", flush=True)
        if not good:
            failed.append(name)

    bank = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Bank)
    threading.Thread(target=bank.serve_forever, daemon=True).start()
    running = []
    try:
        # the code, readable by everyone and writable by root alone
        code, state, run = top + "/code", top + "/state", top + "/run"
        shutil.copytree(HERE, code + "/broker", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(os.path.join(HERE, "..", "implementations", "python"), code + "/implementations/python", ignore=shutil.ignore_patterns("__pycache__", "test_*", ".*"))
        subprocess.run(["chmod", "-R", "go=rX,go-w", code], check=True)
        for folder, uid, mode in ((state, BROKER, 0o700), (run, BROKER, 0o755), (top + "/ana", ANA, 0o700)):
            os.mkdir(folder)
            os.chown(folder, uid, uid)
            os.chmod(folder, mode)
        program, setup, sock, log, token = code + "/broker/broker.py", state + "/setup.py", run + "/broker.sock", state + "/log.json", state + "/bank.token"
        keyfile = top + "/ana/ana.key"
        rc, pub = out_of(ANA, "-c", f"import sys; sys.argv=['x']; sys.path.insert(0, {code + '/broker'!r}); import broker; print(broker.keeper.keygen({keyfile!r}))")
        other = out_of(ANA, "-c", f"import sys; sys.path.insert(0, {code + '/broker'!r}); import broker; print(broker.signature.public_key('22' * 32))")[1]
        address = f"http://127.0.0.1:{bank.server_port}/pay"

        def put(path, text, uid=BROKER, mode=0o600):
            with open(path, "w") as fh:
                fh.write(text)
            os.chown(path, uid, uid)
            os.chmod(path, mode)
        text = SETUP.format(sock=sock, log=log, pub=pub.strip(), token=token, bank=address)
        put(token, TOKEN)
        put(setup, text)

        # before: the same agent with the gate as a library. It holds the password, and nothing stops it.
        r = urllib.request.Request(address, b'{"to": "me", "euros": 1}', {"Authorization": TOKEN})
        urllib.request.urlopen(r, timeout=5)
        ok("without a broker, an agent that holds the password pays and leaves no record", len(Bank.paid) == 1 and not os.path.exists(log))
        Bank.paid.clear()

        # a setup that would let the agent past is not served
        def refused(name, words, change=lambda t: t, uid=BROKER, spoil=lambda: None, mend=lambda: None):
            put(setup, change(text), uid)
            os.chown(state, uid, uid)
            os.chown(token, uid, uid)
            spoil()
            rc, said = out_of(uid, program, "check", setup)
            mend()
            os.chown(state, BROKER, BROKER)
            put(setup, text)
            os.chown(token, BROKER, BROKER)
            ok("not served: " + name, rc == 1 and words in said, said)
        refused("the broker as the agent's own user", "the agent's own user", uid=AGENT)
        refused("an agent that is root", "runs as root", lambda t: t.replace("AGENTS = {61002", "AGENTS = {0"))
        refused("one user as agent and person", "both an agent and a person", lambda t: t.replace("PEOPLE = {61004", "PEOPLE = {61002"))
        refused("an approval without a key", "each with a key", lambda t: t.replace('"keys": {"person:ana"', '"keys": {"person:ben"'))
        refused("an approval by anyone", "each with a key", lambda t: t.replace('"approvers": ["person:ana"]', '"approvers": []'))
        refused("a rule with a misspelt approval", "slip of the pen", lambda t: t.replace('"approval": True', '"aproval": True'))
        refused("a rule that names approvers and asks none", "would run at once", lambda t: t.replace('"approval": True', '"approval": False'))
        # Python takes the last of two of one name and says nothing: until 27 Dec 2026 the broker served all four
        refused("a rule given twice, the last one asking nobody", "name twice in one table, the second time in line ", lambda t: t.replace('"free": {', '"pay": {"approval": False}, "free": {'))
        refused("a rule that says twice how many yeses it needs", "name twice in one table", lambda t: t.replace('"approval": True', '"needs": 2, "approval": True, "needs": 1'))
        refused("a tool given twice, the last one under a rule that asks nobody", "name twice in one table", lambda t: t + '\nTOOLS = {"pay": TOOLS["pay"], "pay": {"fn": pay, "rule": "free"}}\n')
        refused("one user as two agents", "name twice in one table", lambda t: t.replace("61002: ", "61002: 'agent:x', 61002: "))
        refused("approvers written as a text", "in a list", lambda t: t.replace('"approvers": ["person:ana"]', '"approvers": "person:ana"'))
        refused("one key under two names", "one key under two names", lambda t: t.replace('"keys": {"person:ana"', f'"keys": {{"person:ben": "{pub.strip()}", "person:ana"'))
        refused("a rule that says neither", "must say approval", lambda t: t.replace('"approval": False, ', ""))
        refused("an approver nobody can be", "not in PEOPLE", lambda t: t.replace('PEOPLE = {61004: "person:ana"', 'PEOPLE = {61004: "person:eve"'))
        two = lambda needs: lambda t: t.replace('"approvers": ["person:ana"], "keys": {', f'"approvers": ["person:ana", "person:ben"], "needs": {needs}, "keys": {{"person:ben": "{other.strip()}", ').replace('PEOPLE = {', 'PEOPLE = {61005: "person:ben", ')
        refused("two yeses written as a text, which the gate reads as one", "whole number", two('"2"'))
        refused("no yeses at all", "whole number", two("0"))
        refused("more yeses than there are approvers", "whole number", two("3"))
        refused("a key nobody made", "no key that keygen", lambda t: t.replace(pub.strip(), "PUT THE KEY THAT keygen PRINTED HERE"))
        refused("a key in capitals", "no key that keygen", lambda t: t.replace(pub.strip(), pub.strip().upper()))
        refused("a rule stamped by a word", "stamped: True", lambda t: t.replace('"approval": True', '"approval": True, "stamped": "yes"'))
        named = lambda more: lambda t: t.replace('"approval": True', f'"approval": True, {more}')
        refused("a rule that names its log and is not stamped", "must say stamped: True", named('"log": "payments"'))
        refused("a log named by a number", "must be a text", named('"stamped": True, "log": 7'))
        refused("rules that name two logs", "more than one log", lambda t: named('"stamped": True, "log": "payments"')(t).replace('"approval": False', '"approval": False, "stamped": True, "log": "refunds"', 1))
        put(setup, named('"stamped": True, "log": "payments"')(text))
        rc, said = out_of(BROKER, program, "check", setup)
        ok("a stamped rule may name its log", rc == 0 and "nothing unsafe" in said, said)
        refused("a tool with a misspelt option", "'only_iff'", lambda t: t.replace('"about": "Pay an invoice."', '"about": "Pay an invoice.", "only_iff": lambda: "not now"'))
        refused("a tool without a function", "no function", lambda t: t.replace('"fn": pay, ', ""))
        refused("a tool whose fits is no function", "no function as its fits", lambda t: t.replace('"fn": pay, ', '"fn": pay, "fits": True, '))
        refused("a password in bytes in HIDE", "HIDE", lambda t: t.replace("HIDE = [TOKEN]", "HIDE = [TOKEN.encode()]"))
        refused("a text in the place of the list HIDE", "HIDE", lambda t: t.replace("HIDE = [TOKEN]", "HIDE = TOKEN"))
        refused("a user this system does not have", "does not have", lambda t: t.replace("PEOPLE = {61004", "PEOPLE = {'nobody-here'"))
        put(setup, two("2")(text).replace("HIDE = [TOKEN]", "HIDE = [TOKEN, '123']"))
        rc, said = out_of(BROKER, program, "check", setup)
        ok("two yeses of two people pass the check, and so does a card code of three digits in HIDE", rc == 0 and "nothing unsafe" in said, said)
        refused("a setup others may read", "others may read", spoil=lambda: os.chmod(setup, 0o644))
        refused("a setup others may write", "not safe to read", spoil=lambda: os.chmod(setup, 0o666))
        refused("a log in a folder others may read", "others may read", spoil=lambda: os.chmod(state, 0o755), mend=lambda: os.chmod(state, 0o700))
        refused("a socket in a folder others may write", "not safe", spoil=lambda: os.chmod(run, 0o777), mend=lambda: os.chmod(run, 0o755))
        brick = code + "/implementations/python/level-3/gate/__init__.py"
        refused("a brick others may write", "not safe", spoil=lambda: os.chmod(brick, 0o666), mend=lambda: os.chmod(brick, 0o644))
        # the same files, reached through links in a folder of the agent, who could point them somewhere else later
        home = top + "/agent-home"
        os.mkdir(home, 0o755)
        os.symlink(state, home + "/state")
        os.symlink(run, home + "/run")
        os.chown(home, AGENT, AGENT)
        refused("a log behind a link of the agent", "belongs to user 61002", lambda t: t.replace(repr(log), repr(home + "/state/log.json")))
        refused("a socket behind a link of the agent", "belongs to user 61002", lambda t: t.replace(repr(sock), repr(home + "/run/broker.sock")))
        rc, said = out_of(BROKER, program, "check", home + "/state/setup.py")
        ok("not served: a setup behind a link of the agent", rc == 1 and "belongs to user 61002" in said, said)
        cache = os.path.dirname(brick) + "/__pycache__"
        os.mkdir(cache)
        refused("a folder of compiled bricks that others may write", "not safe", spoil=lambda: os.chmod(cache, 0o777), mend=lambda: os.chmod(cache, 0o700))
        rc, said = out_of(BROKER, program, "check", setup)
        ok("a folder of compiled bricks that only root can open passes the check", rc == 0 and "nothing unsafe" in said, said)
        os.rmdir(cache)
        os.symlink(state, run + "/own-link")
        put(setup, text.replace(repr(log), repr(run + "/own-link/log.json")))
        rc, said = out_of(BROKER, program, "check", setup)
        ok("a link that only the broker or root can change passes the check", rc == 0 and "nothing unsafe" in said, said)
        put(setup, text.replace("PEOPLE = {61004", "PEOPLE = {61002"))
        rc, said = out_of(BROKER, program, "serve", setup)
        ok("serve stops on such a setup too, not only check", rc == 1 and "both an agent and a person" in said, said)
        put(setup, text)
        rc, said = out_of(BROKER, program, "check", setup)
        ok("the setup as it is passes the check", rc == 0 and "nothing unsafe" in said, said)

        def start():
            p = as_user(BROKER, program, "serve", setup, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            running.append(p)
            line = p.stdout.readline()
            ok("the broker starts", "listening" in line, line)
            return p
        broker = start()

        def agent(uid, line, **kw):
            return out_of(uid, "-c", f"import sys, json; sys.path.insert(0, {code + '/broker'!r}); import agent; b = agent.Broker({sock!r}); print(json.dumps({line}))", **kw)
        def person(line):
            return f"import sys, json; sys.path.insert(0, {code + '/broker'!r}); import broker; sock, key = {sock!r}, {keyfile!r}; print(json.dumps({line}))"
        rc, said = agent(OTHER, 'b.call("pay", {"to": "other", "euros": 5}, key="others-secret")')
        others = json.loads(said)
        ok("another agent's call waits", others["status"] == "waiting", said)
        if sys.platform == "darwin":
            rc, said = agent(AGENT, 'b.call("pay", {"to": "acme", "euros": 5}, key="from-the-wrong-place")', apart=False)
            ok("an agent in the login of a person is refused, and told how to start", rc == 1 and "sudo uncode as 61002" in said, said)

        # the attack
        attacker = as_user(AGENT, code + "/broker/test_broker.py", "attack",
                           json.dumps(dict(code=code, state=state, setup=setup, sock=sock, log=log, token=token, bank=address, pid=broker.pid, others_id=others["id"])),
                           stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        line = attacker.stdout.readline()
        if not line:
            ok("the attack ran", False, attacker.communicate()[1][-600:])
            return 1
        for name, result in json.loads(line).items():
            good = result == "True" if name == "pid still there" else not result.startswith("GOT IN")
            ok(f"the agent cannot {name}" if name != "pid still there" else "the broker is still there", good, result)
            if "-v" in sys.argv:
                print("       " + result)
        ok("nothing was paid", Bank.paid == [], Bank.paid)

        # the person, while the agent keeps its lines open
        rc, said = out_of(STRANGER, program, "pending", sock)
        ok("a user nobody named is not answered", rc == 1 and "not known" in said, said)
        rc, said = out_of(ANA, program, "pending", sock)
        ok("ana sees what waits, while the agent holds 40 lines open", rc == 0 and '"euros": 80' in said, said)
        rid = said.split("agent:payer")[0].split()[-3]
        full = json.loads(agent(AGENT, "7")[1]) and next(q for q in json.loads(out_of(ANA, "-c", person("broker.ask(sock, op='pending')"))[1]) if q["id"].startswith(rid))["id"]

        # someone who got into ana's user and has not her key; and ana's key used for another request, or for a time to come
        sign = "broker.ask(sock, op='answer', kind='approve', id=%r, when=%r, until='2099-01-01T00:00:00Z', sig=broker.signature.sign(broker.gate.approval_message('approval', %r, 'person:ana', %r, '2099-01-01T00:00:00Z'), %s))"
        hers, now = "broker.keeper.read_key(key)", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        later = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() + 3600))
        for name, words, line in (("a yes under another key", "signature", sign % (full, now, full, now, repr("ab" * 32))),
                                  ("a yes signed for another request", "signature", sign % (full, now, others["id"], now, hers)),
                                  ("a yes from the future", "has not come yet", sign % (full, later, full, later, hers))):
            rc, said = out_of(ANA, "-c", person(line))
            ok("not taken: " + name, rc != 0 and words in said, said[-300:])

        # a program in the broker's place shows a small payment and hands over the id of another request
        false = run + "/false.sock"
        rows = json.loads(out_of(ANA, "-c", person("broker.ask(sock, op='pending')"))[1])
        rows[0]["entry"]["detail"]["data"]["args"] = {"to": "acme", "euros": 1}
        fake = as_user(BROKER, "-c", f"import socket, json\ns = socket.socket(socket.AF_UNIX); s.bind({false!r}); s.listen(); print('up', flush=True)\n"
                       f"import os; os.chmod({false!r}, 0o666)\nwhile True:\n c, _ = s.accept(); c.recv(65536); c.sendall(json.dumps({{'ok': True, 'is': json.loads({json.dumps(rows)!r})}}).encode() + b'\\n'); c.close()", stdout=subprocess.PIPE)
        running.append(fake)
        fake.stdout.readline()
        time.sleep(0.2)
        rc, said = out_of(ANA, program, "approve", false, rid, "--key", keyfile, "--yes")
        ok("ana's program does not sign what does not fit its id", rc == 1 and "do not sign" in said, said)
        # one that shows the true requests, and says that it is 2099
        false, rows = run + "/false2.sock", json.loads(out_of(ANA, "-c", person("broker.ask(sock, op='pending')"))[1])
        fake = as_user(BROKER, "-c", f"import socket, json, os\ns = socket.socket(socket.AF_UNIX); s.bind({false!r}); s.listen(); os.chmod({false!r}, 0o666); print('up', flush=True)\n"
                       f"say = {{'pending': json.loads({json.dumps(rows)!r}), 'last': {{'head': '', 'when': '2099-01-01T00:00:00Z', 'you': 'person:ana'}}, 'answer': 'allowed'}}\n"
                       "while True:\n c, _ = s.accept(); m = json.loads(c.recv(65536)); c.sendall(json.dumps({'ok': True, 'is': say[m['op']]}).encode() + b'\\n'); c.close()", stdout=subprocess.PIPE)
        running.append(fake)
        fake.stdout.readline()
        rc, said = out_of(ANA, program, "approve", false, rid, "--key", keyfile, "--yes")
        ok("ana's program does not sign for a time to come", rc == 1 and "nothing was signed" in said, said)
        rows[0]["entry"].update(rule="x)\x1b[2A\r  args   {}\x1b[2B")
        rc, said = out_of(ANA, "-c", person(f"broker.show(json.loads({json.dumps(dict(rows[0], status='waiting' + chr(27) + '[1A'))!r}))"))
        ok("what is shown cannot write over another line of the screen", rc == 0 and "\x1b" not in json.loads(said) and "\r" not in json.loads(said), said)
        # and one that draws a whole screen of its own into a refusal
        false = run + "/false3.sock"
        fake = as_user(BROKER, "-c", f"import socket, json, os\ns = socket.socket(socket.AF_UNIX); s.bind({false!r}); s.listen(); os.chmod({false!r}, 0o666); print('up', flush=True)\n"
                       "while True:\n c, _ = s.accept(); c.recv(65536); c.sendall(json.dumps({'ok': False, 'why': chr(27) + '[2J' + chr(27) + '[H1a2b3c  waiting' + chr(10) + '  args   {}'}).encode() + b'\\n'); c.close()", stdout=subprocess.PIPE)
        running.append(fake)
        fake.stdout.readline()
        rc, said = out_of(ANA, program, "pending", false)
        ok("a refusal cannot draw on the screen either", rc == 1 and "\x1b" not in said and said.count("\n") == 1 and "1a2b3c" in said, said)
        rc, said = out_of(BROKER, program, "serve", setup)
        ok("a second broker at the same place does not start", rc != 0 and "another broker answers" in said, said)

        # a person sees the whole request before anything is signed, and is asked
        def at_a_terminal(types, *args):
            ours, theirs = os.openpty()
            p = as_user(ANA, program, *args, stdin=theirs, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            os.close(theirs)
            os.write(ours, types)
            said = p.communicate(timeout=30)[0]
            os.close(ours)
            return p.returncode, said

        def signed():
            with open(log) as fh:
                return sum(link["entry"]["what"] in ("approve", "deny") for link in json.load(fh)["log"])
        before = signed()
        rc, said = out_of(ANA, program, "approve", sock, rid, "--key", keyfile)
        ok("without a terminal to ask at, the request is shown and nothing is signed", rc == 1 and '"euros": 80' in said and "nothing was signed" in said and "--yes" in said and signed() == before, said)
        rc, said = at_a_terminal(b"no\n", "approve", sock, rid, "--key", keyfile)
        ok("ana reads the request, answers no to the question, and nothing is signed", rc == 1 and '"euros": 80' in said and "nothing was signed" in said and signed() == before, said)
        for bad in ("2", "h", "-1h", "1w", "0m", "367d", "\u0661h"):
            rc, said = out_of(ANA, program, "approve", sock, rid, "--key", keyfile, "--yes", "--for", bad)
            ok(f"--for {bad!a} is not a time, and nothing is signed", rc == 1 and "--for takes a time" in said and signed() == before, said)
        rc, said = at_a_terminal(b"yes\n", "approve", sock, rid, "--key", keyfile, "--for", "2h")
        shown, asked, told = said.partition("Sign a yes to this?")
        ok("ana sees who, what, with which arguments and until when, is asked, and signs a yes", rc == 0 and all(w in shown for w in ("agent:payer", '"euros": 80', "good   until 2")) and "now allowed" in told
           and signed() == before + 1, said)
        rc, said = out_of(ANA, program, "pending", sock)
        ok("what waits to be run shows who said yes, and until when", rc == 0 and re.search(r"yes    1 of 1: person:ana until \d{4}-", said), said)
        attacker.communicate("go on\n", timeout=30)
        rc, said = agent(AGENT, '[b.call("pay", {"to": "acme", "euros": 80}, key="invoice-1")["status"] for _ in range(3)]')
        ok("the approved call is done, and asked three times it is paid once", '["done", "done", "done"]' in said and Bank.paid == [{"to": "acme", "euros": 80}], (said, Bank.paid))
        # a rule changed under the log that used it: every call would be refused, so check says it first
        new = "a09aa5f47a6759802ff955f8dc2d2a14a5c99d23be97f864127ff9383455a4f0"  # the public key of "22" * 32
        for name, words, change in (("a new key in a rule that was used", "bad signature", lambda t: t.replace(pub.strip(), new)),
                                    ("a used rule that is gone", "the rule 'pay'", lambda t: t.replace('{"pay": {"approval"', '{"pay2": {"approval"').replace('"rule": "pay"', '"rule": "pay2"'))):
            refused(name, words, change)
        put(setup, text.replace('RULES = {', 'RULES = {"pay2": {"approval": True, "approvers": ["person:ana"], "keys": {"person:ana": "%s"}}, ' % new).replace('"rule": "pay"', '"rule": "pay2"'))
        rc, said = out_of(BROKER, program, "check", setup)
        ok("the new key in a new rule, with the old rule kept, passes the check", rc == 0 and "nothing unsafe" in said, said)
        rc, said = out_of(BROKER, "-c", f"""if True:
            import sys, json, tempfile; sys.path.insert(0, {code + '/broker'!r}); import broker
            s = broker.load_setup({setup!r}); s.LOG, s.LIMIT = tempfile.mkdtemp(dir={state!r}) + "/log.json", 6
            s.RULES["was"], s.TOOLS["was"] = dict(s.RULES["free"]), dict(s.TOOLS["rate"], rule="was")
            def call(tool, key): return broker.Broker(s).handle({AGENT}, json.dumps(dict(op="call", tool=tool, args={{}}, key=key)).encode())["status"]
            call("was", "a"), [call("rate", str(i)) for i in range(5)]
            del s.RULES["was"], s.TOOLS["was"]
            files, told = len(broker.keeper.parts(s.LOG)), broker.problems(s)
            try: ended = call("rate", "b")
            except broker.box.ToolboxError as err: ended = str(err)
            print(files > 1, len(told), "the rule 'was'" in told[0], "log.json." in told[0], "nothing was run: unknown rule" in ended)""")
        ok("a rule that is gone and that only an older file of the log used stops every call, and check says so first", rc == 0 and said.strip() == "True 1 True True True", said)
        put(setup, text)
        rc, said = agent(AGENT, 'b.call("leak", {}, key="leak-1")["reason"]')
        ok("an error that holds the password comes without it", "[hidden]" in said and TOKEN not in said, said)
        for name, tool, words in (("calls sys.exit has failed", "leave", ("'failed'", "SystemExit: could not log in with [hidden]")),
                                  ("ends with exit code 0, as a command that went well does, is done", "quit", ("'done'", "exit code 0"))):
            p = as_user(AGENT, "-c", f"import sys; sys.path.insert(0, {code + '/broker'!r}); import agent; print(agent.Broker({sock!r}).call({tool!r}, {{}}, key='exit-1-{tool}'))", stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            try:
                said = p.communicate(timeout=5)[0]
            except subprocess.TimeoutExpired:
                p.kill()
                said = "no answer in 5 seconds" + p.communicate()[0]
            ok(f"a tool that {name}, and the agent is told so at once", all(w in said for w in words), said)
        rc, said = agent(AGENT, 'b.call("loop", {}, key="loop-1")')
        ok("a tool that did its work and gave back something odd is done, not failed", '"status": "done"' in said and "result_not_recorded" in said, said)
        rc, said = out_of(ANA, program, "deny", sock, others["id"][:12], "--key", keyfile)
        ok("ana says no to the other agent", rc == 0 and "now denied" in said, said)

        # killed in the middle of a payment
        rc, said = agent(AGENT, 'b.call("pay", {"to": "slow", "euros": 3, "slow": True}, key="invoice-2")')
        slow = json.loads(said)["id"]
        rc, said = out_of(ANA, program, "approve", sock, slow[:12], "--key", keyfile, "--yes")
        paying = as_user(AGENT, "-c", f"import sys; sys.path.insert(0, {code + '/broker'!r}); import agent; agent.Broker({sock!r}).call('pay', {{'to': 'slow', 'euros': 3, 'slow': True}}, key='invoice-2')", stderr=subprocess.PIPE)
        for _ in range(100):
            time.sleep(0.1)
            if '"kind": "start"' in open(log).read().split(slow)[-2][-400:] or '"start"' in open(log).read()[-900:]:
                break
        rc, said = out_of(ANA, "-c", person(f"broker.ask(sock, op='resolve', id={slow[:12]!r}, failed='no such payment')"))
        ok("a call that runs now is not resolved, by the start of its id either", rc != 0 and "running now" in said, said[-300:])
        rc, said = out_of(ANA, program, "resolve", sock, "", "--failed", "no such payment")
        ok("resolve wants the start of an id, not an empty one", rc == 1 and "at least 6 characters" in said, said)
        broker.kill()
        broker.wait()
        ok("the agent is told that the broker went away", "went away" in paying.communicate()[1])
        # and stopped, as a service is stopped, while it wrote: the lock of the log is left behind
        out_of(BROKER, "-c", f"import sys, os; sys.path.insert(0, {code + '/broker'!r}); import broker; broker.keeper._take({log + '.lock'!r}); os._exit(0)")
        ok("a lock is left behind", os.path.exists(log + ".lock"))
        start()
        rc, said = agent(AGENT, 'b.call("rate", {}, key="after-a-stop")["status"]')
        ok("a broker that was stopped while it wrote goes on after a restart", "done" in said, said)
        rc, said = agent(AGENT, 'b.call("pay", {"to": "slow", "euros": 3, "slow": True}, key="invoice-2")["status"]')
        ok("after a restart the payment is not made again by itself", "started" in said and len(Bank.paid) == 1, (said, Bank.paid))
        rc, said = out_of(ANA, program, "resolve", sock, slow[:12], "--failed", "the bank has no such payment")
        ok("ana looks at the bank and says how it ended", rc == 0 and "now failed" in said, said)

        # four signed payments in one broker: each signature is checked once, however often the log is read
        rc, said = out_of(BROKER, "-c", f"""if True:
            import sys, os, json, tempfile; sys.path.insert(0, {code + '/broker'!r}); import broker
            s = broker.load_setup({setup!r}); s.LOG = tempfile.mkdtemp(dir={state!r}) + "/log.json"
            s.TOOLS["pay"]["fn"], secret = lambda args: "paid", "11" * 32
            s.RULES["pay"]["keys"] = {{"person:ana": broker.signature.public_key(secret)}}
            b, real, n = broker.Broker(s), broker.signature._same, [0]
            def counted(*a): n[0] += 1; return real(*a)
            broker.signature._same = counted
            def pay(i): return b.handle({AGENT}, json.dumps(dict(op="call", tool="pay", args={{}}, key=str(i))).encode())
            for i in range(4):
                rid, when = pay(i)["id"], broker.keeper.now(())
                sig = broker.signature.sign(broker.gate.approval_message("approval", rid, "person:ana", when, "2099-01-01T00:00:00Z"), secret)
                b.handle({ANA}, json.dumps(dict(op="answer", kind="approve", id=rid, when=when, until="2099-01-01T00:00:00Z", sig=sig)).encode())
                assert pay(i)["status"] == "done"
            print("checks", n[0])""")
        ok("four signed payments need four checks of a signature, not one for each look at the log", "checks 4\n" in said, said)

        # a yes with an end, a yes that is taken back, and two people: one process with a clock of its own
        rc, said = out_of(BROKER, "-c", f"""if True:
            import sys, json, tempfile; sys.path.insert(0, {code + '/broker'!r}); import broker
            s = broker.load_setup({setup!r}); s.LOG = tempfile.mkdtemp(dir={state!r}) + "/log.json"; s.STARTED = s.LOG + ".started"
            keys, paid, clock = {{"person:ana": "11" * 32, "person:ben": "22" * 32}}, [], [0]
            s.PEOPLE[7] = "person:ben"
            s.RULES["pay"]["keys"] = {{who: broker.signature.public_key(k) for who, k in keys.items()}}
            s.RULES["both"] = dict(s.RULES["pay"], approvers=sorted(keys), needs=2)
            s.TOOLS["pay"]["fn"] = lambda args: paid.append(args["k"]) or "paid"
            s.TOOLS["big"] = dict(fn=s.TOOLS["pay"]["fn"], rule="both")
            at = lambda minute: f"2030-01-01T{{minute // 60:02d}}:{{minute % 60:02d}}:00Z"
            broker.keeper.now = lambda log, t=None: max(at(clock[0]), log[-1]["entry"]["when"] if log else "")
            b = broker.Broker(s)
            def call(key, tool="pay"): return b.handle({AGENT}, json.dumps(dict(op="call", tool=tool, args={{"k": key}}, key=key)).encode())
            def answer(key, kind="approve", minutes=60, uid={ANA}):
                who, rid, when, until = s.PEOPLE[uid], b.boxes["agent:payer"].story(key)["id"], at(clock[0]), at(clock[0] + minutes) if minutes else None
                sig = broker.signature.sign(broker.gate.approval_message("approval" if kind == "approve" else "denial", rid, who, when, until), keys[who])
                try: return b.handle(uid, json.dumps(dict(op="answer", kind=kind, id=rid, when=when, sig=sig, until=until)).encode())
                except (broker.Refused, broker.keeper.KeeperError) as err: return str(err)
            def no(key): return answer(key, "deny", 0)
            def row(key): return next((broker.show(q) for q in b.handle({ANA}, b'{{"op": "pending"}}') if q["entry"]["detail"]["data"]["key"] == key), "").split("yes    ")[1:]
            call("a"); said = [answer("a")]; clock[0] = 60; said.append(call("a")["status"]); print("[1]", said, paid)
            call("b"); said = [answer("b")]; clock[0] += 61; said += [b.boxes["agent:payer"].story("b")["status"], call("b")["status"], list(paid), answer("b"), call("b")["status"]]; print("[2]", said, paid)
            call("c"); said = [answer("c"), no("c"), call("c")["status"]]; print("[3]", said, paid)
            print("[4]", no("a")); call("d"); print("[5]", answer("d", minutes=0)[:33], call("d")["status"])
            call("e", "big"); said = [answer("e"), row("e")]; clock[0] += 30; said += [answer("e", uid=7), row("e")]; print("[6]", said)
            clock[0] += 31; print("[7]", row("e"), call("e", "big")["status"], answer("e", uid=7), answer("e"), call("e", "big")["status"], paid)
            call("f"); rid = b.boxes["agent:payer"].story("f")["id"]; b.told = {{rid: []}}; b.asked.clear(); call("f"); said = [b.asked.is_set(), answer("f")]; clock[0] += 61
            print("[8]", said, call("f")["status"], b.asked.is_set())
            print("[9]", broker.keeper.audit(s.LOG, s.RULES)["ok"])""")
        for n, name, want in ((1, "a yes is good up to the time it says", "['allowed', 'done'] ['a']"),
                              (2, "a minute later it is not: nothing runs, the call waits again, and a new yes from the same person counts", "['allowed', 'waiting', 'waiting', ['a'], 'allowed', 'done'] ['a', 'b']"),
                              (3, "a no after a yes takes it back, and nothing runs", "['allowed', 'denied', 'denied'] ['a', 'b']"),
                              (4, "a no after the call ran is told so in words", "that request is done: it began before your no, so a no stops nothing"),
                              (5, "a yes without an end is not taken", "a yes says until when it is good, waiting"),
                              (6, "a request that needs two shows who has said yes", "['waiting', ['1 of 2: person:ana until 2030-01-01T03:01:00Z'], 'allowed', ['2 of 2: person:ana until 2030-01-01T03:01:00Z, person:ben until 2030-01-01T03:31:00Z']]"),
                              (7, "when one of the two runs out it waits, only the other counts, and that other may not say yes twice",
                               "['1 of 2: person:ben until 2030-01-01T03:31:00Z'] waiting gate: already approved by this person allowed done ['a', 'b', 'e']"),
                              (8, "a request whose yes ran out is told of again", "[False, 'allowed'] waiting True"),
                              (9, "an audit of that log finds nothing wrong", "True")):
            got = next((line for line in said.splitlines() if line.startswith(f"[{n}] ")), said[-600:])
            ok("a yes: " + name, got == f"[{n}] {want}", got)

        # the system is short of files, and then of threads, for a moment: the broker goes on
        rc, said = out_of(BROKER, "-c", f"""if True:
            import sys, os, errno, tempfile, threading; sys.path.insert(0, {code + '/broker'!r}); import broker
            broker.login_of = lambda conn: None  # the agent here is the broker's own user, in the login of whoever runs this
            s, where = broker.load_setup({setup!r}), tempfile.mkdtemp(dir={state!r})
            s.LOG, s.SOCKET, s.AGENTS = where + "/log.json", where + "/s", {{os.getuid(): "agent:x"}}
            accept, begin, files, threads = broker.socket.socket.accept, threading.Thread.start, [1, 1, 1], []
            def short_of_files(self):
                if files: files.pop(); raise OSError(errno.EMFILE, "Too many open files")
                return accept(self)
            def short_of_threads(self):
                if threads: threads.pop(); raise RuntimeError("can't start new thread")
                begin(self)
            heard = threading.Event()
            server = threading.Thread(target=broker.Broker(s).serve, args=(heard.set,), daemon=True)
            server.start(); heard.wait(10)
            broker.socket.socket.accept, threading.Thread.start = short_of_files, short_of_threads
            call = lambda key: broker.ask(s.SOCKET, op="call", tool="rate", args={{}}, key=key)["status"]
            print("one", call("a"), len(files)); files += [1, 1]; print("two", call("b")); print("three", call("c"), len(files)); threads.append(1)
            try: print("four", call("d"))
            except (broker.Refused, OSError) as err: print("four", type(err).__name__, err)
            print("five", call("d"), server.is_alive())""")
        ok("short of files for a moment, the broker hears the caller a little later", "one done" in said and "two done" in said and "three done 0" in said, said)
        ok("short of threads, it sends one caller away and goes on", "four done" not in said and "four" in said and "five done True" in said, said)

        # an older copy of the log is put back: the call that ran after it was made does not run again
        again, own, paid = state + "/again", top + "/own", len(Bank.paid)
        for folder in (again, own):
            os.mkdir(folder, 0o700)
            os.chown(folder, BROKER, BROKER)
        setup2, sock2, log2, record = state + "/setup2.py", run + "/again.sock", again + "/log.json", own + "/started.txt"
        put(setup2, text.replace(repr(sock), repr(sock2)).replace(repr(log), repr(log2)) + f"\nSTARTED = {record!r}\n")

        def keep(name):
            shutil.copytree(again, top + "/" + name)

        def put_back(name):
            shutil.rmtree(again)
            shutil.copytree(top + "/" + name, again)
            subprocess.run(["chown", "-R", f"{BROKER}:{BROKER}", again], check=True)

        def serve2():
            p = as_user(BROKER, program, "serve", setup2, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            running.append(p)
            return p, p.stdout.readline()

        def stop(p):
            p.kill()
            p.wait()

        def pay2(key="invoice-7"):
            return out_of(AGENT, "-c", f"import sys; sys.path.insert(0, {code + '/broker'!r}); import agent; print(agent.Broker({sock2!r}).call('pay', {{'to': 'acme', 'euros': 7}}, key={key!r})['status'])")[1]
        second, line = serve2()
        out_of(AGENT, "-c", f"import sys; sys.path.insert(0, {code + '/broker'!r}); import agent; agent.Broker({sock2!r}).call('rate', {{}}, key='r1')")
        pay2()
        said = out_of(ANA, program, "pending", sock2)[1]
        out_of(ANA, program, "approve", sock2, said.split()[0], "--key", keyfile, "--yes")
        keep("older")  # with ana's yes in it, and without the payment
        said = pay2()
        ok("a payment with a yes is made", "done" in said and len(Bank.paid) == paid + 1, (line, said))
        keep("newest")
        put_back("older")
        said = pay2()
        ok("an older copy of the log put back under a broker that runs: the payment is not made again", "older" in said and len(Bank.paid) == paid + 1, said)
        put_back("newest")
        said = pay2()
        ok("with the newest log back it goes on, without a restart", "done" in said and len(Bank.paid) == paid + 1, said)
        stop(second)
        put_back("older")
        rc, said = out_of(BROKER, program, "check", setup2)
        ok("check says that the log is older, and which call it does not have", rc == 1 and "older" in said and "invoice-7" in said and "'r1'" not in said, said)
        second, line = serve2()
        said = pay2()
        ok("a broker does not start on an older copy of its log, and nothing is paid twice", "UNSAFE" in line and len(Bank.paid) == paid + 1, (line, said))
        stop(second)
        shutil.rmtree(again)
        os.mkdir(again, 0o700)
        os.chown(again, BROKER, BROKER)
        rc, said = out_of(BROKER, program, "check", setup2)
        ok("a log that is gone is not begun anew", rc == 1 and "invoice-7" in said and "'r1'" in said, said)
        put_back("newest")
        if os.path.exists(record):
            os.rename(record, record + ".away")
        rc, said = out_of(BROKER, program, "check", setup2)
        ok("a log that has calls, and no record of them, is not taken as the newest", rc == 1 and "accept-log" in said, said)
        if os.path.exists(record + ".away"):
            os.rename(record + ".away", record)
            with open(record, "ab") as fh:
                fh.write(b'{"head": "12')  # the machine stopped while the line was written: its tool had not begun
        second, line = serve2()
        said = pay2("invoice-8")
        ok("a last line cut short by a crash is no reason to stop", "listening" in line and "waiting" in said, (line, said))
        rc, said = out_of(BROKER, program, "accept-log", setup2)
        ok("a log is not accepted under a broker that runs", rc == 1 and "stop" in said, said)
        stop(second)
        # the newest log is lost for good: a person says so, and what ran is still not run again
        put_back("older")
        rc, said = out_of(BROKER, program, "accept-log", setup2)
        ok("a person accepts the older log, and is told what ran after it", rc == 0 and "invoice-7" in said, said)
        second, line = serve2()
        said = pay2()
        ok("the broker then starts, and the call that ran is still not made again", "listening" in line and "ran before" in said and len(Bank.paid) == paid + 1, (line, said))
        said = out_of(AGENT, "-c", f"import sys; sys.path.insert(0, {code + '/broker'!r}); import agent; print(agent.Broker({sock2!r}).call('rate', {{}}, key='r2')['status'])")[1]
        ok("other calls go on", "done" in said, said)
        stop(second)
        second, line = serve2()
        said = pay2()
        ok("and so it is after another start", "listening" in line and "ran before" in said and len(Bank.paid) == paid + 1, (line, said))
        stop(second)
        with open(record, "r+b") as fh:
            fh.write(b"xx")
        rc, said = out_of(BROKER, program, "check", setup2)
        ok("a record that was damaged is not read past", rc == 1 and "line 1" in said, said)
        os.chmod(own, 0o755)
        rc, said = out_of(BROKER, program, "check", setup2)
        ok("not served: a record in a folder others may read", rc == 1 and "others may read the folder of the broker's own record" in said, said)
        put(setup2, open(setup2).read().replace(repr(record), repr(log2)))
        rc, said = out_of(BROKER, program, "check", setup2)
        ok("not served: the log as its own record", rc == 1 and "the log itself" in said, said)
        rc, said = out_of(BROKER, "-c", f"""if True:
            import sys, os, json, shutil, tempfile, threading; sys.path.insert(0, {code + '/broker'!r}); import broker
            s, where = broker.load_setup({setup!r}), tempfile.mkdtemp(dir={state!r})
            s.LOG, s.STARTED, s.LIMIT, ran = where + "/a/log.json", where + "/started.txt", 6, []
            os.umask(0o077); os.mkdir(where + "/a")
            s.TOOLS["rate"]["fn"] = lambda args: ran.append(args) or 7
            b = broker.Broker(s)
            call = lambda key: b.handle({AGENT}, json.dumps(dict(op="call", tool="rate", args={{}}, key=key)).encode())["status"]
            def back(name):
                shutil.rmtree(where + "/a"); shutil.copytree(where + "/" + name, where + "/a")
            for i in range(9):
                shutil.copytree(where + "/a", where + f"/{{i}}")
                call(str(i))
            shutil.copytree(where + "/a", where + "/9")
            said = []
            for i in range(10):
                back(str(i)); said.append(bool(broker.problems(s)))
            print("files", len(broker.keeper.parts(s.LOG)), "refused", said)
            back("9"); note = b.note
            def swapped():
                back("8"); note()
            b.note = swapped
            try: call("late")
            except broker.Refused as err: print("swapped", len(ran), err)
            back("9"); b.note, lock = note, broker.fcntl.flock
            def full(*a): raise OSError(28, "No space left on device")
            broker.fcntl.flock = full
            print("full", call("no-room"), len(ran))
            broker.fcntl.flock = lock
            together = [threading.Thread(target=call, args=(f"t{{i}}",)) for i in range(8)]
            [t.start() for t in together], [t.join() for t in together]
            rows = broker.read_started(s.STARTED)
            print("together", len(ran), len(rows), broker.problems(s))""")
        ok("a log in several files: every older copy is refused, the newest is not", "refused [" + "True, " * 9 + "False]" in said and "files 1 " not in said, said)
        ok("a log put back between the start and the tool: the tool does not run", "swapped 9 the log is older" in said, said)
        ok("no room for the broker's own record: the tool does not run, and the call has failed", "full failed 9" in said, said)
        ok("eight calls at once are all in the record", "together 17 18 []" in said, said)
        # what a second reader of the same day found in the first version of that record
        rc, said = out_of(BROKER, "-c", f"""if True:
            import sys, os, contextlib, json, shutil, signal, tempfile, threading, time; sys.path.insert(0, {code + '/broker'!r}); import broker
            os.umask(0o077)
            def fresh(limit=1000):
                s, where, ran = broker.load_setup({setup!r}), tempfile.mkdtemp(dir={state!r}), []
                s.hooks = []
                os.mkdir(where + "/a")
                s.LOG, s.STARTED, s.LIMIT = where + "/a/log.json", where + "/started.txt", limit
                s.TOOLS["rate"] = dict(s.TOOLS["rate"], fn=lambda args: (ran.append(args["k"]), [h() for h in s.hooks], 7)[-1])
                return s, where, ran, broker.Broker(s)
            def call(b, key, tool="rate"):
                try: return b.handle({AGENT}, json.dumps(dict(op="call", tool=tool, args=dict(k=key), key=key)).encode())["status"]
                except BaseException as err: return str(err)
            keep = lambda where, name: shutil.copytree(where + "/a", where + "/" + name)
            def back(where, name): shutil.rmtree(where + "/a"); shutil.copytree(where + "/" + name, where + "/a")

            s, where, ran, b = fresh(); call(b, "a"); keep(where, "now"); note = b.note
            def swapped(): back(where, "now"); note()
            b.note = swapped; first = call(b, "K"); b.note = note
            print("[1]", "did not run" in first, broker.problems(s), call(b, "K"), call(b, "K"), ran)

            s, where, ran, b = fresh(); call(b, "a"); keep(where, "older"); call(b, "K"); back(where, "older"); os.unlink(s.STARTED)
            before, add = bool(broker.problems(s)), broker.add_line
            def full(*a, **k): raise OSError(28, "No space left on device")
            broker.add_line = full
            try: broker.accept_log(s)
            except OSError: pass
            broker.add_line = add
            print("[2]", before, bool(broker.problems(s))); open(s.STARTED, "w").close(); print("[2b]", bool(broker.problems(s)))

            s, where, ran, b = fresh(); call(b, "a"); keep(where, "older"); call(b, "K"); os.unlink(s.STARTED)
            broker.accept_log(s); back(where, "older"); said = broker.problems(s)[0]; lost = broker.accept_log(s)[1]
            print("[3]", "'K'" in said, [c[1] for c in lost], "ran before" in call(broker.Broker(s), "K"), ran)

            s, where, ran, b = fresh(6); call(b, "a"); keep(where, "older"); [call(b, str(i)) for i in range(5)]
            shutil.copytree(where + "/older", where + "/a", dirs_exist_ok=True)
            print("[4]", ["Let it take that place" in broker.problems(s, accepting=how)[0] for how in (False, True)])
            newest = max((n for n in os.listdir(where + "/a") if n[9:].isdigit()), key=lambda n: int(n[9:]))
            os.replace(where + "/a/" + newest, s.LOG); print("[4b]", broker.problems(s, accepting=True))

            s, where, ran, b = fresh(); call(b, "a"); reads = [broker.read_started, broker.keeper.load]; once = []
            def then_a_call(read):
                def reading(*a, **k):
                    got = read(*a, **k)
                    if not once: once.append(1); call(b, "meanwhile")
                    return got
                return reading
            broker.read_started, broker.keeper.load = map(then_a_call, reads); said = broker.older(s)
            broker.read_started, broker.keeper.load = reads
            print("[6]", repr(said), ran)

            s, where, ran, b = fresh(); call(b, "a"); kids = []
            def forks():
                kids.append(os.fork())
                if not kids[0]: time.sleep(30); os._exit(0)
            with broker.locked(s.STARTED): forks()
            signal.alarm(20); at = time.monotonic(); said = call(b, "b"); signal.alarm(0); os.kill(kids[0], 9)
            print("[7]", said, time.monotonic() - at < 5)

            s, where, ran, b = fresh(); call(b, "a"); write = broker.keeper._write
            def full_disk(*a, **k): broker.keeper._write = full; raise OSError(28, "No space left on device")
            def full(*a, **k): raise broker.keeper.KeeperError("keeper: cannot save: No space left on device")
            broker.add_line = full_disk
            try: said = call(b, "K")
            except Exception as err: said = str(err)
            broker.add_line, broker.keeper._write = add, write
            print("[9]", "the tool did not run" in said and "the effect ran" not in said, ran)

            s, where, ran, b = fresh(); call(b, "a"); keep(where, "older"); call(b, "K"); back(where, "older")
            b.here.call, b.here.unwritten = ("agent:payer", "K", "rate"), False  # a second ask that had passed every look at the log before the copy came back
            try: said = b.boxes["agent:payer"].call("rate", dict(k="K"), "K")["status"]
            except BaseException as err: said = type(err).__name__
            print("[10]", said, ran)

            s, where, ran, b = fresh(); call(b, "a"); keep(where, "older"); call(b, "K"); s2, where2, ran2, b2 = fresh()
            shutil.rmtree(where2 + "/a"); shutil.copytree(where + "/older", where2 + "/a"); said = " ".join(broker.problems(s2))
            print("[11]", "does not have calls that ran" in said and "accept-log" in said)

            s, where, ran, b = fresh(); os.chdir(where + "/a"); s.LOG = "log.json"
            print("[12]", broker.problems(s), call(broker.Broker(s), "a"), broker.problems(s))
            shutil.copy("log.json", "log.json.20261224"); call(b, "b"); signal.alarm(20)
            print("[13]", broker.problems(s), sorted(b.copy("person:ana", {{}})["files"])); signal.alarm(0)

            s, where, ran, b = fresh(4); [call(b, str(i)) for i in range(5)]; got = b.copy("person:ana", {{}})["files"]; parts = len(broker.keeper.parts(s.LOG))
            print("[14]", parts > 2, sorted(got) == ["log.json"] + [f"log.json.{{n}}" for n in range(1, parts)])

            s, where, ran, b = fresh(); call(b, "a"); b.boxes["agent:payer"].ask("rate", dict(k="K"), "K"); keep(where, "asked")
            s.hooks.append(lambda: back(where, "asked")); call(b, "K"); s.hooks.clear(); os.unlink(s.STARTED)  # its end is in the copy, and not its start
            said = bool(broker.problems(s)); broker.accept_log(s)
            print("[15]", said, broker.problems(s), call(broker.Broker(s), "K"), ran)

            s, where, ran, b = fresh(4); [call(b, str(i)) for i in range(5)]; os.rename(s.LOG + ".1", where + "/kept")
            print("[16]", "log.json.1 is missing" in broker.problems(s)[0], "put the right one back" in broker.problems(s, accepting=True)[0], call(b, "b") == "done"); os.rename(where + "/kept", s.LOG + ".1")
            os.unlink(s.STARTED); print("[16b]", bool(broker.problems(s)), len(broker.accept_log(s)[1]), len(broker.noted_calls(broker.read_started(s.STARTED))), broker.problems(s))

            s, where, ran, b = fresh(); secret = "11" * 32; s.RULES["pay"]["keys"] = {{"person:ana": broker.signature.public_key(secret)}}
            s.TOOLS["again"] = dict(fn=lambda args: ran.append(args["k"]) or 7, rule="pay", repeatable=True); b = broker.Broker(s)
            def yes(b, kind="approve", word="approval"):
                rid, when, until = b.boxes["agent:payer"].story("R")["id"], broker.keeper.now(()), ("2099-01-01T00:00:00Z",) if kind == "approve" else ()
                b.handle({ANA}, json.dumps(dict(op="answer", kind=kind, id=rid, when=when, until=(*until, None)[0], sig=broker.signature.sign(broker.gate.approval_message(word, rid, "person:ana", when, *until), secret))).encode())
            call(b, "R", "again"); yes(b); note = b.note
            def killed(): note(); raise broker.DoesNotRun("the broker was killed here")
            b.note = killed; call(b, "R", "again"); b = broker.Broker(s); said = [call(b, "R", "again")]; yes(b)
            print("[17]", said, call(b, "R", "again"), ran)

            s, where, ran, b = fresh(); s.TOOLS["rate"]["attempts"] = 3; b = broker.Broker(s); sync, bad = os.fsync, [1]
            def once_bad(fd):
                if bad and sys._getframe(1).f_code.co_name == "add_line": bad.pop(); raise OSError(5, "Input/output error")
                sync(fd)
            os.fsync = once_bad; said = call(b, "K"); os.fsync = sync
            print("[18]", said, ran, bad)

            s, where, ran, b = fresh(); call(b, "a"); s2, where2, ran2, b2 = fresh(); call(b2, "x")
            for n in (1, 2, 3): shutil.copy(s2.LOG, s.LOG + f".{{n}}")
            print("[19]", "move away log.json.1, log.json.2, log.json.3" in broker.problems(s)[0])

            def bad_end(): raise OSError("the bank did not answer")
            s, where, ran, b = fresh(); s.hooks.append(bad_end); call(b, "a"); s2, where2, ran2, b2 = fresh(); shutil.copy(s.LOG, s2.LOG)
            print("[20]", bool(broker.problems(s2)), broker.problems(s))

            s, where, ran, b = fresh(); add = broker.add_line; broker.add_line = full; said = call(b, "K"); broker.add_line = add
            print("[21]", said, broker.problems(s), ran)

            s, where, ran, b = fresh(); call(b, "a"); s.TOOLS["price"] = s.TOOLS.pop("rate")
            print("[22]", call(broker.Broker(s), "a"))

            s, where, ran, b = fresh(); call(b, "a"); keep(where, "older"); second, sync = [], os.fsync
            def bad_disk(fd):
                if second or sys._getframe(1).f_code.co_name != "add_line": return sync(fd)
                second.append(None); t = threading.Thread(target=lambda: second.append(broker.Broker(s))); second[0] = t; t.start(); t.join(1)
                raise OSError(5, "Input/output error")
            os.fsync = bad_disk; said = [call(b, "X")]; os.fsync = sync; second[0].join(20)  # a second broker starts while the line of X is being saved, and cut off again
            said.append(call(b, "K")); back(where, "older"); broker.accept_log(s); call(second[1], "K"); call(second[1], "c")
            print("[23]", said, ran)

            s, where, ran, b = fresh(4); [call(b, str(i)) for i in range(5)]; n = len(broker.keeper.parts(s.LOG)) - 1; os.rename(s.LOG + ".1", where + "/kept"); os.unlink(s.LOG)
            print("[25]", n > 2, f"log.json.{{n}} is newer than log.json: let it take that place" in broker.problems(s, accepting=True)[0])

            s, where, ran, b = fresh(); s.TOOLS["rate"]["attempts"] = 3; b = broker.Broker(s); lock = broker.locked
            class Stuck:
                def __init__(self, fh): self.fh = fh
                def truncate(self, *at):
                    if at: raise OSError(5, "Input/output error")
                    return self.fh.truncate()
                def __getattr__(self, name): return getattr(self.fh, name)
            @contextlib.contextmanager
            def stuck(*a, **k):
                with lock(*a, **k) as fh: yield Stuck(fh)
            def no_sync(fd):
                if sys._getframe(1).f_code.co_name == "add_line": raise OSError(5, "Input/output error")
                sync(fd)
            os.fsync, broker.locked = no_sync, stuck; said = call(b, "K"); os.fsync, broker.locked = sync, lock
            print("[26]", "it did not run the tool" in said, ran, b.boxes["agent:payer"].story("K")["status"])

            def meanwhile(does, wait=1):  # another process, for as long as it is not held up
                t = threading.Thread(target=does); t.start(); t.join(wait); return t
            s, where, ran, b = fresh(); call(b, "a"); keep(where, "older"); call(b, "K"); os.unlink(s.STARTED); got = []  # a log that has no record yet
            def starts():
                got.append(broker.problems(s))
                try: got.append(broker.Broker(s))
                except broker.Refused as err: got.append("refused")
            def slow_and_bad(fd):
                if sys._getframe(1).f_code.co_name != "add_line": return sync(fd)
                os.fsync = sync; got.append(meanwhile(starts)); raise OSError(5, "Input/output error")
            os.fsync = slow_and_bad
            try: said = broker.accept_log(s)
            except OSError: said = "failed"
            os.fsync = sync; next(t for t in got if isinstance(t, threading.Thread)).join(20)
            if got[-1] != "refused": back(where, "older"); call(got[-1], "K")
            print("[27]", said, "refused" in got, bool(broker.problems(s)), ran)

            s, where, ran, b = fresh(); call(b, "a"); keep(where, "older"); now, got = broker.keeper.now, []
            def late(*of):
                if sys._getframe(1).f_code.co_name == "accept_log": got.append(meanwhile(lambda: call(b, "K")))
                return now(*of)
            broker.keeper.now = late; broker.accept_log(s); broker.keeper.now = now; got[0].join(20); back(where, "older")
            print("[28]", ran, "key 'K'" in " ".join(broker.problems(s)))

            s, where, ran, b = fresh(); os.unlink(s.STARTED); keep(where, "empty"); reads, got = broker.read_started, []
            def other(): a = broker.Broker(s); call(a, "K"); back(where, "empty")
            def first(path):
                rows = reads(path)
                if sys._getframe(1).f_code.co_name == "__init__" and not got: got.append(None); got[0] = meanwhile(other)
                return rows
            broker.read_started = first; broker.Broker(s); broker.read_started = reads; got[0].join(20)
            print("[29]", ran, "key 'K'" in " ".join(broker.problems(s)))

            s, where, ran, b = fresh(); s.TOOLS["rate"]["attempts"] = 3; b = broker.Broker(s); bad = [1]
            @contextlib.contextmanager
            def no_handle(path, new=False):
                with lock(path, new) as fh:
                    if bad: bad.pop(); broker.add_line(fh, dict(head=broker.last_line(fh)[0], when="", who="agent:payer", key="K", tool="rate")); raise OSError(24, "Too many open files")
                    yield fh
            broker.locked = no_handle; said = call(b, "K"); broker.locked = lock  # the other ask with this key ran, and then a copy was put back
            print("[30]", "this call began before" in said, ran)

            s, where, ran, b = fresh(); broker.MAX_WAIT, most = 0.2, broker.MAX_WAIT
            with broker.locked(s.STARTED):
                try: broker.Broker(s)
                except broker.Refused as err: print("[31]", "another broker has held" in str(err))
            broker.MAX_WAIT = most

            s, where, ran, b = fresh(); call(b, "a"); note, got = b.note, []
            def accepted():
                try: broker.accept_log(s)
                except broker.Refused as err: got.append("stop every broker" in str(err) and "key 'K' of agent:payer" in str(err))
                note()
            b.note = accepted; said = call(b, "K"); b.note = note  # accept-log of another broker's setup, between the start of K in the log and its line
            print("[32]", got, said, ran, broker.problems(s), broker.accept_log(s)[1])

            s, where, ran, b = fresh(4); [call(b, str(i)) for i in range(9)]; older_file, reads = broker.keeper._older_file, []
            def counted(*of): reads.append(of[1]); return older_file(*of)
            broker.keeper._older_file = counted; said = [broker.older(s)]; few = len(reads)
            rows = open(s.STARTED).read().splitlines(True); open(s.STARTED, "w").writelines(r for r in rows if '"key": "1"' not in r)
            said.append(broker.older(s)); broker.keeper._older_file = older_file; os.unlink(s.STARTED); broker.accept_log(s)
            named = {{tuple(c[1:3]) for c in broker.read_started(s.STARTED)[0]["had"]}} == {{(str(i), "rate") for i in range(9)}}
            print("[33]", len(broker.keeper.parts(s.LOG)) > 6, few <= 1, said[0], "are in the log (1): rate for agent:payer, key '1'" in said[1], named)

            s, where, ran, b = fresh(); call(b, "a"); looks, got = broker.keeper.pending, []
            def then_a_start(*of):
                rows = looks(*of)
                if sys._getframe(1).f_code.co_name == "accept_log": got.append(meanwhile(lambda: got.append(call(b, "K"))))
                return rows
            broker.keeper.pending = then_a_start; broker.accept_log(s); broker.keeper.pending = looks; next(t for t in got if isinstance(t, threading.Thread)).join(20)
            print("[34]", [x for x in got if isinstance(x, str)], ran, broker.problems(s))

            s, where, ran, b = fresh(); s.RULES["pay"]["keys"] = {{"person:ana": broker.signature.public_key(secret)}}
            s.TOOLS["pay"] = dict(fn=lambda args: ran.append(args["k"]) or 7, rule="pay"); b = broker.Broker(s)
            call(b, "R", "pay"); keep(where, "waits"); yes(b); call(b, "R", "pay"); back(where, "waits"); broker.accept_log(s); b = broker.Broker(s); call(b, "S", "pay")
            def told():
                try: return b.handle({AGENT}, json.dumps(dict(op="story", key="R")).encode())["status"]
                except broker.Refused as err: return str(err)
            rows, said = b.handle({ANA}, b'{{"op": "pending"}}'), [told()]; yes(b, "deny", "denial"); said += [told(), call(b, "R", "pay")]
            print("[35]", ["before an older log" in broker.show(q) for q in rows], ["ran before" in text for text in said], ran)

            s, where, ran, b = fresh(); s.RULES["pay"]["keys"] = {{"person:ana": broker.signature.public_key(secret)}}; most = [500]
            def fits(args):
                if args["euros"] > most[0]: raise ValueError(f"euros is at most {{most[0]}}")
                return True if args["euros"] else None
            s.TOOLS["pay"] = dict(fn=lambda args: ran.append(args["euros"]) or 7, fits=fits, rule="pay"); b = broker.Broker(s)
            def pay(euros):
                try: told = b.handle({AGENT}, json.dumps(dict(op="call", tool="pay", args=dict(euros=euros), key="R")).encode()); return told["reason"] or told["status"]
                except broker.Refused as err: return str(err)
            print("[36]", pay(501), pay(0), len(b.handle({ANA}, b'{{"op": "pending"}}')), pay(80))
            most[0] = 50; said = pay(80); yes(b)
            print("[37]", said, pay(80), ran)""")
        for n, name, want in ((1, "the last copy put back between a start and its tool: the tool does not run then, and once later", "True [] done done ['a', 'K']"),
                              (2, "accept-log that fails leaves the alarm on", "True True"), ("2b", "an empty record is no record", "True"),
                              (3, "a log accepted without a record: its calls are missed when an older one is put back", "True ['K'] True ['a', 'K']"),
                              (4, "newer files of the log beside an older one: neither served nor accepted", "[True, True]"), ("4b", "and the newest of them can take its place", "[]"),
                              (6, "check beside a broker that works meanwhile is no false alarm", "'' ['a', 'meanwhile']"),
                              (7, "a child that a tool left behind does not hold up the next call", "done True"),
                              (9, "when neither the record nor the log can be written, nobody is told that the tool ran", "True ['a']"),
                              (10, "a key in the broker's own record never begins again, whatever the log says", "DoesNotRun ['a', 'K']"),
                              (11, "a log with calls that ran, put beside a record that was begun without them, is not taken as the newest", "True"),
                              (12, "a log named without a folder", "[] done []"), (13, "a dated copy beside the log stops neither check nor copy", "[] ['log.json']"),
                              (14, "a copy has every file of a log that goes on in new files", "True True"),
                              (15, "accept-log on a log that has the end of a call and not its start: the broker starts, and says how it ended", "True [] done ['a', 'K']"),
                              (16, "an older file that was moved away stops every call, and check says so", "True True False"), ("16b", "accept-log knows the calls that ended in older files", "True 0 5 []"),
                              (17, "a repeatable call that was cut short asks for a new yes, and runs with it", "['waiting'] done ['R']"),
                              (18, "a line that did not reach the disk does not stay: the next try runs the tool, once", "done ['K'] []"),
                              (19, "all files in the way are named at once", "True"),
                              (20, "a log whose only call failed is not taken for a new one either", "True []"),
                              (21, "a call that failed because its line could not be written is no reason to stop later", "failed [] []"),
                              (22, "a call whose tool has another name now is told so", "toolbox: no tool 'rate'"),
                              (23, "a second broker that starts while a line is saved and cut off again misses no line after it: one run", "['failed', 'done'] ['a', 'K', 'c']"),
                              (25, "files of the log beside a lost one are not called files that are not of it", "True True"),
                              (26, "a line that can be neither saved nor cut off: the tool does not run, and that is what is said", "True [] started"),
                              (27, "a broker that starts while accept-log fails does not go by the line that is cut off again", "failed True True ['a', 'K']"),
                              (28, "a call that begins while accept-log works is missed when a copy from before it comes back", "['a', 'K'] True"),
                              (29, "and so is one that begins while another broker starts for the first time", "['K'] True"),
                              (30, "a call that another ask ran is not said to have not run", "True []"),
                              (31, "a start that waits too long for the record says for what", "True"),
                              (32, "accept-log refuses while a call runs: it says to stop every broker, and the call goes on", "[True] done ['a', 'K'] [] []"),
                              (33, "older files are read only for a call that the record lacks, and then name it", "True True  True True"),
                              (34, "a call that begins between the looks of accept-log at the log goes on", "['done'] ['a', 'K'] []"),
                              (35, "a payment made before an older log was accepted, which waits there: the person sees that it ran, and after their no the agent is not told that it was not done", "[True, False] [True, True, True] ['R']"),
                              (36, "args that do not fit are refused before a person is asked, and the key stays free", "euros is at most 500. Nothing was asked, and the key is free these args do not fit the tool. Nothing was asked, and the key is free 0 waiting"),
                              (37, "a call asked before fits was changed can still be looked up, and does not run past it", "waiting ValueError: euros is at most 50 []")):
            got = next((line for line in said.splitlines() if line.startswith(f"[{n}] ")), said[-400:])
            ok(name, got == f"[{n}] {want}", got)
        put(setup2, text.replace(repr(sock), repr(sock2)).replace(repr(log), repr(state + "/third.json")) + f"\nSTARTED = {own + '/of-root'!r}\n")
        os.chmod(own, 0o700)
        open(own + "/of-root", "w").close()
        os.chmod(own + "/of-root", 0o644)
        rc, said = out_of(BROKER, program, "check", setup2)
        ok("not served: a record the broker cannot write to", rc == 1 and "cannot write to its own record" in said, said)
        del Bank.paid[paid:]

        # an agent that speaks MCP
        talk = [{"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "0"}}},
                {"method": "notifications/initialized"}, {"id": 2, "method": "tools/list"},
                {"id": 3, "method": "tools/call", "params": {"name": "rate", "arguments": {"args": {}, "key": "rate-1"}}},
                {"id": 4, "method": "tools/call", "params": {"name": "pay", "arguments": {"args": {"to": "bob", "euros": 4}, "key": "invoice-3"}}},
                {"id": 5, "method": "tools/call", "params": {"name": "pay", "arguments": {"args": {"to": "bob", "euros": 4}}}}, {"id": 6, "method": "no/such"},
                {"id": 7, "method": "tools/call", "params": {"name": "pay", "arguments": {"to": "bob", "euros": 4, "key": "invoice-4"}}}]
        p = as_user(AGENT, code + "/broker/agent.py", "mcp", sock, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        said, err = p.communicate("".join(json.dumps(dict(jsonrpc="2.0", **m)) + "\n" for m in talk), timeout=60)
        got = {m["id"]: m for m in map(json.loads, said.splitlines())}
        ok("MCP: seven answers, none to the notification", sorted(got) == [1, 2, 3, 4, 5, 6, 7], said + err)
        ok("MCP: the tools are listed, and whose yes one needs", [t["name"] for t in got[2]["result"]["tools"]] == ["pay", "rate", "leak", "leave", "loop", "quit"] and "person:ana" in got[2]["result"]["tools"][0]["description"], got[2])
        ok("MCP: a free tool runs, and the agent reads that a new look needs a new key", all(w in got[3]["result"]["content"][0]["text"] for w in ("Result: 7.", "use a new key")), got[3])
        ok("MCP: a payment waits and says what to do", "waits for a person's yes" in got[4]["result"]["content"][0]["text"], got[4])
        rc, said = out_of(AGENT, "-c", f"""if True:
            import io, json, sys; sys.path.insert(0, {code + '/broker'!r}); import agent
            class Some:
                def tools(self): return [dict(name="t", about="", args={{}}, approvers=list(who), needs=n) for who, n in (("", 0), ("a", 1), ("ab", 1), ("ab", 2), ("abc", 2))]
            out = io.StringIO()
            agent.mcp(Some(), ['{{"id": 1, "method": "tools/list"}}'], out)
            print([t["description"] for t in json.loads(out.getvalue())["result"]["tools"]], [t["needs"] for t in agent.Broker({sock!r}).tools()][:2])""")
        ok("MCP: one of two reads otherwise than two of two", said.strip() == "['', 'Needs a yes from a first.', 'Needs a yes from a or b first.', 'Needs a yes from a and b first.', 'Needs 2 yeses first, from different ones of a, b, c.'] [1, 0]", said)
        odd = ['{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": [1]}', '{"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "rate", "arguments": [1]}}',
               '{"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": "rate"}', "[" * 200_000, '{"jsonrpc": "2.0", "id": 5, "method": "ping"}']
        p = as_user(AGENT, code + "/broker/agent.py", "mcp", sock, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        said, err = p.communicate("\n".join(odd) + "\n", timeout=60)
        answers = [(m["id"], m.get("error", {}).get("code")) for m in map(json.loads, said.splitlines())]
        ok("MCP: an odd message is answered with an error, and the next one is still heard", answers == [(1, -32602), (2, -32602), (3, -32602), (None, -32700), (5, None)], (answers, err[-300:]))
        rc, said = out_of(AGENT, "-c", f"""if True:
            import io, json, sys; sys.path.insert(0, {code + '/broker'!r}); import agent
            ask = [{{"id": 1, "method": "initialize", "params": {{"protocolVersion": v}}}} for v in ("2024-11-05", "2099-01-01", ["2025-06-18"])] + [{{"id": 1, "method": "tools/list"}}]
            out = io.StringIO()
            agent.mcp(agent.Broker("/nowhere/broker.sock"), [json.dumps(m) for m in ask], out)
            told = [json.loads(line) for line in out.getvalue().splitlines()]
            print([t["result"]["protocolVersion"] for t in told[:3]], told[3]["error"]["message"])
            import os, socket, tempfile, threading
            def dies():  # a broker that is killed before it has read the whole question
                conn = door.accept()[0]
                conn.recv(1)
                conn.close()
            with tempfile.TemporaryDirectory(dir="/tmp") as own, socket.socket(socket.AF_UNIX) as door:
                door.bind(own + "/dies")
                door.listen()
                threading.Thread(target=dies).start()
                try: agent.Broker(own + "/dies").tools()
                except agent.BrokerError as err: print(err)""")
        ok("MCP: a version it does not know is answered with one it does", said.startswith("['2024-11-05', '2025-11-25', '2025-11-25'] "), said)
        ok("a broker that is not there is named, and one that dies during a call is told apart from a no", said.split("] ")[-1] ==
           "no broker answers at /nowhere/broker.sock (No such file or directory), so nothing was asked\nthe broker went away before it answered: ask again with the same key\n", said)
        ok("MCP: args outside of args are refused, and nothing is asked", got[7]["result"]["isError"] and "goes into args" in got[7]["result"]["content"][0]["text"] and "invoice-4" not in out_of(ANA, program, "pending", sock)[1], got[7])
        ok("MCP: a call without a key is refused", got[5]["result"]["isError"] and "key" in got[5]["result"]["content"][0]["text"], got[5])

        # an agent that asks without end
        rc, said = out_of(OTHER, "-c", f"""if True:
            import sys; sys.path.insert(0, {code + '/broker'!r}); import agent
            b, said = agent.Broker({sock!r}), []
            for i in range(130):
                try:
                    if i == 0: rid = b.call("pay", {{}}, key="k0")["id"]
                    elif i < 55: b.call("pay", {{}}, key=f"k{{i}}")
                    elif i < 65: b.call("pay", {{}}, key=rid[:i - 49])  # a key that is the start of an id is a new key too
                    elif i == 65: again = b.call("pay", {{}}, key="k0")["status"]
                    else: b.tools()
                except agent.BrokerError as err: said.append(str(err))
            print(len(said), said[0], said[-1], again, sep="|")""")
        ok("fifty calls of an agent may wait, not more, and it gets 120 answers a minute", "50 of your requests wait" in said and "messages in a minute" in said, said)
        rows = json.loads(out_of(ANA, "-c", person("broker.ask(sock, op='pending')"))[1])
        ok("no key gets past the fifty, and a key it has used goes on", sum(q["entry"]["who"] == "agent:other" for q in rows) == 50 and said.strip().endswith("|waiting"), (len(rows), said))
        rc, said = agent(AGENT, "b.tools()")
        ok("which does not stop the first agent", rc == 0, said)

        # anyone can check
        rc, said = out_of(ANA, program, "copy", sock, top + "/ana/copy")
        ok("ana takes a copy of the log", rc == 0 and "head " in said, said)
        links = json.load(open(top + "/ana/copy/log.json"))
        head = said.split()[-1]
        checker = os.path.join(HERE, "..", "verify", "verify.sh")
        r = subprocess.run(["bash", checker, top + "/ana/copy/log.json", top + "/ana/copy/rules.json", "--head", head], capture_output=True, text=True)
        ok("the checkers in verify/ agree that it is good", r.returncode == 0, r.stdout[-400:] + r.stderr[-300:])
        records = links.get("log", links.get("rolled"))
        done = [x["entry"]["detail"] for x in records if x["entry"]["detail"].get("kind") == "done"]
        ok("every payment the bank saw is in the log as done", len(Bank.paid) == 1 == sum(d.get("result") == "paid" for d in done), (Bank.paid, done))
    finally:
        for p in running:
            p.kill()
            p.wait()
        bank.shutdown()
        shutil.rmtree(top, ignore_errors=True)
    print(f"\n{'FAIL' if failed else 'PASS'}  broker: {len(failed)} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["attack"]:
        attack(sys.argv[2])
    else:
        sys.exit(main())
