#!/usr/bin/env python3
"""The test of the ready tools and of CASES.md. Every block of that page is read out of it and run as it stands:
a real broker as its own user, an agent and a person as two others, and in the place of the outside a stand-in
that this test makes. Asked, and nothing happened; signed, and it happened once; asked again, and still once.
Then what an agent may write to get more out of a ready tool than its setup allows.

  sudo python3 broker/test_ready.py        (it makes no users: it uses three numbers no user has)

Not tried: a merge, a delete, a refund or a mail at the real GitHub, Hetzner, Mollie or mail server. The stand-ins
answer as those services' documents and clients say they do. The database is a real PostgreSQL where this machine
has one; else case 1 is NOT TRIED, and the last line says so. On GitHub's machines, which run this on Linux and on
macOS with Apple's Python 3.9, `api` also reads one public page of the real GitHub.
"""
import base64
import glob
import hashlib
import http.server
import json
import os
import pwd
import re
import shlex
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
from agent import in_words
BROKER, AGENT, ANA = 61011, 61012, 61014
SECRETS = {"shop-db": "db-pass-Xq81", "hetzner": "hz-token-5b/7+Qe", "mail": "mail-pass-9Kd2", "mollie": "live_mollieTok3n", "github": "github_pat_Zr77w"}
HEAD = "6dcb09b5b57875f334f61aebed695e2e4193db5e"  # the commit at the top of pull request 42, in the stand-in
failed, not_tried = [], []


def ok(name, good, more=""):
    print(f"{'ok  ' if good else 'FAIL'} {name}{'' if good else ': ' + str(more)[-700:]}", flush=True)
    if not good:
        failed.append(name)


# ---- the outside, made here ----
class Web(http.server.BaseHTTPRequestHandler):
    """GitHub, Hetzner and Mollie at one address, told apart by the host that was asked for; and a host that behaves badly."""
    done, asked = [], []

    def do(self):
        host, body = self.headers["Host"], self.rfile.read(int(self.headers.get("Content-Length") or 0))
        Web.asked.append((host, self.command, self.path, body, dict(self.headers)))
        token = {"api.github.com": "github", "api.hetzner.cloud": "hetzner", "api.mollie.com": "mollie"}.get(host)
        if host == "bad.example":
            return self.bad(body)
        if self.headers.get("Authorization") != "Bearer " + SECRETS.get(token, "?"):
            return self.say(401, {"message": "Bad credentials"})
        data = json.loads(body) if body else None
        if host == "api.github.com" and data["sha"] != HEAD:
            return self.say(409, {"message": "Head branch was modified. Review and try the merge again."})
        Web.done.append((host, self.command, self.path, data))
        self.say(201 if host == "api.mollie.com" else 200, {"sha": "c0ffee", "merged": True} if host == "api.github.com" else {"id": "re_1"})

    do_GET = do_PUT = do_POST = do_DELETE = do

    def say(self, status, what, **headers):
        raw = what if isinstance(what, bytes) else json.dumps(what).encode()
        self.send_response(status)
        for name, value in dict({"Content-Length": len(raw)}, **headers).items():
            self.send_header(name, str(value))
        self.end_headers()
        self.wfile.write(raw)

    def bad(self, body):
        token, how = self.headers["Authorization"].split()[-1].encode(), self.path.split("/")[1]
        if how == "elsewhere":
            self.say(int(self.path.split("/")[2]), b"", Location="https://api.github.com/stolen")
        elif how == "echo":
            self.say(200, b"you sent " + token + b" and " + base64.b64encode(b"u:" + token) + b" and " + json.dumps(token.decode()).encode() + b" and " + body)
        elif how == "no":
            self.say(403, b"wrong token " + token)
        elif how == "broken":
            self.say(500, b"it broke")
        elif how == "long":
            self.say(200, token * 200_000)
        elif how == "hang-up":
            self.connection.close()
        elif how == "slow":  # a byte now and then, for ten seconds
            self.send_response(200)
            self.end_headers()
            for _ in range(100):
                self.wfile.write(b".")
                self.wfile.flush()
                time.sleep(0.1)

    def log_message(self, *a):
        pass


class Post:
    """A mail server for one login. how: tls at once, starttls, plain (neither), or silent (tls, and gone once it has the text)."""
    def __init__(self, tls, how="tls"):
        self.tls, self.how, self.mails, self.said = tls, how, [], []
        self.door = socket.create_server(("127.0.0.1", 0))
        self.port = self.door.getsockname()[1]
        threading.Thread(target=self.serve, daemon=True).start()

    def serve(self):
        while True:
            conn, _ = self.door.accept()
            threading.Thread(target=self.one, args=(conn,), daemon=True).start()

    def one(self, conn):
        try:
            self.talk(self.tls.wrap_socket(conn, server_side=True) if self.how in ("tls", "silent") else conn)
        except (OSError, ValueError):
            pass

    def talk(self, conn):
        lines, mail, known = conn.makefile("rb"), {}, False

        def say(text):
            conn.sendall(text.encode() + b"\r\n")
        say("220 stand-in")
        while True:
            line = lines.readline().decode().rstrip("\r\n")
            word, rest = (line.split(" ", 1) + [""])[:2]
            self.said.append(line)
            if not line:
                return
            if word.upper() in ("EHLO", "HELO"):
                say("250-stand-in\r\n250 " + ("STARTTLS" if self.how == "starttls" and not isinstance(conn, ssl.SSLSocket) else "AUTH PLAIN"))
            elif word == "STARTTLS":
                say("220 go on")
                conn = self.tls.wrap_socket(conn, server_side=True)
                lines = conn.makefile("rb")
            elif word == "AUTH":
                given = rest.split()[-1]
                known = base64.b64decode(given).split(b"\0")[-2:] == [b"ana@shop.example", SECRETS["mail"].encode()]
                say("235 welcome" if known else f"535 that was wrong: {given}")
            elif word.upper() == "MAIL" and known:
                mail = {"from": rest, "to": []}
                say("250 ok")
            elif word.upper() == "RCPT" and mail:
                mail["to"].append(rest)
                say("250 ok")
            elif word.upper() == "DATA" and mail:
                say("354 go on")
                text = b""
                while not text.endswith(b"\r\n.\r\n"):
                    text += lines.readline()
                self.mails.append(dict(mail, text=text[:-3].replace(b"\r\n..", b"\r\n.")))
                if self.how == "silent":
                    return conn.close()
                say("250 taken")
            elif word.upper() == "QUIT":
                say("221 bye")
                return
            else:
                say("503 not now")


def certificate(folder, names):
    """A key and a certificate for these names, which only this test trusts."""
    key, cert = folder + "/tls.key", folder + "/tls.pem"
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", key, "-out", cert, "-days", "2", "-subj", "/CN=stand-in",
                    "-addext", "subjectAltName=" + ",".join("DNS:" + n for n in names)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    os.chmod(cert, 0o644)
    return key, cert


class Database:
    """A real PostgreSQL in a folder of its own, run as the user that its package made."""
    def __init__(self, folder, key, cert):
        self.bin, self.owner = os.path.dirname(sorted(glob.glob("/usr/lib/postgresql/*/bin/initdb"))[-1]), pwd.getpwnam("postgres")
        self.data, self.port = folder + "/pg", 0
        with socket.create_server(("127.0.0.1", 0)) as s:
            self.port = s.getsockname()[1]
        os.mkdir(self.data, 0o700)
        os.chown(self.data, self.owner.pw_uid, self.owner.pw_gid)
        with open(folder + "/pg-pass", "w") as fh:
            fh.write(SECRETS["shop-db"])
        os.chmod(folder + "/pg-pass", 0o644)
        self.run("initdb", "-D", self.data, "-U", "root_of_db", "--pwfile", folder + "/pg-pass", "-A", "scram-sha-256", "--no-sync")
        for path, name in ((key, "server.key"), (cert, "server.crt")):
            shutil.copy(path, f"{self.data}/{name}")
            os.chown(f"{self.data}/{name}", self.owner.pw_uid, self.owner.pw_gid)
            os.chmod(f"{self.data}/{name}", 0o600)
        self.server = subprocess.Popen([self.bin + "/postgres", "-D", self.data, "-p", str(self.port), "-c", "listen_addresses=127.0.0.1", "-c", "ssl=on", "-c", "fsync=off", "-k", ""],
                                       user=self.owner.pw_uid, group=self.owner.pw_gid, extra_groups=[], cwd="/", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            if subprocess.run([self.bin + "/pg_isready", "-h", "127.0.0.1", "-p", str(self.port)], stdout=subprocess.DEVNULL).returncode == 0:
                break
            time.sleep(0.1)
        self.sql(f"create role shop_admin login password '{SECRETS['shop-db']}'")
        self.sql("create database shop owner shop_admin")
        self.sql("create table orders (id int, year int); alter table orders owner to shop_admin; insert into orders values (1, 2018), (2, 2019), (3, 2025)", "shop")

    def run(self, program, *argv):
        subprocess.run([f"{self.bin}/{program}", *argv], check=True, user=self.owner.pw_uid, group=self.owner.pw_gid, extra_groups=[], cwd="/", stdout=subprocess.DEVNULL)

    def sql(self, text, base="postgres"):
        return subprocess.run([self.bin + "/psql", "-XAtq", "-c", text, f"postgresql://root_of_db@127.0.0.1:{self.port}/{base}"], check=True, cwd="/",
                              env={"PGPASSWORD": SECRETS["shop-db"]}, stdout=subprocess.PIPE, text=True).stdout.strip()


# ---- the setup: the one that the installer puts there, with the blocks of the page pasted at its end ----
PLACES = '''
import socket, ssl, ready
SOCKET, LOG, STARTED = {sock!r}, {state!r} + "/log.json", {state!r} + "/calls"
ready.SECRETS = {state!r} + "/secrets"
straight = socket.create_connection
socket.create_connection = lambda at, *a, **k: straight(("127.0.0.1", {ports!r}[at[1]]), *a, **k)   # to the stand-ins
trust = ssl.create_default_context
ssl.create_default_context = lambda: trust(cafile={cert!r})   # said here, because Apple's TLS library does not read SSL_CERT_FILE
'''


def installed(pub):
    with open(os.path.join(HERE, "example_setup.py"), encoding="utf-8") as fh:
        text = fh.read()
    for name, value in (("AGENTS", {AGENT: "agent:ana"}), ("PEOPLE", {ANA: "person:ana"}), ("KEY", pub)):
        text, n = re.subn(rf"^{name} = .*$", lambda m: f"{name} = {value!r}", text, flags=re.M)
        ok(f"example_setup.py has one line for {name}", n == 1, n)
    return text


def as_user(uid, *argv, **kw):
    env = dict({"PATH": os.environ["PATH"]}, **kw.pop("env", {}))
    return subprocess.Popen([sys.executable, "-B", *argv], user=uid, group=uid, extra_groups=[], text=True, env=env, cwd="/", stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **kw)


def out_of(uid, *argv):
    p = as_user(uid, *argv)
    text = p.communicate(timeout=60)[0]
    return p.returncode, text


def cases():
    """The page, cut into its cases: name, setup, what is asked, what is seen."""
    with open(os.path.join(HERE, "CASES.md"), encoding="utf-8") as fh:
        parts = re.split(r"^## ", fh.read(), flags=re.M)[1:]
    found = [(p.split("\n")[0], *(re.findall(rf"^```{kind}\n(.*?)^```$", p, re.M | re.S) for kind in ("python", "sh", "text"))) for p in parts]
    return [(name, setup[0], ask[0], "".join(see)) for name, setup, ask, see in found if len(setup) == len(ask) == 1], sum(p.count("```python") for p in parts)


def page(top, tls_files):
    """Every case of the page, through a real broker."""
    code, state, run, home = top + "/code", top + "/state", top + "/run", top + "/ana"
    shutil.copytree(HERE, code + "/broker", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(os.path.join(HERE, "..", "implementations", "python"), code + "/implementations/python", ignore=shutil.ignore_patterns("__pycache__", "test_*", ".*"))
    subprocess.run(["chmod", "-R", "go=rX,go-w", code], check=True)
    for folder, uid, mode in ((state, BROKER, 0o700), (state + "/secrets", BROKER, 0o700), (run, BROKER, 0o755), (home, ANA, 0o700)):
        os.mkdir(folder)
        os.chown(folder, uid, uid)
        os.chmod(folder, mode)

    def put(path, text):
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.chown(path, BROKER, BROKER)
        os.chmod(path, 0o600)
    for name, text in SECRETS.items():
        put(f"{state}/secrets/{name}", text + "\n")
    program, sock, keyfile = code + "/broker/broker.py", run + "/broker.sock", home + "/ana.key"
    pub = out_of(ANA, "-c", f"import sys; sys.path.insert(0, {code + '/broker'!r}); import broker; print(broker.keeper.keygen({keyfile!r}))")[1].strip()
    server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server.load_cert_chain(tls_files[1], tls_files[0])
    web = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Web)
    web.handle_error = lambda *a: None  # a caller that hangs up is part of the test
    web.socket = server.wrap_socket(web.socket, server_side=True, do_handshake_on_connect=False)
    threading.Thread(target=web.serve_forever, daemon=True).start()
    post, base = Post(server), None
    here = bool(glob.glob("/usr/lib/postgresql/*/bin/initdb")) and os.path.exists("/usr/bin/psql")
    rows, blocks = cases()
    ok("the page has five cases, each with its setup and what is asked, and the first with what is seen", len(rows) == blocks == 5 and rows[0][3], (len(rows), blocks))
    if not here:
        not_tried.append(rows[0][0])
        print(f"NOT TRIED: {rows[0][0]}: this machine has no PostgreSQL server (apt install postgresql)")
        rows = [r for r in rows if "psql" not in r[1]]
    brokers = []
    try:
        base = Database(top, *tls_files) if here else None

        def left():
            return int(base.sql("select count(*) from orders", "shop")) if base else 0

        def happened(case):
            host = re.search(r'"https://([a-z.]+)/', case[1])
            return 3 - left() if "psql" in case[1] else len(post.mails) if "mail(" in case[1] else sum(d[0] == host[1] for d in Web.done)
        text = PLACES.format(sock=sock, state=state, cert=tls_files[1], ports={443: web.server_port, 465: post.port}) + installed(pub) + "".join(r[1] for r in rows)
        # the one word of the page that is changed: psql asks the system for the address of the database itself
        served = text.replace("db.shop.example", f"127.0.0.1:{base.port}") if base else text
        put(state + "/setup.py", served)

        def start():
            rc, said = out_of(BROKER, program, "check", state + "/setup.py")
            p = as_user(BROKER, program, "serve", state + "/setup.py")
            brokers.append(p)
            line = p.stdout.readline()
            ok("the broker finds nothing unsafe in all the blocks together, and starts", rc == 0 and "nothing unsafe" in said and "listening" in line, said + line)
            return p

        def agent(tool, key, args):
            rc, said = out_of(AGENT, "-c", f"import sys, json; sys.path.insert(0, {code + '/broker'!r}); import agent; print(json.dumps(agent.Broker({sock!r}).call(*json.loads(sys.argv[1]))))", json.dumps([tool, args, key]))
            return json.loads(said) if rc == 0 else {"status": said[-300:], "id": "?"}
        broker = start()
        for case in rows:
            name, _, ask, see = case
            words = shlex.split(ask)
            call = (words[2], words[3], json.loads(words[4]))
            ok(f"{name}: the page asks with the words of the command", words[:2] == ["uncode", "ask"] and len(words) == 5, words)
            told = agent(*call)
            ok("  asked: it waits, and nothing happened", told["status"] == "waiting" and happened(case) == 0, (told, happened(case)))
            rc, seen = out_of(ANA, program, "pending", sock)
            ok("  the person sees the tool and its args" + (", as the page shows them" if see else ""), rc == 0 and (see or f"  tool   {call[0]} ") in seen and all(json.dumps(v) in seen.replace("\n       | ", "") for v in call[2].values()), seen)
            rc, said = out_of(ANA, program, "approve", sock, told["id"][:12], "--key", keyfile)
            ok("  signed: allowed, and still nothing happened", rc == 0 and "allowed" in said and happened(case) == 0, said)
            first = agent(*call)
            times = happened(case)
            ok("  asked again: it happened, once", first["status"] == "done" and times == (2 if base and "psql" in case[1] else 1), (first, times))
            again = agent(*call)
            ok("  and again: still once, with the same answer", again["status"] == "done" and again["result"] == first["result"] and happened(case) == times, again)
            leaks = [n for n, s in SECRETS.items() if s in json.dumps([first, again])]
            ok("  no secret came back", not leaks, leaks)
        ok("what GitHub was asked is the commit that was signed", ("api.github.com", "PUT", "/repos/ana/shop/pulls/42/merge", {"sha": HEAD, "merge_method": "squash"}) in Web.done, Web.done)
        ok("Hetzner got the number behind the name", ("api.hetzner.cloud", "DELETE", "/v1/servers/4711001", None) in Web.done, Web.done)
        ok("Mollie got the sum as it was signed", ("api.mollie.com", "POST", "/v2/payments/tr_7UhSN1zuXS/refunds",
                                                  {"amount": {"currency": "EUR", "value": "25.00"}, "description": "Refund for order 1007"}) in Web.done, Web.done)
        sent = post.mails[0] if post.mails else {"to": [], "text": b""}
        ok("the mail went to one receiver, with the text that was signed", [t.lower() for t in sent["to"]] == ["to:<bo@client.example>"] and b"\r\n\r\nDear Bo,\r\n\r\nthe price is 1,200 euros until Friday.\r\n\r\nAna\r\n" in sent["text"], sent)
        broker.kill()
        broker.wait()
        put(state + "/setup.py", served.replace('"old-shop": 4711001, ', ""))
        start()
        if base:
            base.sql("insert into orders values (4, 2017)", "shop")
        before = [happened(c) for c in rows]
        ok("  what the setup would not take any more is refused under a new key", "nobody was asked" in agent("delete_server_and_its_backups", "new", {"server": "old-shop"})["status"])
        told = [agent(*(lambda w: (w[2], w[3], json.loads(w[4])))(shlex.split(c[2])))["status"] for c in rows]
        ok("after a restart of the broker every key is still used up", told == ["done"] * len(rows) and [happened(c) for c in rows] == before, (told, before))

        def signed(tool, key, args):
            told = agent(tool, key, args)
            out_of(ANA, program, "approve", sock, told["id"][:12], "--key", keyfile)
            return agent(tool, key, args)
        before = len(Web.done)
        told = signed("merge_to_main", "merge-old", {"pull": 42, "commit": "0" * 40})
        ok("something was pushed after the yes: GitHub's 409 stops the merge, and the agent reads why", told["status"] == "failed" and "NotDone" in told["reason"] and "409" in told["reason"] and len(Web.done) == before, told)
        ok("and it reads that nothing was done, so that it may ask again", "Nothing was done" in in_words(told), in_words(told))
        for name, tool, args in (("a server that is not on the list", "delete_server_and_its_backups", {"server": "shop-live"}),
                                 ("a mail to another domain", "mail_to_client", {"to": "eve@evil.example", "subject": "x", "text": "y"}),
                                 ("a refund of 9,999.00", "refund", {"payment": "tr_7UhSN1zuXS", "euros": "9999.00", "order": 1007})):
            told, waits = agent(tool, "wrong", args), out_of(ANA, program, "pending", sock)[1].strip()
            ok(f"{name}: the agent is told that it does not fit, and no person is asked", "does not fit" in told["status"] and waits == "nothing waits", (told, waits))
        if base:
            told = signed("sql_on_live_shop", "own-command", {"sql": f"\\! /usr/bin/id > {state}/out.txt"})
            ok("psql runs no command of its own for the agent, even with a yes", told["status"] == "failed" and not os.path.exists(state + "/out.txt"), told)
            told = signed("sql_on_live_shop", "half", {"sql": "delete from orders; select 1/0"})
            ok("SQL that fails half way leaves everything as it was", told["status"] == "failed" and "division by zero" in told["reason"] and left() == 2, told)
            ok("and the agent reads that a person has to look first", "a person has to look first" in in_words(told), in_words(told))
        rc, said = out_of(ANA, program, "copy", sock, home + "/copy")
        r = subprocess.run(["bash", os.path.join(HERE, "..", "verify", "verify.sh"), home + "/copy/log.json", home + "/copy/rules.json", "--head", said.split()[-1]], capture_output=True, text=True)
        ok("the log of all this passes the checkers in verify/", rc == 0 and r.returncode == 0, said + r.stdout[-300:] + r.stderr[-300:])
        with open(home + "/copy/log.json") as fh:
            text = fh.read()
        ok("and no secret is in it", not any(s in text for s in SECRETS.values()))
    finally:
        for p in brokers:
            p.kill()
            p.wait()
            p.stdout.close()
        if base:
            base.server.terminate()
            base.server.wait()
    return web, post, server


# ---- what an agent may write, given straight to the tools: as if a person had signed all of it ----
def attacks(top, web, tls, cert):
    import ready
    straight, ports = socket.create_connection, {443: web.server_port}
    socket.create_connection = lambda at, *a, **k: straight(("127.0.0.1", ports.get(at[1], at[1])), *a, **k)
    trust = ssl.create_default_context
    ssl.create_default_context = lambda: trust(cafile=cert)
    ready.SECRETS = top + "/own"
    os.mkdir(ready.SECRETS, 0o700)

    def keep(name, text, mode=0o600):
        with open(f"{ready.SECRETS}/{name}", "w") as fh:
            fh.write(text)
        os.chmod(f"{ready.SECRETS}/{name}", mode)
    long = "".join(hashlib.sha256(bytes([n])).hexdigest() for n in range(10))
    for name, text in dict(SECRETS, long=long).items():
        keep(name, text)

    def said(fn, *args):
        """What came of it: the kind of error and its text, or the result."""
        try:
            return "", fn(*args)
        except Exception as err:
            return type(err).__name__, str(err)

    def stops(name, tool, wrongs, counted):
        before, got = len(counted), []
        for args in wrongs:
            kind, text = said(tool["fn"], args)
            got += [] if kind == "NotDone" else [(args, kind, text)]
        ok(f"{name} ({len(wrongs)} ways)", not got and len(counted) == before, got or counted[before:])

    # secrets
    keep("open", "x-open", 0o644), keep("empty", ""), keep("two", "one\ntwo")
    os.symlink("/etc/hostname", ready.SECRETS + "/link")
    got = [said(ready.secret, n)[0] for n in ("nothing", "../own/mail", "/etc/passwd", "", "open", "empty", "two")]
    ok("a secret is a name in one folder, one line, and closed to others", got == ["FileNotFoundError"] * 4 + ["PermissionError"] * 3, got)
    token = ready.secret("hetzner")

    # api: the address and the body
    head = {"Authorization": "Bearer " + ready.secret("github")}
    page = ready.api("", "POST", "https://bad.example/echo/{name}/end?x={text}", head, {"a": "{text}", "n": "{number}", "fixed": ["{name}!", 1]},
                     {"name": ".+", "text": 100, "number": (1, 5)})
    good = {"name": "a", "text": "b", "number": 3}
    stops("api: what does not fit is not sent", page, [dict(good, **w) for w in (
        {"name": ""}, {"name": " "}, {"name": ".."}, {"name": "."}, {"name": "a\r\nX: y"}, {"name": "a\n"}, {"name": "a\0"}, {"name": "\u202e"}, {"name": "\ud800"}, {"name": "a" * 201},
        {"name": 7}, {"name": ["a"]}, {"name": None}, {"name": {"a": 1}}, {"text": "a" * 101}, {"text": "\r"}, {"text": "\x1b[2J"}, {"text": "\ud800"}, {"text": "\n"},
        {"number": 0}, {"number": 6}, {"number": True}, {"number": 3.0}, {"number": "3"}, {"number": None}, {"more": 1})] + [{}, None, [], "x", 5, {"name": "a", "text": "b"}], Web.asked)
    kind, got = said(page["fn"], {"name": "../x?y#z%2e&@evil.example\\..", "text": '","n":9,"x":"{number}{name}\n', "number": 5})
    host, _, path, body, headers = Web.asked[-1]
    ok("api: a value stays in its gap of the address, and in its gap of the body", (kind, host, path, json.loads(body)) == (
        "", "bad.example", "/echo/..%2Fx%3Fy%23z%252e%26%40evil.example%5C../end?x=%22%2C%22n%22%3A9%2C%22x%22%3A%22%7Bnumber%7D%7Bname%7D%0A",
        {"a": '","n":9,"x":"{number}{name}\n', "n": 5, "fixed": ["../x?y#z%2e&@evil.example\\..!", 1]}), (kind, got, path, body))
    ok("api: the headers are those of the setup", headers["Authorization"] == head["Authorization"] and set(headers) == {"Host", "Accept-Encoding", "Content-Length", "User-Agent", "Accept", "Content-Type", "Authorization"}, headers)
    digits = ready.api("", "GET", "https://bad.example/echo/{n}", head, args={"n": r"\d+"})
    stops("api: a digit of another script is no digit", digits, [{"n": "\u0661"}, {"n": "1\n"}], Web.asked)
    got = [said(ready.api, "", "GET", a, {}, None, args)[0] for a, args in (
        ("http://bank.example/", {}), ("https://{host}/", {"host": "a"}), ("https://bank{x}/", {"x": "a"}), ("https://{x}@bank.example/", {"x": "a"}), ("ftp://a/", {}), ("/x", {}),
        ("https://bank.example/{x}", {}), ("https://bank.example/", {"x": "a"}), ("https://bank.example/{x}", {"x": "("}), ("https://bank.example/{x}", {"x": None}))]
    ok("api: a setup with a gap in the host, without TLS, or with an arg that is not used is refused", all(got), got)

    # api: what comes back
    def bad(path, token=head):
        return said(ready.api("", "GET", "https://bad.example/" + path, token)["fn"], {})
    before = len(Web.asked)
    got = [bad(f"elsewhere/{n}") for n in (301, 302, 303, 307, 308)]
    ok("api: it follows no redirect, and says that it may have been done", all(k == "Unsure" and "not followed" in t for k, t in got) and len(Web.asked) == before + 5, got)
    for name in ("github", "hetzner", "long"):
        s = ready.secret(name)
        h = {"Authorization": "Bearer " + s}
        got = [bad("echo", h)[1]["answer"], bad("no", h)[1], bad("long", h)[1]["answer"]]
        half = [s, s[:6], s[-6:], base64.b64encode(b"u:" + s.encode()).decode()[4:-4]]
        ok(f"api: an answer that repeats the secret {name} comes back without it, in base64 too, and where a long one is cut", all(h not in t for h in half for t in got) and "[hidden]" in got[0] + got[1], got)
    ok("api: a long answer is cut", len(bad("long")[1]["answer"]) <= ready.ANSWER)
    got = bad("no"), bad("broken"), bad("hang-up")
    ok("api: a no is NotDone; a broken answer, or none, is Unsure", [k for k, _ in got] == ["NotDone", "Unsure", "Unsure"], got)
    ready.SECONDS, since = 1, time.monotonic()
    got = bad("slow")
    ok("api: an answer that never ends is cut off in time", time.monotonic() - since < 5, got)
    ready.SECONDS = 30
    os.environ["HTTPS_PROXY"] = os.environ["https_proxy"] = "http://127.0.0.1:9"
    before = len(Web.asked)
    got = said(ready.api("", "GET", "https://other.example/", head)["fn"], {})
    ok("api: another certificate than that of the host is refused, before the secret is said", got[0] == "NotDone" and "certificate" in got[1].lower() and len(Web.asked) == before, got)
    ok("api: a proxy in the environment is not asked", bad("echo")[0] == "", bad("echo"))
    ports[443] = 9
    ok("api: nobody there is NotDone", bad("echo")[0] == "NotDone", bad("echo"))

    # mail
    post = Post(tls)
    ports[465] = post.port
    password = ready.secret("mail")
    any_one = ready.mail("", "smtp.shop.example", "ana@shop.example", password, to=".*@client.example")
    good = {"to": "bo@client.example", "subject": "s", "text": "t"}
    stops("mail: one receiver, at the domain that is allowed, and one line as the subject", any_one, [dict(good, **w) for w in (
        {"to": "eve@evil.example"}, {"to": "bo@client.example.evil.example"}, {"to": "eve@evil.example, bo@client.example"}, {"to": "eve@evil.example,bo@client.example"}, {"to": "Bo <eve@evil.example> bo@client.example"},
        {"to": "eve@evil.example>bo@client.example"}, {"to": "eve%evil.example@client.example"}, {"to": "evil.example!eve@client.example"}, {"to": '"a b"@client.example'}, {"to": "@client.example"}, {"to": "a..b@client.example"},
        {"to": "bo@client.example\n"}, {"to": "bo@client.example\r\nBcc: eve@evil.example"}, {"to": "b\u00f6@client.example"}, {"to": ["bo@client.example"]}, {"to": "bo@clientxexample@client.example"},
        {"subject": "s\nBcc: eve@evil.example"}, {"subject": "s\r"}, {"subject": ""}, {"subject": "=?utf-8?q?s=0D=0ABcc:_eve@evil.example?="}, {"text": "a\rb"}, {"text": "a\0"}, {"text": "x" * 5001}, {"cc": "eve@evil.example"}, {"from": "eve@evil.example"})], post.mails)
    text = "one\n.\nMAIL FROM:<eve@evil.example>\nRCPT TO:<eve@evil.example>\n\nBcc: eve@evil.example\n..two\n" + "\u00fc" * 3
    kind, got = said(any_one["fn"], dict(good, text=text, subject="gr\u00fcn = ? Bcc: eve@evil.example"))
    import email
    import email.policy
    m = email.message_from_bytes(post.mails[-1]["text"], policy=email.policy.default) if post.mails else None
    ok("mail: a text that looks like commands or headers is only text", kind == "" and len(post.mails) == 1 and len(post.mails[0]["to"]) == 1 and m.get_content().replace("\r\n", "\n") == text + "\n" and m["Bcc"] is None and m["Subject"] == "gr\u00fcn = ? Bcc: eve@evil.example" and m["To"] == "bo@client.example" and m["From"] == "ana@shop.example", (kind, got, post.mails))
    wrong = ready.mail("", "smtp.shop.example", "ana@shop.example", ready.secret("mollie"), to=".*@client.example")
    kind, got = said(wrong["fn"], good)
    ok("mail: a server that repeats the login in its no does not give the password away", kind == "NotDone" and "535" in got and "[hidden]" in got and SECRETS["mollie"] not in got and base64.b64encode(b"\0ana@shop.example\0" + SECRETS["mollie"].encode()).decode()[-12:] not in got, got)
    for how, port in (("starttls", 587), ("plain", 588)):
        other = Post(tls, how)
        ports[port] = other.port
        kind, got = said(ready.mail("", "smtp.shop.example", "ana@shop.example", password, to=".*@client.example", port=port)["fn"], good)
        if how == "starttls":
            ok("mail: with STARTTLS the password is said after it", kind == "" and len(other.mails) == 1 and other.said[1] == "STARTTLS" and other.said[3].startswith("AUTH"), (kind, got, other.said))
        else:
            ok("mail: a server that offers no TLS never hears the password", kind == "NotDone" and not any("AUTH" in line for line in other.said), (kind, got, other.said))
    silent = Post(tls, "silent")
    ports[465] = silent.port
    kind, got = said(any_one["fn"], good)
    ok("mail: a server that goes away after the text is Unsure", kind == "Unsure" and len(silent.mails) == 1, (kind, got))

    # run
    programs = top + "/programs"
    os.mkdir(programs, 0o755)

    def program(name, text, mode=0o755, folder=programs):
        with open(f"{folder}/{name}", "w") as fh:
            fh.write(text)
        os.chmod(f"{folder}/{name}", mode)
        return f"{folder}/{name}"
    ran = []
    log = programs + "/ran"
    show = program("show", f'#!/bin/sh\necho x >> {log}\nfor a in "$@"; do printf "[%s]" "$a"; done\n')

    def runs():
        with opened(log) as fh:
            ran[:] = fh.read().split()
        return ran

    class Runs:
        def __len__(self):
            return len(runs())

        def __getitem__(self, i):
            return runs()[i]
    tool = ready.run("", [show, "{plain}", "--to={to}", "end"], {"plain": 100, "to": "[^ ]+"})
    stops("run: a value is no option of the program", tool, [{"plain": w, "to": "x"} for w in ("-rf", "--to=eve", "-", "a\0b", "a\rb")] + [{"plain": "a", "to": w} for w in ("a b", "a\n", "")], Runs())
    kind, got = said(tool["fn"], {"plain": "$(id); `id` | cat > /tmp/x\n&& 'a' \"b\" {to} *", "to": "-x;y"})
    ok("run: no shell reads what the agent wrote", kind == "" and got == {"exit": 0, "said": "[$(id); `id` | cat > /tmp/x\n&& 'a' \"b\" {to} *][--to=-x;y][end]"} and len(Runs()) == 1, (kind, got))
    os.environ["BROKER_ONLY"] = "for the broker"
    kind, got = said(ready.run("", ["/usr/bin/env"], env={"PASS": token})["fn"], {})
    ok("run: the program gets its own environment and not the broker's, and its password does not come back", kind == "" and sorted(line.split("=")[0] for line in got["said"].split()) == ["LANG", "PASS", "PATH"] and "PASS=[hidden]" in got["said"], got)
    fails = program("fails", "#!/bin/sh\necho no: $PASS\nexit 3\n")
    kind, got = said(ready.run("", [fails], env={"PASS": token})["fn"], {})
    ok("run: a program that fails is Unsure, with its words and without the password", kind == "Unsure" and "ended with 3" in got and "no: [hidden]" in got, got)
    chatty = program("chatty", f"#!{os.path.realpath(sys.executable)}\nimport os\nfor i in range(2000): os.write(1, os.environ['PASS'].encode() * 100)\nos.write(1, b' the end')\n")
    got = [said(ready.run("", [chatty], env={"PASS": s})["fn"], {})[1]["said"] for s in (token, long)]
    ok("run: of a long output the end is kept, cut to size and clean", got[0].endswith("] the end") and len(got[0]) <= ready.ANSWER and token[-5:] not in got[0] and long[-6:] not in got[1], got)
    since = time.monotonic()
    stays = program("stays", "#!/bin/sh\necho begun\nsleep 60 &\necho $! > " + programs + "/child\nsleep 60\n")
    kind, got = said(ready.run("", [stays], seconds=1)["fn"], {})
    with open(programs + "/child") as fh:
        child = fh.read().strip()
    time.sleep(0.2)
    ok("run: a program that does not end is stopped in time, with what it started", kind == "Unsure" and "begun" in got and time.monotonic() - since < 5 and not alive(child), (got, child))
    since = time.monotonic()
    leaves = program("leaves", "#!/bin/sh\necho done\nsleep 8 &\n")
    kind, got = said(ready.run("", [leaves], seconds=7)["fn"], {})
    ok("run: what a program leaves behind is not waited for", (kind, got) == ("", {"exit": 0, "said": "done\n"}) and time.monotonic() - since < 5, (kind, got))

    theirs = top + "/theirs"
    os.mkdir(theirs)
    mine = program("mine", "#!/bin/sh\n", folder=theirs)
    os.chown(theirs, AGENT, AGENT)
    os.symlink(theirs + "/mine", programs + "/link")
    os.symlink(show, theirs + "/back")
    open_one = program("open", "#!/bin/sh\n", 0o777)
    got = [said(ready.run, "", w)[0] for w in ([mine], [programs + "/link"], [theirs + "/back"], [open_one], ["/bin/sh", mine], ["/bin/sh", theirs + "/not-yet.sh"], ["/bin/cat", "--file=" + mine], ["/usr/bin/env", "-C" + "/", theirs])]
    ok("run: a program, a script or a folder that the agent could change is refused, through links too", got == ["PermissionError"] * 8, got)
    got = [said(ready.run, "", w, a)[0] for w, a in (([theirs + "/{x}"], {"x": "a"}), (["/bin/cat", theirs + "/{x}.sql"], {"x": "a"}), (["sh", "-c", "id"], {}), (["/no/such"], {}), (["/bin/{x}"], {"x": "a"}), (["/bin/echo", token], {}))]
    ok("run: so is a gap in the program, one in a folder of the agent, a program without its path, and a secret among the options", all(got), got)


def opened(path):
    return open(path if os.path.exists(path) else os.devnull)


def alive(pid):
    state = subprocess.run(["ps", "-o", "stat=", "-p", pid], stdout=subprocess.PIPE, text=True).stdout.strip()
    return state != "" and not state.startswith("Z")


def real_page():
    """The certificates of this system and the real GitHub, where no password is needed. A page that says "too many" is an answer too."""
    import ready
    try:
        got = json.dumps(ready.api("", "GET", "https://api.github.com/zen")["fn"]({}))
    except ready.NotDone as err:
        got = str(err)
    ok("api: it reaches the real GitHub, whose certificate this system knows", '"status": 200' in got or re.search("answered 4(03|29)", got), got)


def main():
    if os.getuid() != 0:
        print("test_ready: this needs root, to run the broker, the agent and the person as different users: sudo python3 broker/test_ready.py")
        return 1
    top = os.path.realpath(tempfile.mkdtemp(prefix="ready-test-", dir="/tmp"))
    os.chmod(top, 0o755)
    try:
        if os.environ.get("CI"):
            real_page()
        files = certificate(top, ["api.github.com", "api.hetzner.cloud", "api.mollie.com", "bad.example", "smtp.shop.example"])
        web, _, tls = page(top, files)
        attacks(top, web, tls, files[1])
    finally:
        shutil.rmtree(top, ignore_errors=True)
    if not_tried and os.environ.get("CI") and sys.platform == "linux":
        failed.append("GitHub's Linux has a PostgreSQL server, so case 1 has to be tried there")
    print(f"\n{'FAIL' if failed else 'PASS'}  ready tools and CASES.md: {len(failed)} failed" + "".join(f"; NOT TRIED: {n}" for n in not_tried))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
