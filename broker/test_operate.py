#!/usr/bin/env python3
"""The test of what OPERATE.md says: the demo, setup, the notice, status, an upgrade, and the files of a release.

  sudo python3 -B broker/test_operate.py

It installs the package as a person would, and setup then makes the real things: /opt/uncode, /var/lib/uncode, the
service and users. They are removed at the end. On a machine that has an uncode already it does nothing. Where a piece
cannot run it says NOT RUN, and fails when the variable CI is set. On a Mac start it with a Python of 3.11 or newer.
"""
import contextlib
import grp
import io
import json
import os
import pwd
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import types

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, "scripts")]
import agent  # noqa: E402
import build_python_package as package  # noqa: E402
import operate  # noqa: E402

ANA, BOT, USER = "uncode-test-ana", "uncode-test-bot", operate.USER
PLACES = (operate.CODE, operate.COMMAND, operate.UNIT, operate.STATE, operate.RECORD, operate.RUN, *([operate.SUDOERS] if shutil.which("visudo") else []))
MAC, PYTHON = operate.MAC, operate.USUAL
SERVICE = "launchd" if MAC else "systemd" if os.path.isdir("/run/systemd/system") else None
THIS = "system/" + operate.LABEL  # what launchd calls the service
HOME = f"{'/Users' if MAC else '/home'}/{BOT}"
SECRET = "bank-token-4711"
SUDOERS = "/etc/sudoers.d/00-uncode-test"  # sudo reads it before the one that setup makes
# A person at a real terminal, who types these lines. What the screen shows is printed.
TERMINAL = """
import os, pty, pwd, select, signal, sys
signal.alarm(60)
you, lines = pwd.getpwnam(sys.argv[1]), sys.argv[2:]
pid, fd = pty.fork()
if not pid:
    os.initgroups(you.pw_name, you.pw_gid), os.setgid(you.pw_gid), os.setuid(you.pw_uid), os.chdir("/")
    os.execve("/bin/sh", ["sh", "-i"], {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": you.pw_dir, "PS1": "$ ", "TERM": "dumb"})
def read(quiet):
    while select.select([fd], [], [], quiet)[0]:
        try:
            seen = os.read(fd, 4096)
        except OSError:
            return
        if not seen:
            return
        print(seen.decode("utf-8", "replace").replace("\\r", ""), end="", flush=True)
read(1)
for line in lines + ["exit"]:
    os.write(fd, line.encode() + b"\\n")
    read(2)
os.kill(pid, signal.SIGHUP)
"""
# An agent that puts keys into the terminal it has, as if the person typed them.
KEYBOARD = """
import fcntl, sys, termios
try:
    for c in sys.argv[1].encode() + b"\\n":
        fcntl.ioctl(0, termios.TIOCSTI, bytes([c]))
    print("bot typed", len(sys.argv[1]), "keys")
except OSError as err:
    print("bot typed 0 keys, the system forbids it:", err.strerror)
"""
# A run of uncode that is killed just before the Nth thing it does that has this word in it.
KILLED = """
import os, signal, sys
word, left = sys.argv[1], int(sys.argv[2])
def look(event, args):
    global left
    if word in f"{event} {args}":
        left -= 1
        if not left:
            os.kill(os.getpid(), signal.SIGKILL)
from uncode.__main__ import main
sys.addaudithook(look)
sys.exit(main(sys.argv[3:]))
"""
failed = []


def ok(name, good, more=""):
    print(f"{'ok  ' if good else 'FAIL'} {name}{'' if good else ': ' + str(more)}", flush=True)
    if not good:
        failed.append(name)


def not_run(what, why, there_is_a_way=True):
    print(f"NOT RUN {what}: {why}")
    if os.environ.get("CI") and there_is_a_way:
        failed.append(what)


def become(name, apart=True):
    """What goes before a command, and what Popen is told, to run it as this user. On a Mac an agent gets a login of
    its own, as uncode as gives it, or not."""
    who = pwd.getpwnam(name)
    if MAC and name == BOT and apart:
        change = f"import os, sys; os.setgroups([]); os.setgid({who.pw_gid}); os.setuid({who.pw_uid}); os.execvp(sys.argv[1], sys.argv[1:])"
        return ["launchctl", "asuser", str(who.pw_uid), PYTHON, "-c", change], {}
    return [], dict(user=who.pw_uid, group=who.pw_gid, extra_groups=[])


def run(*command, by=None, apart=True, **more):
    """Exit code and output of a command, as this user of the system."""
    before, as_who = become(by, apart) if by else ([], {})
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin", **more.pop("env", {})}
    done = subprocess.run([*before, *command], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=more.pop("cwd", "/"), env=env, timeout=110, **as_who, **more)
    return done.returncode, done.stdout


def soon(what, seconds=15.0):
    """Whether it becomes true in that time."""
    until = time.monotonic() + seconds
    while not what():
        if time.monotonic() > until:
            return False
        time.sleep(0.05)
    return True


def add_user(name, home, group=None):
    """A user for the test, without making the home; in this group too."""
    if not MAC:
        subprocess.run(["useradd", "--no-create-home", "--home-dir", home, *(["--groups", group] if group else []), name], check=True)
        return
    operate.new_user(name, home)
    if group:
        subprocess.run(["dseditgroup", "-o", "edit", "-a", name, "-t", "user", group], check=True)


def there(name):
    """Whether the system has this user. A process on a Mac goes on seeing one that is gone, so a new one is asked."""
    return run("id", "-u", name)[0] == 0


def drop_user(name):
    if MAC:
        subprocess.run(["dseditgroup", "-o", "edit", "-d", name, "-t", "user", "admin"], stderr=subprocess.DEVNULL)
        for what in ("Users", "Groups"):
            subprocess.run(["dscl", ".", "-delete", f"/{what}/{name}"], stderr=subprocess.DEVNULL)
        soon(lambda: not there(name))
    else:
        subprocess.run(["userdel", name])


def lives(group):
    """Whether a process of this group is still there, other than one that ended and was not waited for."""
    rows = [row.split() for row in run("ps", "-axo", "pgid=,stat=")[1].splitlines()]
    return any(row[0] == str(group) and row[1][0] != "Z" for row in rows)


def a_release(top):
    """scripts/release.py on a copy of what it needs, with a stand-in for the long test."""
    tree, out = top + "/tree", top + "/release"
    for part in ("broker", "command", "verify/verify.py", "implementations/python", "scripts/build_python_package.py", "scripts/release.py",
                 "LICENSE", "NOTICE", "OPERATE.md", *(f"specs/level-{n}" for n in package.LEVELS)):
        os.makedirs(os.path.dirname(os.path.join(tree, part)), exist_ok=True)
        if os.path.isdir(os.path.join(ROOT, part)):
            shutil.copytree(os.path.join(ROOT, part), os.path.join(tree, part), ignore=shutil.ignore_patterns("__pycache__", ".*"))
        else:
            shutil.copy(os.path.join(ROOT, part), os.path.join(tree, part))

    def tests_say(text, code=0):
        with open(tree + "/scripts/test_all.sh", "w") as fh:
            fh.write(f"cat <<'END'\n{text}\nEND\nexit {code}\n")

    def git(*args):
        subprocess.run(["git", "-C", tree, "-c", "user.name=t", "-c", "user.email=t@example.org", "-c", "commit.gpgsign=false", *args], check=True, stdout=subprocess.DEVNULL)

    def commit():
        git("add", "-A")
        git("commit", "-q", "-m", "x")

    def release(version=package.VERSION):
        return run(sys.executable, "-B", tree + "/scripts/release.py", version, out)
    with open(tree + "/.gitignore", "w") as fh:
        fh.write("packages/\n")
    git("init", "-q")
    tests_say("x: NOT RUN here\n\nPASS  python\nPASS  lean")
    commit()
    ok("release: another version than that of the package is refused", release("9.9.9")[0] == 1)
    with open(tree + "/PAGE.md", "w") as fh:
        fh.write("pip install uncode-0.0.1-py3-none-any.whl")
    rc, said = release()
    ok("release: a file that is not committed is refused", rc == 1 and "not clean" in said, said)
    commit()
    rc, said = release()
    ok("release: a page that names the wheel of another version is refused", rc == 1 and "PAGE.md" in said, said)
    os.remove(tree + "/PAGE.md")
    for name, text, code in (("a group that failed", "FAIL  python", 1), ("a group that was left out", "PASS  python\nSKIP  lean (no lake on this machine)", 0)):
        tests_say(text, code)
        commit()
        rc, said = release()
        ok(f"release: {name} is refused, and nothing is written", rc == 1 and "test_all.sh" in said and not os.path.exists(out), said)
    tests_say("x: NOT RUN here\n\nPASS  python\nPASS  lean")
    commit()
    rc, said = release()
    names = sorted(os.listdir(out)) if rc == 0 else said
    ok("release: a clean tree that passes gives three files", names == ["NOTES.md", "SHA256SUMS", f"uncode-{package.VERSION}-py3-none-any.whl"], names)
    ok("release: the sums are right", subprocess.run([*(["sha256sum"] if shutil.which("sha256sum") else ["shasum", "-a", "256"]), "--check", "SHA256SUMS"], cwd=out, stdout=subprocess.DEVNULL).returncode == 0)
    with open(out + "/NOTES.md") as fh:
        notes = fh.read()
    ok("release: the notes say what was tested and what was not run, on less than a page", "passed: python, lean." in notes and "x: NOT RUN here" in notes and len(notes.split()) < 400, notes)
    ok("release: a folder that is there is not written over", release()[0] == 1)


def no_answer(top):
    """A broker that goes away in the middle: until 27 Dec 2026 the person got a Python traceback."""
    where = top + "/gone.sock"
    with socket.socket(socket.AF_UNIX) as s:
        s.bind(where)
        s.listen()

        def hang_up():
            conn = s.accept()[0]
            conn.recv(1000)
            conn.close()
        threading.Thread(target=hang_up, daemon=True).start()
        rc, said = run(sys.executable, "-B", ROOT + "/command/uncode.py", "pending", "--socket", where)
    ok("a broker that goes away before it answers is told in a line", rc == 1 and said.startswith("refused: the broker went away") and said.count("\n") == 1, said)


def a_call_that_ends(top):
    """At first status counted a call that ended while it looked as left started: with 8 callers at once, a false alarm in 2 of 8 looks."""
    b, end = operate.broker, threading.Event()
    s = types.SimpleNamespace(LOG=top + "/busy.json", STARTED=top + "/busy", HIDE=[], AGENTS={1: "agent:a"}, PEOPLE={}, RULES={"free": {"approval": False, "approvers": []}},
                              TOOLS={"hold": {"fn": lambda args: end.wait(10), "rule": "free"}})
    one, running = b.Broker(s), b.keeper.running
    call = threading.Thread(target=one.handle, args=(1, b'{"op": "call", "tool": "hold", "args": {}, "key": "k"}'))
    call.start()
    soon(lambda: one.status("", {})["running"] == 1)

    def ends_first(*args):
        end.set()
        call.join()
        return running(*args)
    b.keeper.running = ends_first
    try:
        told = one.status("", {})
    finally:
        b.keeper.running = running
    ok("status: a call that ends while it looks is not left started", told["left"] == 0, told)


def slips():
    """At first a misspelt option was not named: the whole help came, and for some commands that of broker.py."""
    def uncode(*args):
        return run(sys.executable, "-B", ROOT + "/command/uncode.py", *args)
    commands = re.findall("^  uncode ([a-z-]+)", uncode("help")[1], re.M)
    told = {what: uncode(what, "--foo", "x") for what in commands}
    ok("a misspelt option is named in one line, for every command", len(commands) > 12 and all(rc == 2 and "no option --foo" in said and said.count("\n") == 1 for rc, said in told.values()), told)
    told = [uncode(*args) for args in (("approve", "1a2b3c"), ("approve", "--key", "x"), ("resolve", "1a2b3c"), ("pending", "x"), ("copy", "x", "--socket"), ("nothing",))]
    ok("and so is what is missing or too much", all(rc == 2 and said.startswith("uncode") and said.count("\n") == 1 for rc, said in told), told)
    told = {what: (uncode(what, "--help"), uncode(what, "-h")) for what in commands}  # until 27 Dec 2026: there is no option --help
    ok("--help after a command shows how to write that one", all(long == short and long[0] == 0 and f"  uncode {what}" in long[1] and long[1].count("  uncode ") == 1 for what, (long, short) in told.items()), told)


def pages(top):
    """What the README shows is what the demo says, and verify names the record that does not fit."""
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as fh:
        text = fh.read()
    typed = re.search(r"^python3 uncode\.it/(command/uncode\.py) (demo)$", text, re.M)
    rc, said = run(sys.executable, "-B", os.path.join(ROOT, *typed.group(1).split("/")), typed.group(2)) if typed else (1, "the README has no demo to type")
    ok("the README shows what its demo says, line by line", rc == 0 and said.split("\n\n")[0] in [block.strip() for kind, block in re.findall(r"^```(\w*)\n(.*?)^```$", text, re.M | re.S) if not kind], said)
    # a checkout as it is cloned, without `npm ci`; until 27 Dec 2026 this example went to the network for a program there
    os.makedirs(top + "/clone/examples/first-payment")
    shutil.copy(ROOT + "/examples/first-payment/run.sh", top + "/clone/examples/first-payment")
    rc, said = run("bash", top + "/clone/examples/first-payment/run.sh", "typescript", env={**os.environ, "npm_config_offline": "true"})
    ok("an example leaves TypeScript out before npm ci, and does not say that all passed", rc == 2 and said.startswith("typescript skipped: ") and "npm ci" in said and "PASSED" not in said, said)
    keeper = operate.broker.keeper
    log, rules = top + "/verify-log.json", {"free": {"approval": False}}
    keeper.open_log(log)
    box = operate.broker.box.toolbox(log, rules, "agent:a", {"rate": {"fn": lambda args: 1, "rule": "free"}})
    for n in range(3):
        box.call("rate", {"n": n}, key=f"k{n}")
    with open(top + "/verify-rules.json", "w") as fh:
        json.dump(rules, fh)
    with open(log) as fh:
        text = fh.read()
    with open(log, "w") as fh:
        fh.write(text.replace('"n": 1', '"n": 7'))
    rc, said = run(sys.executable, "-B", ROOT + "/command/uncode.py", "verify", log, top + "/verify-rules.json")
    ok("verify says which record does not fit", rc == 1 and said == "refused: broken link (record 3, counted from 0)\n", said)


def the_notice(top):
    """The thread of NOTIFY, with a second in the place of the five minutes and three in that of the thirty seconds."""
    b, pids, told = operate.broker, top + "/pids", top + "/told"
    b.NOTICE_GAP, b.NOTICE_TIME = 1.0, 3.0
    s = types.SimpleNamespace(LOG=top + "/notice.json", STARTED=top + "/started", HIDE=["4711"], AGENTS={1: "agent:a"}, PEOPLE={}, RULES={"m": {"approval": True, "approvers": ["person:ana"]}},
                              TOOLS={"pay-4711": {"fn": print, "rule": "m"}}, NOTIFY=["/bin/sh", "-c", f"echo $$ >> {pids}; sleep 1000"])

    def lines(path):
        if not os.path.exists(path):
            return []
        with open(path) as fh:
            return fh.read().splitlines()

    def call(on, key):
        return on.handle(1, json.dumps({"op": "call", "tool": "pay-4711", "args": {}, "key": key}).encode())["id"][:12]
    one, said = b.Broker(s), io.StringIO()
    with contextlib.redirect_stderr(said):
        threading.Thread(target=one.tell, daemon=True).start()
        ids = [call(one, "k")]
        soon(lambda: lines(pids))
        ids += [call(one, f"k{n}") for n in range(5)]
        ok("notice: calls are answered while the command hangs", len(lines(pids)) == 1 and lives(lines(pids)[0]), lines(pids))
        ok("notice: it is stopped, the broker says so, and it is tried again", soon(lambda: len(lines(pids)) > 1) and "longer than 3 seconds" in said.getvalue(), said.getvalue())
        ok("notice: with all that it had started", not lives(lines(pids)[0]))
        s.NOTIFY = ["/bin/sh", "-c", f"cat >> {told}; echo END >> {told}"]
        ok("notice: what failed is told once it works", soon(lambda: all(any(i in line for line in lines(told)) for i in ids)), lines(told))
        ok("notice: a text of HIDE is taken out", "pay-[hidden] for agent:a" in "".join(lines(told)) and "4711" not in "".join(lines(told)), lines(told))
        time.sleep(1.2)
        before, begun = lines(told).count("END"), time.monotonic()
        while time.monotonic() - begun < 3:
            ids.append(call(one, f"more{len(ids)}")) if len(ids) < 40 else time.sleep(0.1)
        soon(lambda: ids[-1] in "".join(lines(told)) or "..." in lines(told))
        sent, spent = lines(told).count("END") - before, time.monotonic() - begun
        ok("notice: an agent that asks without end brings one in each time, and no more", 1 <= sent <= spent + 1, (sent, spent))
        b.NOTICE_GAP = 4.0
        two, before = b.Broker(s), len(lines(told))
        threading.Thread(target=two.tell, daemon=True).start()
        time.sleep(0.5)
        ok("notice: a broker that starts again does not tell at once what waited", len(lines(told)) == before, lines(told)[before:])
        ok("notice: but after that time", soon(lambda: len(lines(told)) > before), "no notice came")
    s.NOTIFY = ["/bin/true"]


def everything():
    """All that setup made, as it stands: whose, which mode, when and what."""
    out = {}
    for place in filter(os.path.lexists, PLACES):
        for path in [place, *(os.path.join(at, name) for at, folders, names in os.walk(place) for name in folders + names)]:
            if path == operate.OUTPUT:  # what the broker says, which systemd keeps elsewhere
                continue
            st = os.lstat(path)
            data = b""
            if os.path.isfile(path):
                with open(path, "rb") as fh:
                    data = fh.read()
            out[path] = (st.st_uid, st.st_mode, st.st_mtime_ns, data)
    return out


def take_away():
    """Remove all that this test made on this machine."""
    if SERVICE == "systemd":
        subprocess.run(["systemctl", "disable", "--now", "uncode-broker"], stderr=subprocess.DEVNULL)
    elif SERVICE:
        subprocess.run(["launchctl", "bootout", THIS], stderr=subprocess.DEVNULL)
        soon(lambda: run("launchctl", "print", THIS)[0] != 0)
    for place in (*PLACES, *(place + operate.HALF for place in PLACES), SUDOERS):
        shutil.rmtree(place, ignore_errors=True) if os.path.isdir(place) else os.path.lexists(place) and os.remove(place)
    if SERVICE == "systemd":
        subprocess.run(["systemctl", "daemon-reload"])
    for name in filter(there, (BOT, USER)):
        drop_user(name)
    shutil.rmtree(HOME, ignore_errors=True)


def types_a_yes(top, key):
    """An agent that is started with sudo -u from the person's terminal, and types the person's yes into it."""
    with open(SUDOERS, "w") as fh:  # as a sudo before 1.9.14 is without being told
        fh.write(f"Defaults !use_pty\n{ANA} ALL=({BOT}) NOPASSWD: ALL\n{ANA} ALL=(root) NOPASSWD: {operate.COMMAND} as {BOT}\n")
    os.chmod(SUDOERS, 0o440)
    for name, text in (("terminal.py", TERMINAL), ("keyboard.py", KEYBOARD)):
        with open(f"{top}/{name}", "w") as fh:
            fh.write(text)
        os.chmod(f"{top}/{name}", 0o644)

    def asks(name):
        rc, said = run(PYTHON, "-c", "import sys; sys.path.insert(0, '/opt/uncode/_tree/broker'); from agent import Broker; b = Broker(); "
                       "print(b.call('pay', {'to': 'acme', 'euros': 5}, key=sys.argv[1])['id'][:12])", name, by=BOT)
        return said.strip()

    def tried(name):
        """The two terminals, whether the yes was signed, and what the screen showed."""
        said = run(PYTHON, top + "/terminal.py", ANA, "echo mine: $(tty)", f"echo bot: $(sudo -n -u {BOT} tty)",
                   f"sudo -n -u {BOT} {PYTHON} {top}/keyboard.py 'uncode approve {asks(name)} --key {key} --yes'")[1]
        return [re.findall(rf"^{who}: (/dev/\S+)", said, re.M) for who in ("mine", "bot")], "signed: approve" in said, said
    with open(operate.SUDOERS) as fh:
        ours = fh.read()
    ok("check of root tries which terminal sudo gives the agent, and finds nothing unsafe", run("uncode", "check")[0] == 0 and "nothing unsafe" in run("uncode", "check")[1], run("uncode", "check"))
    with open(operate.SUDOERS, "w") as fh:
        fh.write("# nothing\n")
    (mine, bots), signed, said = tried("typed-1")
    print(f"     without setup's line for sudo the agent signs for the person here: {'yes' if signed else 'no'}")
    rc, words = run("uncode", "check")
    ok("without setup's line check says that the agent gets the person's terminal", mine and mine == bots and rc == 1 and f"sudo gives {BOT} the terminal of whoever starts it" in words, (said, words))
    rc, words = run("uncode", "as", BOT, input="echo it runs\n")
    ok("and uncode as starts nothing there", rc == 1 and f"sudo gives {BOT} the terminal of whoever starts it" in words and "it runs" not in words, words)
    rc, words = run("uncode", "setup", "--dry-run")
    with open(operate.SUDOERS) as fh:
        ok("setup --dry-run says that it would write the line again, and does not", rc == 0 and f"would make  {operate.SUDOERS}" in words and fh.read() == "# nothing\n", words)
    rc, words = run("uncode", "setup")
    with open(operate.SUDOERS) as fh:
        ok("setup writes the line again", rc == 0 and fh.read() == ours and f"making  {operate.SUDOERS}" in words, words)
    (mine, bots), signed, said = tried("typed-2")
    ok("with it the agent has a terminal of its own", mine and bots and mine != bots, said)
    ok("and what it types does not reach the person's: " + "".join(re.findall("^bot typed.*", said, re.M)), "bot typed" in said and not signed, said)
    said = run(PYTHON, top + "/terminal.py", ANA, "echo mine: $(tty)", f"sudo -n {operate.COMMAND} as {BOT}", "echo bot: $(tty)",
               f"{PYTHON} {top}/keyboard.py 'uncode approve {asks('typed-3')} --key {key}'", "echo $(id -un) in $(pwd) finds $(command -v uncode)", "exit", "echo back: $(id -un)")[1]
    mine, bots = (re.findall(rf"^{who}: (/dev/\S+)", said, re.M) for who in ("mine", "bot"))
    ok("sudo uncode as gives the agent's user a shell at home, in a terminal of its own", mine and bots and mine != bots and f"{BOT} in {HOME} finds {operate.COMMAND}" in said and f"back: {ANA}" in said, said)
    ok("and what it types there signs nothing", "bot typed" in said and "signed: approve" not in said, said)
    told = [run("uncode", "as", BOT, by=ANA)[1], run("uncode", "as", "nobody-here")[1]]
    ok("uncode as says that it needs root, and names a user that is not there", "with sudo" in told[0] and "no user 'nobody-here'" in told[1], told)
    late = "/etc/sudoers.d/zz-uncode-test"
    try:
        with open(late, "w") as fh:
            fh.write("Defaults !use_pty\n")
        rc, words = run("uncode", "check")
        ok("check sees also when a later file of sudo's undoes the line", rc == 1 and "says !use_pty" in words, words)
        rc, words = run("uncode", "setup")
        ok("and setup says so, and ends with 1", rc == 1 and "says !use_pty" in words, words)
    finally:
        os.remove(late)
        os.remove(SUDOERS)
    for name in ("typed-1", "typed-2", "typed-3"):  # one that was signed runs now, one that waits gets a no, and nothing is left for what comes after
        run("uncode", "deny", asks(name), "--key", key, by=ANA)
    ok("nothing of this is left waiting", run("uncode", "pending", by=ANA)[1].count("typed-") == 0, run("uncode", "pending", by=ANA)[1])


def opens_a_script(top):
    """On a Mac: whether a script that the agent opens, or a job that it gives to launchd, runs as the person who is
    logged in at the screen. Both did when the agent was started with sudo -iu alone (27 Dec 2026)."""
    person = pwd.getpwuid(os.stat("/dev/console").st_uid)
    if person.pw_uid == 0:
        not_run("a script that the agent opens", "nobody is logged in at the screen")
        return
    who, script = top + "/who", top + "/open-me.command"
    os.mkdir(who)
    os.chmod(who, 0o777)
    with open(script, "w") as fh:
        fh.write(f"#!/bin/sh\nid -un > {who}/opened-$$\n")
    os.chmod(script, 0o755)
    tries = f"""echo "login of $(launchctl manageruid)"
open {script}
launchctl submit -l it.uncode.test -- /bin/sh -c 'id -un > {who}/job; sleep 60'
osascript -e 'the clipboard' > {who}/clipboard 2>/dev/null && echo "bot read the clipboard"
"""

    def ran_as():
        soon(lambda: len(os.listdir(who)) > 2, 12)
        out = {}
        for name in os.listdir(who):
            with open(f"{who}/{name}") as fh:
                out[name.split("-")[0]] = fh.read().strip()
            os.remove(f"{who}/{name}")
        for domain in ("gui", "user"):
            for uid in (person.pw_uid, pwd.getpwnam(BOT).pw_uid):
                run("launchctl", "bootout", f"{domain}/{uid}/it.uncode.test")
        out.pop("clipboard", None)
        return out
    said, got = run("sudo", "-iu", BOT, input=tries)[1], ran_as()
    ok(f"with sudo -iu alone, what the agent opens runs as the person at the screen, which this test has to see: {got}", person.pw_name in got.values(), (said, got))
    rc, said = run("uncode", "as", BOT, input=tries)
    got = ran_as()
    ok(f"started with uncode as it opens nothing as the person, gives launchd no job there and does not read the clipboard: {got}",
       f"login of {pwd.getpwnam(BOT).pw_uid}" in said and set(got.values()) <= {BOT} and "bot read" not in said, (said, got))


def operates(top):
    home, venv, notices = top + "/ana", top + "/venv", operate.STATE + "/notices"
    add_user(ANA, home)
    if MAC:  # where macOS puts every person, and where the broker's user and the agent are not
        subprocess.run(["dscl", ".", "-create", f"/Users/{ANA}", "PrimaryGroupID", "20"], check=True)
        soon(lambda: pwd.getpwnam(ANA).pw_gid == 20)
    ana = pwd.getpwnam(ANA)
    for folder in (home, home + "/tmp"):
        os.mkdir(folder, 0o700)
        os.chown(folder, ana.pw_uid, ana.pw_gid)
    subprocess.run([sys.executable if MAC else PYTHON, "-m", "venv", venv], check=True)
    package.OUT = top + "/wheel"
    subprocess.run([venv + "/bin/pip", "install", "--quiet", "--no-index", "--no-deps", package.build()[1]], check=True)
    mine, key = venv + "/bin/uncode", home + "/approver.key"

    rc, said = run(mine, "demo", by=ANA, env={"TMPDIR": home + "/tmp"})
    ok("demo: as an ordinary user, one payment from asking to checking", rc == 0 and [line.rsplit("  ")[-1].strip()[-40:].split(": ")[-1] for line in said.splitlines()[:6]] == list("001111")
       and [word in line for word, line in zip(("waiting", "allowed", "done", "done", "ok", "refused"), said.splitlines())] == [True] * 6, said)
    ok("demo: it leaves nothing", os.listdir(home + "/tmp") == [])

    rc, said = run(mine, "keygen", key, by=ANA)
    public = said.split("public key: ")[-1].strip()

    def setup(*options, by=None, **more):
        return run(mine, "setup", *options, by=by, **more)
    first = ("--agent", BOT, "--person", ANA, "--key", public)
    staff = grp.getgrnam("staff").gr_gid

    def refused(name, words, *options, by=None):
        rc, said = setup(*options, by=by)
        ok(f"setup refuses {name}, and makes nothing", rc == 1 and words in said and not any(map(os.path.lexists, PLACES)) and not there(BOT) and not there(USER), said)
    refused("to run without root", "with sudo", *first, by=ANA)
    refused("to begin without a person and a key", "the first time it needs", "--agent", BOT)
    refused("a key that is none", "not a public key", *first[:-1], "PUBLIC")
    refused("a person that this system does not have", "no user", "--agent", BOT, "--person", "nobody-here", "--key", public)
    refused("one user as agent and person", "a user each", "--agent", ANA, *first[2:])
    refused("an agent that is root", "may not be root", "--agent", "root", *first[2:])
    refused("the broker's own user as the agent", "a user each", "--agent", USER, *first[2:])
    refused("an agent called as a group that is there", "a group called staff is there" if MAC else "staff", "--agent", "staff", *first[2:])
    ok("and leaves that group as it was", grp.getgrnam("staff").gr_gid == staff, grp.getgrnam("staff"))
    if MAC:
        refused("a name that is none for a user", "cannot be the name", "--agent", "Bot/two", *first[2:])
    admins = "admin" if MAC else "sudo"
    add_user(BOT, HOME, admins)
    rc, said = setup(*first)
    ok("setup refuses an agent that can become root", rc == 1 and f"group {admins}" in said and not any(map(os.path.lexists, PLACES)), said)
    drop_user(BOT)
    add_user(BOT, HOME)
    if shutil.which("sudo"):
        with open(SUDOERS, "w") as fh:
            fh.write(f"{BOT} ALL=({ANA}) NOPASSWD: /bin/true\n")
        rc, said = setup(*first)
        ok("setup refuses an agent that sudo lets run anything", rc == 1 and "sudo -l -U" in said and not any(map(os.path.lexists, PLACES)), said)
        os.remove(SUDOERS)
    else:
        not_run("the look at sudo", "it is not installed here")
    drop_user(BOT)

    rc, said = setup("--dry-run", *first)
    ok("setup --dry-run says each thing and makes nothing", rc == 0 and all(place in said for place in PLACES if SERVICE or place != operate.UNIT) and "making" not in said
       and not any(map(os.path.lexists, PLACES)) and not there(BOT) and not there(USER), said)
    want = {operate.CODE: ("root", "0o755"), operate.COMMAND: ("root", "0o755"), operate.UNIT: ("root", "0o644"), operate.STATE: (USER, "0o700"), operate.RECORD: (USER, "0o700"),
            operate.RUN: (USER, "0o755"), operate.SETUP: (USER, "0o600"), operate.SUDOERS: ("root", "0o440")}
    if operate.SUDOERS not in PLACES:
        del want[operate.SUDOERS]
    if not SERVICE:
        del want[operate.UNIT]

    def whose():
        return {place: (pwd.getpwuid(os.stat(place).st_uid).pw_name, oct(os.stat(place).st_mode & 0o777)) for place in (*PLACES, operate.SETUP) if os.path.exists(place)}

    def half_made():
        return [place for place in (*(place + operate.HALF for place in (*PLACES, operate.SETUP)), operate.CODE + ".new", operate.CODE + ".old") if os.path.lexists(place)]
    # A setup that was stopped left an empty file or a folder of root at first, and the next one said that all was there.
    ends, said = [], ""
    while not ends or ends[-1] == -signal.SIGKILL and len(ends) < 10:  # each does one thing more
        rc, said = run(venv + "/bin/python", "-Bc", KILLED, "os.chown", "2" if ends else "1", "setup", *first)
        ends.append(rc)
    ok("setup killed before each file and folder is given its owner, and run again, makes all of them", ends == [-signal.SIGKILL] * (len(want) - 1) + [0] and whose() == want and not half_made(),
       (ends, whose(), half_made(), said))
    ok("and check has nothing to say", run("uncode", "check", by=USER)[0] == 0, run("uncode", "check", by=USER))
    take_away()
    if MAC:  # where a user is made in many steps
        ends = []
        while len(ends) < 30 and ends[-1:] in ([], [-signal.SIGKILL]):
            rc, said = run(venv + "/bin/python", "-Bc", KILLED, "dscl", str(len(ends) + 1), "setup", *first)
            ends.append(rc)
        ids = [(pwd.getpwnam(name).pw_uid, pwd.getpwnam(name).pw_gid, grp.getgrnam(name).gr_gid) for name in (BOT, USER) if there(name)]
        ok("setup killed before each step of making a user, and run again, makes each once", len(ends) > 10 and ends[-1] == 0 and len(ids) == 2 and all(len(set(i)) == 1 for i in ids) and whose() == want, (ends, ids, said))
        take_away()
    mounts = not MAC and run("unshare", "--mount", "mount", "-t", "tmpfs", "none", "/mnt")[0] == 0
    if MAC:
        was = os.stat("/opt").st_mode & 0o7777
        os.chmod("/opt", 0o777)
        rc, said = setup(*first)
        os.chmod("/opt", was)
        ok("setup refuses to put its code where others can write, and makes nothing", rc == 1 and "others may write to /opt" in said and not any(map(os.path.lexists, PLACES)) and not there(BOT) and not there(USER), said)
    if mounts:
        rc, said = run("unshare", "--mount", "sh", "-c", 'mount -t tmpfs -o mode=777 none /opt && "$@"', "sh", mine, "setup", *first)
        ok("setup refuses to put its code where others can write, and makes nothing", rc == 1 and "others may write to /opt" in said and not any(map(os.path.lexists, PLACES)) and not there(BOT) and not there(USER), said)
        everyone = "import os, struct; os.setxattr('/opt', 'system.posix_acl_default', struct.pack('<I', 2) + b''.join(struct.pack('<HHI', who, 7, 2**32 - 1) for who in (1, 4, 32)))"
        rc, said = run("unshare", "--mount", "sh", "-c", 'mount -t tmpfs none /opt && chmod 755 /opt && { [ ! -d /run/systemd ] || mount -t tmpfs none /run/systemd; } && "$0" -c "$1" && mkdir /opt/open && shift && "$@"; echo "exit $?"; find /opt -perm /022',
                       PYTHON, everyone, mine, "setup", *first)  # no service: systemd does not see this /opt. On GitHub the Python of this test is in the other
        ok("setup keeps its code closed where a default ACL opens all that is new", "nothing unsafe" in said and said.endswith("exit 0\n/opt/open\n"), said)
        take_away()
        rc, said = run("unshare", "--mount", "sh", "-c", """mount -t tmpfs -o size=4k,mode=755 none /usr/local/bin && head -c 4096 /dev/zero > /usr/local/bin/full
"$@"; echo "first $?"; rm /usr/local/bin/full; "$@"; echo "then $?"; cat /usr/local/bin/uncode""", "sh", mine, "setup", *first)
        ok("setup without room for a file says so, and makes it when there is", f"{operate.COMMAND} could not be made: No space left on device\nfirst 1" in said and "then 0\n#!/bin/sh" in said and not half_made(), said)
        take_away()
    else:
        not_run("a full disk", "this system does not let the test mount one", not MAC)

    rc, said = setup(*first, umask=0o077)
    ok("setup makes them, also where files of root are closed to others", rc == 0 and "nothing unsafe" in said, said)
    modes = whose()
    ok("whose they are, and who may open them", modes == want, modes)
    st = os.stat(HOME)
    ok("the agent has a home, and no word to log in with", (st.st_uid, st.st_gid) == (pwd.getpwnam(BOT).pw_uid, pwd.getpwnam(BOT).pw_gid) and pwd.getpwnam(BOT).pw_gid != 20, st)
    if MAC:
        text = run("dscl", ".", "-read", f"/Users/{BOT}")[1]
        ok("macOS keeps no password for it, and does not show it where people log in", "AuthenticationAuthority" not in text and "Password: *" in text and "IsHidden: 1" in text, text)
        ok("the service runs on Apple's Python, which only root can change, and not on the one of this test", PYTHON in open(operate.COMMAND).read() and os.path.realpath(PYTHON) != os.path.realpath(sys.executable), PYTHON)
    with open(operate.CODE + "/_tree/OPERATE.md") as fh:
        links = {link.split("#")[0] for link in re.findall(r"\]\(([^)]+)\)", fh.read()) if "://" not in link}
    ok("every page that the installed OPERATE.md links to is there", links and all(os.path.exists(f"{operate.CODE}/_tree/{link}") for link in links), links)
    odd = [path for path, (uid, mode, _, _) in everything().items() if path.startswith(operate.CODE) and (uid != 0 or mode & 0o022 or not mode & 0o004)]
    ok("everyone can read the code, and only root can change it", not odd, odd)

    # the service, or what stands in for it here
    stand_in, heard = [], [""]

    def loaded():
        return run("launchctl", "print", THIS)[0] == 0

    def start(**env):
        if SERVICE == "systemd":
            run("systemctl", "restart", "uncode-broker")
        elif SERVICE:
            run("launchctl", "kickstart", "-k", THIS) if loaded() else operate.load()
        else:
            who = pwd.getpwnam(USER)
            with open(top + "/broker.out", "a") as out:
                stand_in.append(subprocess.Popen([operate.COMMAND, "serve"], stdout=out, stderr=out, cwd="/", user=who.pw_uid, group=who.pw_gid, extra_groups=[], env={"PATH": os.defpath, **env}))
        ok("the broker answers", soon(lambda: operate.broker.answers(operate.SOCKET), 30), broker_said())

    def broker_said():
        if SERVICE == "systemd":
            return run("journalctl", "-u", "uncode-broker", "--no-pager", "-o", "cat")[1]
        if SERVICE:
            if os.path.exists(operate.OUTPUT):
                with open(operate.OUTPUT) as fh:
                    heard[0] = fh.read()
            return heard[0]
        with open(top + "/broker.out") as fh:
            return fh.read()

    def pid():
        if SERVICE == "systemd":
            return int(run("systemctl", "show", "--property", "MainPID", "--value", "uncode-broker")[1])
        if SERVICE:
            return int((re.findall(r"^\tpid = (\d+)", run("launchctl", "print", THIS)[1], re.M) or [0])[0])
        return stand_in[-1].pid

    def stop(how=signal.SIGTERM):
        if SERVICE == "systemd" and how == signal.SIGTERM:
            run("systemctl", "stop", "uncode-broker")
        elif SERVICE and how == signal.SIGTERM:
            run("launchctl", "bootout", THIS)
            soon(lambda: not loaded())
        else:
            os.kill(pid(), how)
        while stand_in:
            stand_in.pop().wait()
    try:
        if not SERVICE:
            start()
        before = everything()
        for options in (first, ()):
            rc, said = setup(*options)
            ok(f"setup run again {'as before' if options else 'without a word'} changes nothing", rc == 0 and "nothing was changed" in said and "making" not in said and everything() == before, said)
        rc, said = setup(*first[:-1], run(mine, "keygen", home + "/other.key", by=ANA)[1].split("public key: ")[-1].strip())
        ok("setup does not write another key into a setup that is there", rc == 1 and "never written over" in said and everything() == before, said)
        rc, said = setup("--agent", ANA, "--person", BOT, "--key", public)
        ok("nor does it take the agent for the person", rc == 1 and "never written over" in said and everything() == before, said)
        for place in (operate.STATE, operate.RECORD, operate.RUN):
            os.chown(place, 0, 0)
            os.chmod(place, 0o755)
            rc, said = setup()
            ok(f"check, and so setup, says that {place} is not of the broker's user", rc == 1 and f"write to {os.path.realpath(place)}, which belongs to root. chown {USER}: {os.path.realpath(place)}" in said, said)
            shutil.chown(place, USER, USER)
            os.chmod(place, int(modes[place][1], 8))

        def status(by=ANA):
            return run("uncode", "status", by=by)
        ok("status: 0 when nothing waits, for the person and for the broker's user", [status()[0], status(USER)[0]] == [0, 0], status())
        ok("status: not for the agent, nor for a stranger", [status(BOT)[0], status("nobody")[0]] == [2, 2] and "stamp" not in status(BOT)[1], status(BOT))

        # the person puts in a tool and a command for the notices
        script = operate.STATE + "/tell.sh"
        with open(operate.SETUP) as fh:
            text = fh.read()
        text = text.replace('PASSWORD = "not a real password"', f'PASSWORD = {SECRET!r}') + f"""
import time
TOOLS["slow"] = {{"fn": lambda args: time.sleep(60), "rule": "free"}}
NOTIFY = [{script!r}]
"""

        def put(path, content, mode):
            with open(path, "w") as fh:
                fh.write(content)
            shutil.chown(path, USER, USER)
            os.chmod(path, mode)

        def notes():
            if not os.path.exists(notices):
                return []
            with open(notices) as fh:
                return fh.read().split("END\n")[:-1]
        put(script, f"#!/bin/sh\n(cat; env; echo END) >> {notices}\n", 0o700)
        put(operate.SETUP, text, 0o600)
        for slip in (f'PASSWORD = "{SECRET}', f"PASSWORD = {SECRET}", f'PASSWORD = "\\-{SECRET}"'):  # no end, no quotes, and a warning of Python
            if MAC and "\\" in slip:
                continue  # Apple's Python is 3.9, which does not warn of it
            put(operate.SETUP, text.replace(f"PASSWORD = {SECRET!r}", slip), 0o600)
            at = text[:text.index("PASSWORD = ")].count("\n") + 1
            told = [run("uncode", what, by=USER)[1] for what in ("check", "serve", "accept-log")] + [setup()[1]]
            ok(f"a slip in the line of the password is told by its line number: {slip}", all(f"line {at}" in said and "bank" not in said and "4711" not in said for said in told)
               and ("\\" in slip or told[0].count("\n") == 1), told)
        for name, notify, words in (("a command without its path", '["tell.sh"]', "whole path"), ("a function", "print", "must be a list"), ("a command that is not there", '["/nowhere/x"]', "is missing"),
                                    ("a password in its arguments", f'["/bin/echo", "x{SECRET}"]', "HIDE"), ("a file that the broker cannot run", '["/etc/passwd"]', "cannot run"),
                                    ("a script of the agent", f'["/bin/sh", "{HOME}/x.sh"]', "belongs to user")):
            if HOME in notify:
                with open(f"{HOME}/x.sh", "w") as fh:
                    fh.write("exit 0")
                shutil.chown(f"{HOME}/x.sh", BOT)
            put(operate.SETUP, text + f"NOTIFY = {notify}\n", 0o600)
            rc, said = run("uncode", "check", by=USER)
            ok(f"check refuses as NOTIFY {name}", rc == 1 and words in said, said)
        put(operate.SETUP, text, 0o600)
        stop()
        ok("status: 2 when no broker runs", status()[0] == 2 and "no broker answers" in status()[1], status())
        start(BANK=SECRET)

        def ask(tool, args, name):
            """The agent asks through the tool server, as a model would."""
            m = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": {"args": args, "key": name}}}
            return run("uncode", "mcp", by=BOT, input=json.dumps(m) + "\n")[1]
        said = ask("pay", {"to": "CALL ME AT ONCE", "euros": 80}, "invoice-1")
        ok("the agent asks through uncode mcp, and waits", "waits for a person" in said, said)
        ok("the notice comes at once", soon(notes), broker_said())
        rid = run("uncode", "pending", by=ANA)[1][:12]
        told = notes()[0] if notes() else ""
        ok("it says who asks for which tool, and which request", f"{rid}  pay for agent:{BOT}" in told, told)
        ok("it has no word of the agent, no password and nothing of the broker's environment", not any(w in told for w in ("CALL", "invoice", SECRET, "BANK")), told)
        for n in range(2, 12):
            ask("pay", {"to": "acme", "euros": n}, f"invoice-{n}")
        time.sleep(1)
        ok("ten more requests bring no second notice within the five minutes", len(notes()) == 1, notes())
        rc, said = status()
        ok("status: 1 while requests wait, how many and for how long", rc == 1 and re.search(r"waiting +11, the oldest for 0 h 0 min", said), said)
        rc, said = run("uncode", "approve", rid, "--key", key, "--yes", by=ANA)
        said = ask("pay", {"to": "CALL ME AT ONCE", "euros": 80}, "invoice-1") + ask("pay", {"to": "CALL ME AT ONCE", "euros": 80}, "invoice-1")
        with open(operate.STATE + "/paid.txt") as fh:
            paid = fh.read()
        ok("a signed yes, and the example tool pays once", said.count("Done") == 2 and len(paid.splitlines()) == 1, said + paid)
        for line in run("uncode", "pending", by=ANA)[1].splitlines():
            if line.endswith("  waiting"):
                run("uncode", "deny", line[:12], "--key", key, by=ANA)

        # whoever tried the examples first and then puts rules of their own in the place of theirs
        put(operate.SETUP, text.replace('"money"', '"refunds"'), 0o600)
        rc, said = run("uncode", "check", by=USER)
        ok("check names the rule that was used and is gone, and both ways out", rc == 1 and all(w in said for w in ("the rule 'money'", "put it back as it was", "give LOG and STARTED new names")), said)
        put(operate.SETUP, text.replace('"money"', '"refunds"').replace('/log.json"', '/log-2.json"').replace('/calls"', '/calls-2"'), 0o600)
        rc, said = run("uncode", "check", by=USER)
        ok("and with new names for LOG and STARTED it has nothing to say", rc == 0 and "nothing unsafe" in said, said)
        put(operate.SETUP, text, 0o600)
        told = [run("uncode", "pending", by=BOT)[1], run("uncode", "pending")[1], run("uncode", "mcp", by=ANA, input='{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}\n')[1]]
        ok("a person's command, typed as the agent, as root, and the agent's typed as a person: each is told whose it is", f"this is for a person, and {BOT} is agent:{BOT} here" in told[0]
           and "root is not known here" in told[1] and "without sudo" in told[1] and f"this is for an agent, and {ANA} is person:{ANA} here" in told[2] and f"sudo uncode as {BOT}" in told[2], told)

        # a call that is cut short
        before, as_who = become(BOT)
        slow = subprocess.Popen([*before, "uncode", "mcp"], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, text=True, cwd="/", env={"PATH": "/usr/local/bin:/usr/bin:/bin"}, **as_who)
        slow.stdin.write('{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "slow", "arguments": {"args": {}, "key": "s"}}}\n')
        slow.stdin.close()
        ok("status: 0 while a call runs, and it says so", soon(lambda: "1 running now" in status()[1]) and status()[0] == 0, status())
        with open(operate.STATE + "/log.json") as fh:
            older = fh.read()
        killed = pid()
        os.kill(killed, signal.SIGSTOP)
        begun = time.monotonic()
        rc, said = status()
        ok("status: 2 within 20 seconds when the broker hangs", rc == 2 and time.monotonic() - begun < 20, (rc, said))
        stop(signal.SIGKILL)
        slow.wait()
        if SERVICE:
            ok(f"{SERVICE}: a broker that was killed comes back by itself", soon(lambda: pid() not in (0, killed) and operate.broker.answers(operate.SOCKET), 30), broker_said())
        else:
            start()
        rc, said = status()
        ok("status: 1 when a call was left started", rc == 1 and re.search("left started +1", said), said)
        rid = run("uncode", "pending", by=ANA)[1][:12]
        run("uncode", "resolve", rid, "--failed", "never left", by=ANA)
        ok("and 0 when a person has said how it ended", status()[0] == 0, status())

        # no room, and a lock that nobody will give back
        if mounts:
            who, keep = pwd.getpwnam(USER), top + "/keep"
            run("cp", "-a", operate.STATE, keep)
            run("mount", "-t", "tmpfs", "-o", f"size=1m,mode=700,uid={who.pw_uid},gid={who.pw_gid}", "none", operate.STATE)
            try:
                run("cp", "-a", keep + "/.", operate.STATE)
                told = [status()]
                run("dd", "if=/dev/zero", f"of={operate.STATE}/full", "bs=1k")
                told += [status(), ask("rate", {}, "no-room")]
                os.truncate(operate.STATE + "/full", os.path.getsize(operate.STATE + "/full") - 40960)
                told += [status()]
                os.remove(operate.STATE + "/full")
                told += [status()]
            finally:
                run("umount", operate.STATE)
            ok("status: 2 on a full disk, where a call is refused, and with too little room for the log", [told[n][0] for n in (0, 1, 3, 4)] == [0, 2, 2, 0]
               and all("No space left" in str(told[n]) for n in (1, 2, 3)), told)
        put(operate.STATE + "/log.json.lock", '{"pid": 1, "host": "a-container-that-is-gone"}', 0o600)
        rc, said = status()
        ok("status: 2 when the log is locked and nobody gives the lock back", rc == 2 and "locked" in said, said)
        os.remove(operate.STATE + "/log.json.lock")
        ok("status: and 0 without that lock", status()[0] == 0, status())

        # back up, and put back
        rc, said = run("uncode", "copy", home + "/log", by=ANA)
        head = said.split()[-1]
        ok("a copy of the log is for the person alone", [oct(os.stat(home + path).st_mode & 0o777) for path in ("/log", "/log/log.json", "/log/rules.json")] == ["0o700", "0o600", "0o600"])
        rc, said = run("uncode", "verify", home + "/log/log.json", home + "/log/rules.json", "--head", head, by=ANA)
        ok("a copy of the log, and its check", rc == 0 and head in said, said)
        ask("rate", {}, "rate-1")
        stop()
        with open(operate.STATE + "/log.json") as fh:
            newest = fh.read()
        run("install", "-o", USER, "-m", "600", home + "/log/log.json", operate.STATE)
        rc, said = run("uncode", "check", by=USER)
        ok("an older log put back is noticed, and check names what ran since", rc == 1 and "rate-1" in said, said)
        rc, said = run("uncode", "check", by=USER, cwd=home)
        ok("also from a folder that the broker's user may not read", rc == 1 and "rate-1" in said, said)
        put(operate.STATE + "/log.json", newest, 0o600)
        start()
        put(operate.STATE + "/log.json", older, 0o600)
        ok("status: 2 when the broker runs and would refuse every call", status()[0] == 2 and "older" in status()[1], status())
        put(operate.STATE + "/log.json", newest, 0o600)

        # an upgrade
        installed = run(venv + "/bin/python", "-c", "import uncode, os; print(os.path.dirname(uncode.__file__))")[1].strip()
        code = installed + "/_tree/broker/broker.py"

        def change(path, old, new):
            with open(path) as fh:
                was = fh.read()
            with open(path, "w") as fh:
                fh.write(was.replace(old, new, 1))
        change(installed + "/__init__.py", package.VERSION, "9.9.9")
        change(code, "    bad, me = [], os.getuid()\n", "    bad, me = ['this version wants more'], os.getuid()\n")
        before = everything()
        rc, said = setup()
        ok("an upgrade that finds something wrong changes nothing", rc == 1 and "wants more" in said and everything() == before and status()[0] == 0 and not os.path.exists(operate.CODE + ".new"), said)
        change(code, "['this version wants more']", "[]")
        before = everything()
        rc, said = setup("--dry-run")
        ok("an upgrade can be tried with --dry-run", rc == 0 and "would make" in said and everything() == before, said)
        was = pid()
        rc, said = setup()
        after = everything()
        ok("an upgrade replaces the code, and nothing else", rc == 0 and f"of 9.9.9 in place of that of {package.VERSION}" in said and b"9.9.9" in after[operate.CODE + "/__init__.py"][3]
           and {p: v[3] for p, v in after.items() if not p.startswith(operate.CODE)} == {p: v[3] for p, v in before.items() if not p.startswith(operate.CODE)}, said)
        if SERVICE:
            ok(f"{SERVICE}: the service runs the new code", pid() not in (0, was) and status()[0] == 0, status())
            change(installed + "/__init__.py", "9.9.9", "9.9.10")
            was = pid()
            ends = [run(venv + "/bin/python", "-Bc", KILLED, "'kickstart'" if MAC else "'restart'", "1", "setup")[0], pid(), setup()[0], pid()]
            ok(f"{SERVICE}: also when setup was killed before it could start the service again", ends[:3] == [-signal.SIGKILL, was, 0] and ends[3] not in (0, was) and status()[0] == 0, (was, ends))
        else:
            ok("without systemd setup says that the broker that runs keeps the old code", "After a change stop it first" in said, said)

        if operate.SUDOERS in PLACES and shutil.which("sudo"):
            types_a_yes(top, key)
        else:
            not_run("an agent that types into the person's terminal", "sudo is not installed here")

        unit = top + "/uncode-broker.service"
        with open(unit, "w") as fh:
            fh.write(operate.SERVICE.format(python=PYTHON))
        if shutil.which("systemd-analyze"):
            rc, said = run("systemd-analyze", "verify", unit)
            ok("systemd-analyze has nothing to say of the service", "uncode" not in said, said)
        if SERVICE == "launchd":
            rc, said = run("plutil", "-lint", operate.UNIT)
            ok("macOS has nothing to say of the service", rc == 0, said)
            with open(os.path.join(ROOT, "OPERATE.md")) as fh:
                page = fh.read().split("## On a Mac")[1]
            for_linux = dict(re.findall(r"^\| `(.+?)` \| `(.+?)`", page, re.M))  # what the page says to type here, typed
            restart, halt, begin, hear = (for_linux[f"sudo {words}"] for words in ("systemctl restart uncode-broker", "systemctl stop uncode-broker", "systemctl start uncode-broker", "journalctl -u uncode-broker"))
            was, ends = pid(), [run("sh", "-c", restart)]
            ok("the page: it starts again", soon(lambda: pid() not in (0, was) and status()[0] == 0, 30), ends)
            ends += [run("sh", "-c", halt)]
            ok("the page: it stops", soon(lambda: status()[0] == 2), ends)
            soon(lambda: not loaded())
            ends += [run("sh", "-c", begin)]
            ok("the page: it starts", soon(lambda: status()[0] == 0, 30), ends)
            ok("the page: what the broker said", "listening" in run("sh", "-c", hear)[1] and not any(rc for rc, _ in ends), ends)
            rc, said = run("sudo", "-e", operate.SETUP, env={"EDITOR": "/usr/bin/touch"})
            ok("the page: the setup can be edited, and stays the broker's", rc == 0 and whose()[operate.SETUP] == want[operate.SETUP], said)
            opens_a_script(top)
            m = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "rate", "arguments": {"args": {}, "key": "from-the-wrong-place"}}}
            said = run("uncode", "mcp", by=BOT, apart=False, input=json.dumps(m) + "\n")[1]
            ok("launchd: the broker refuses an agent that was started in the login of a person, and says how to start it", f"sudo uncode as {BOT}" in said and "1.08" not in said, said)
            st = os.stat("/usr/local/bin")
            print(f"     /usr/local/bin belongs to user {st.st_uid}, group {st.st_gid}, mode {st.st_mode & 0o7777:o}; macOS {run('sw_vers', '-productVersion')[1].strip()}, {os.uname().machine}, sudo {run('sudo', '-V')[1].split()[2]}, installed with Python {sys.version.split()[0]}")
            stop()
            ok("status: 2 when the service was stopped", status()[0] == 2, status())
            rc, said = setup()
            ok("launchd: setup starts a service that was stopped", rc == 0 and "making  the service start, now" in said and status()[0] == 0, said)
        elif SERVICE:
            stop()
            shutil.rmtree(operate.RUN)  # as a restart of the machine does
            rc, said = setup()
            ok("systemd: setup says of a stopped service that it is stopped", rc == 0 and "service is stopped" in said, said)
            shutil.rmtree(operate.RUN)
            start()
            ok("systemd: the service makes the folder of the socket again", modes[operate.RUN] == (USER, oct(os.stat(operate.RUN).st_mode & 0o777)) and status()[0] == 0, status())
        if SERVICE:
            with open(operate.UNIT, "a") as fh:
                fh.write("<!-- mine -->\n" if MAC else "# mine\n")
            rc, said = setup()
            ok(f"{SERVICE}: setup leaves a service that a person changed", rc == 0 and "left as it is: " + operate.UNIT in said, said)
            if MAC:
                ok("launchd: the service starts with the machine", f"path = {operate.UNIT}" in run("launchctl", "print", THIS)[1] and f'"{operate.LABEL}" => disabled' not in run("launchctl", "print-disabled", "system")[1], run("launchctl", "print", THIS))
            else:
                ok("systemd: the service starts with the machine", run("systemctl", "is-enabled", "uncode-broker")[1].strip() == "enabled")
            said_before = broker_said()
            with open(os.path.join(ROOT, "OPERATE.md")) as fh:
                steps = fh.read().split("### Take it away again" if MAC else "## Take away")[1].split("```bash\n")[1].split("```")[0].replace("sudo ", "")
            rc, said = run("bash", "-e", "-c", steps)
            ok(f"{SERVICE}: the steps under Take away leave nothing", rc == 0 and not any(map(os.path.lexists, PLACES)) and not there(USER) and not os.path.exists("/etc/systemd/system/multi-user.target.wants/uncode-broker.service") and "listening" in said_before, said)
        else:
            not_run("the service", "systemd is not process 1 here")
        ok("no password is in what the broker said", "listening" in broker_said() and "4711" not in broker_said(), broker_said())
    finally:
        for p in stand_in:
            p.kill()
            p.wait()


def main():
    top = tempfile.mkdtemp(prefix="operate-test-", dir="/tmp")
    os.chmod(top, 0o755)
    try:
        a_release(top)
        no_answer(top)
        a_call_that_ends(top)
        slips()
        pages(top)
        ok("the agent's file and the broker mean the same socket", agent.SOCKET == operate.SOCKET, agent.SOCKET)
        the_notice(top)
        if os.getuid() != 0:
            not_run("setup", "it needs root: sudo python3 -B broker/test_operate.py")
        elif any(map(os.path.lexists, PLACES)) or any(map(there, (ANA, BOT, USER))):
            not_run("setup", "this machine has an uncode already, and the test would remove it")
        else:
            try:
                operates(top)
            finally:
                take_away()
                if there(ANA):
                    drop_user(ANA)
    finally:
        shutil.rmtree(top, ignore_errors=True)
    print(f"\n{'FAIL' if failed else 'PASS'}  operate: {len(failed)} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
