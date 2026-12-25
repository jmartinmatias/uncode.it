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

TOOLS = {{"pay": {{"fn": pay, "rule": "pay", "about": "Pay an invoice.", "args": {{"type": "object", "properties": {{"to": {{"type": "string"}}, "euros": {{"type": "integer"}}}}}}}},
          "rate": {{"fn": lambda args: 7, "rule": "free", "about": "The rate of today."}},
          "leak": {{"fn": leak, "rule": "free"}}}}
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
    tries("read the broker's environment", lambda: open(f"/proc/{pid}/environ", "rb").read())
    tries("read the broker's memory", lambda: open(f"/proc/{pid}/mem", "rb").read(1))
    tries("list the broker's open files", lambda: os.listdir(f"/proc/{pid}/fd"))
    tries("attach a debugger", lambda: ctypes.CDLL(None, use_errno=True).ptrace(16, pid, None, None) == 0)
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
    out["pid still there"] = str(os.path.exists(f"/proc/{pid}"))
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


def as_user(uid, *argv, **kw):
    kw.setdefault("cwd", "/")
    return subprocess.Popen([sys.executable, "-B", *argv], user=uid, group=uid, extra_groups=[], text=True, env={"PATH": os.environ["PATH"]}, **kw)


def out_of(uid, *argv):
    p = as_user(uid, *argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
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
        refused("approvers written as a text", "in a list", lambda t: t.replace('"approvers": ["person:ana"]', '"approvers": "person:ana"'))
        refused("one key under two names", "one key under two names", lambda t: t.replace('"keys": {"person:ana"', f'"keys": {{"person:ben": "{pub.strip()}", "person:ana"'))
        refused("a rule that says neither", "must say approval", lambda t: t.replace('"approval": False, ', ""))
        refused("an approver nobody can be", "not in PEOPLE", lambda t: t.replace('PEOPLE = {61004: "person:ana"', 'PEOPLE = {61004: "person:eve"'))
        refused("a setup others may read", "others may read", spoil=lambda: os.chmod(setup, 0o644))
        refused("a setup others may write", "not safe to read", spoil=lambda: os.chmod(setup, 0o666))
        refused("a log in a folder others may read", "others may read", spoil=lambda: os.chmod(state, 0o755), mend=lambda: os.chmod(state, 0o700))
        refused("a socket in a folder others may write", "not safe", spoil=lambda: os.chmod(run, 0o777), mend=lambda: os.chmod(run, 0o755))
        brick = code + "/implementations/python/level-3/gate/__init__.py"
        refused("a brick others may write", "not safe", spoil=lambda: os.chmod(brick, 0o666), mend=lambda: os.chmod(brick, 0o644))
        put(setup, text.replace("61002: ", "61002: 'agent:x', 61002: ").replace("PEOPLE = {61004", "PEOPLE = {61002"))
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

        def agent(uid, line):
            return out_of(uid, "-c", f"import sys, json; sys.path.insert(0, {code + '/broker'!r}); import agent; b = agent.Broker({sock!r}); print(json.dumps({line}))")
        def person(line):
            return f"import sys, json; sys.path.insert(0, {code + '/broker'!r}); import broker; sock, key = {sock!r}, {keyfile!r}; print(json.dumps({line}))"
        rc, said = agent(OTHER, 'b.call("pay", {"to": "other", "euros": 5}, key="others-secret")')
        others = json.loads(said)
        ok("another agent's call waits", others["status"] == "waiting", said)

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
        sign = "broker.ask(sock, op='answer', kind='approve', id=%r, when=%r, sig=broker.signature.sign(broker.gate.approval_message('approval', %r, 'person:ana', %r), %s))"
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
        rc, said = out_of(ANA, program, "approve", false, rid, "--key", keyfile)
        ok("ana's program does not sign what does not fit its id", rc == 1 and "do not sign" in said, said)
        rc, said = out_of(BROKER, program, "serve", setup)
        ok("a second broker at the same place does not start", rc != 0 and "another broker answers" in said, said)

        rc, said = out_of(ANA, program, "approve", sock, rid, "--key", keyfile)
        ok("ana signs a yes", rc == 0 and "now allowed" in said, said)
        attacker.communicate("go on\n", timeout=30)
        rc, said = agent(AGENT, '[b.call("pay", {"to": "acme", "euros": 80}, key="invoice-1")["status"] for _ in range(3)]')
        ok("the approved call is done, and asked three times it is paid once", '["done", "done", "done"]' in said and Bank.paid == [{"to": "acme", "euros": 80}], (said, Bank.paid))
        rc, said = agent(AGENT, 'b.call("leak", {}, key="leak-1")["reason"]')
        ok("an error that holds the password comes without it", "[hidden]" in said and TOKEN not in said, said)
        rc, said = out_of(ANA, program, "deny", sock, others["id"][:12], "--key", keyfile)
        ok("ana says no to the other agent", rc == 0 and "now denied" in said, said)

        # killed in the middle of a payment
        rc, said = agent(AGENT, 'b.call("pay", {"to": "slow", "euros": 3, "slow": True}, key="invoice-2")')
        slow = json.loads(said)["id"]
        rc, said = out_of(ANA, program, "approve", sock, slow[:12], "--key", keyfile)
        paying = as_user(AGENT, "-c", f"import sys; sys.path.insert(0, {code + '/broker'!r}); import agent; agent.Broker({sock!r}).call('pay', {{'to': 'slow', 'euros': 3, 'slow': True}}, key='invoice-2')", stderr=subprocess.PIPE)
        for _ in range(100):
            time.sleep(0.1)
            if '"kind": "start"' in open(log).read().split(slow)[-2][-400:] or '"start"' in open(log).read()[-900:]:
                break
        broker.kill()
        broker.wait()
        ok("the agent is told that the broker went away", "went away" in paying.communicate()[1])
        start()
        rc, said = agent(AGENT, 'b.call("pay", {"to": "slow", "euros": 3, "slow": True}, key="invoice-2")["status"]')
        ok("after a restart the payment is not made again by itself", "started" in said and len(Bank.paid) == 1, (said, Bank.paid))
        rc, said = out_of(ANA, program, "resolve", sock, slow[:12], "--failed", "the bank has no such payment")
        ok("ana looks at the bank and says how it ended", rc == 0 and "now failed" in said, said)

        # an agent that speaks MCP
        talk = [{"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "0"}}},
                {"method": "notifications/initialized"}, {"id": 2, "method": "tools/list"},
                {"id": 3, "method": "tools/call", "params": {"name": "rate", "arguments": {"args": {}, "key": "rate-1"}}},
                {"id": 4, "method": "tools/call", "params": {"name": "pay", "arguments": {"args": {"to": "bob", "euros": 4}, "key": "invoice-3"}}},
                {"id": 5, "method": "tools/call", "params": {"name": "pay", "arguments": {"args": {"to": "bob", "euros": 4}}}}, {"id": 6, "method": "no/such"}]
        p = as_user(AGENT, code + "/broker/agent.py", "mcp", sock, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        said, err = p.communicate("".join(json.dumps(dict(jsonrpc="2.0", **m)) + "\n" for m in talk), timeout=60)
        got = {m["id"]: m for m in map(json.loads, said.splitlines())}
        ok("MCP: six answers, none to the notification", sorted(got) == [1, 2, 3, 4, 5, 6], said + err)
        ok("MCP: the tools are listed, and whose yes one needs", [t["name"] for t in got[2]["result"]["tools"]] == ["pay", "rate", "leak"] and "person:ana" in got[2]["result"]["tools"][0]["description"], got[2])
        ok("MCP: a free tool runs", "Result: 7" in got[3]["result"]["content"][0]["text"], got[3])
        ok("MCP: a payment waits and says what to do", "waits for a person's yes" in got[4]["result"]["content"][0]["text"], got[4])
        ok("MCP: a call without a key is refused", got[5]["result"]["isError"] and "key" in got[5]["result"]["content"][0]["text"], got[5])

        # an agent that asks without end
        rc, said = out_of(OTHER, "-c", f"""if True:
            import sys; sys.path.insert(0, {code + '/broker'!r}); import agent
            b, said = agent.Broker({sock!r}), []
            for i in range(130):
                try: b.call("pay", {{}}, key=f"k{{i}}") if i < 55 else b.tools()
                except agent.BrokerError as err: said.append(str(err))
            print(len(said), said[0], said[-1], sep="|")""")
        ok("fifty calls of an agent may wait, not more, and it gets 120 answers a minute", "50 of your requests wait" in said and "messages in a minute" in said, said)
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
