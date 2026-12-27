#!/usr/bin/env python3
"""uncode: your agent asks, you say yes, and it is done once.

For you:
  uncode                       what waits for a yes
  uncode approve [ID]          read a request, then sign a yes      (deny [ID]: a no)
  uncode watch                 show each new request when it comes
  uncode status                whether the broker runs, and who you are to it
  uncode resolve ID done|failed WORDS    say how a call ended that was left started
  uncode copy FOLDER           the log and the rules, so that anyone can check them

For your agent:
  uncode mcp                   a tool server, over stdin and stdout: claude mcp add -s user uncode -- uncode mcp
  uncode ask                   what can be asked, for an agent that has a shell
  uncode ask TOOL KEY [JSON]   ask, and later see how it stands: the same KEY is the same call
                               (exit code 0: done, 3: waits for a yes, 1: anything else)

For whoever looks after the machine, with sudo:
  uncode check                 say what is wrong with the setup, and change nothing
  uncode restart               check the setup and, only when it is good, start the broker again with it
  uncode secret NAME           keep a password where only the broker can read it
  uncode key                   make your key for saying yes, and print its public half for the setup
  uncode accept-log            go on with an older log (read /opt/uncode/broker/UPKEEP.md first)
  uncode serve                 run the broker here, on a system without systemd or launchd
  uncode remove                take the program away and keep the log
"""
import getpass
import grp
import json
import os
import pty
import pwd
import re
import select
import shlex
import shutil
import subprocess
import sys
import time

VERSION = "0.2.0-rc.1"
HERE = os.path.dirname(os.path.realpath(__file__))
CODE = "/opt/uncode"                                # root's: the program
COMMAND = CODE + "/bin/uncode"
LINK = "/usr/local/bin/uncode"
STATE = "/var/lib/uncode"                           # the broker's, mode 700: the setup, the secrets and the log
SETUP, SECRETS, OUTPUT = STATE + "/setup.py", STATE + "/secrets", STATE + "/output.txt"
STARTED = "/var/lib/uncode-started"                 # the broker's own record: keep it out of a backup
DOOR = "/var/lib/uncode-socket"                     # where agent and person knock; a folder that a reboot leaves alone
SOCKET = DOOR + "/broker.sock"
ROOT_KEY = "/var/lib/uncode-key/person.key"         # the person's key when a yes is given with sudo; root's
SUDOERS = "/etc/sudoers.d/uncode"
UNIT, PLIST, LABEL = "/etc/systemd/system/uncode.service", "/Library/LaunchDaemons/it.uncode.broker.plist", "it.uncode.broker"
USER = "_uncode"
MAC = sys.platform == "darwin"
PYTHON = [sys.executable, "-ISB"]                   # no variable, no folder of a user and no package from outside gets in
ENV = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LC_ALL": "C"}
AS_ROOT = {"docker": "docker run", "lxd": "lxc", "incus-admin": "incus", "disk": "debugfs"}  # groups that can read any file


class Stop(Exception):
    """What a person reads when a command ends without having done its work: why, and what to do next."""


def me():
    """What to type for this command: the short name only where it leads here."""
    return "uncode" if os.path.realpath(LINK) == COMMAND else COMMAND


# ---- the library, once the Python that runs this is known to be good enough ----
def library():
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import agent
    import broker
    agent.COMMAND, agent.START = me(), starts()
    return broker, agent


def python_open(broker):
    """Why someone other than root could change the Python that runs this, or ''. They could read every password."""
    if sys.version_info < (3, 9):
        return f"{sys.executable} is Python {sys.version.split()[0]}, and the broker needs 3.9 or later"
    base = os.path.realpath(sys.base_prefix)
    folders = [p for p in sys.path if p != HERE and os.path.isdir(p)] + ([] if base in ("/usr", "/usr/local") else [base])
    for path in [sys.executable, *folders]:
        why = broker.open_to_others(path) or next(filter(None, map(broker.open_to_others, broker.inside(path) if os.path.isdir(path) else [])), "")
        if why:
            return f"the Python that runs this can be changed by others than root: {why}"
    return ""


# ---- small things ----
def run(*argv, **kw):
    kw.setdefault("env", ENV)
    return subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", **kw)


def must(*argv):
    r = run(*argv)
    if r.returncode:
        raise Stop(f"`{' '.join(argv)}` failed: {r.stdout.strip()}")
    return r.stdout


def need_root(what):
    if os.geteuid() != 0:
        raise Stop(f"this needs root: sudo {me()} {what}")


def forget():
    """sudo remembers a password for some minutes, and an agent in the same terminal could use that for
    anything. So whenever this command runs with sudo, sudo forgets it, before anything else is done."""
    sudo, you = shutil.which("sudo", path=ENV["PATH"]), os.environ.get("SUDO_USER", "")
    if sudo and os.geteuid() == 0 and you not in ("", "root"):
        run(sudo, "-K", **ids(account(you, f"there is no user {you}")))


def account(name, otherwise):
    try:
        return pwd.getpwnam(name)
    except KeyError:
        raise Stop(otherwise) from None


def broker_user():
    return account(USER, f"there is no user {USER} on this machine: the broker is not installed (sudo sh broker/install.sh)")


def ids(p):
    groups = [] if p.pw_name == USER else os.getgrouplist(p.pw_name, p.pw_gid)
    return {"user": p.pw_uid, "group": p.pw_gid, "extra_groups": groups[:os.sysconf("SC_NGROUPS_MAX")], "cwd": "/"}  # a Mac names more than it takes


def as_user(p, *words, program=None):
    """Run a word of this command as another user, so that root itself never reads a setup or writes in a folder that is not its own."""
    return run(*PYTHON, program or os.path.realpath(__file__), *words, env=dict(ENV, HOME=p.pw_dir), **ids(p))


def become(p):
    if os.geteuid() == 0:
        os.setgroups(ids(p)["extra_groups"])
        os.setgid(p.pw_gid)
        os.setuid(p.pw_uid)
        os.environ.update(HOME=p.pw_dir, USER=p.pw_name, LOGNAME=p.pw_name)


# ---- who may ask, and who says yes ----
def last(broker):
    """How the broker knows whoever runs this."""
    try:
        return broker.ask(SOCKET, op="last")
    except broker.Refused as err:
        if "not known here" not in str(err):
            raise
        name = pwd.getpwuid(os.getuid()).pw_name
        raise Stop(f"the setup does not know the user {name}. " + (f"Say yes as yourself, without sudo: {me()} approve" if os.getuid() == 0 else
                   f"AGENTS and PEOPLE in {SETUP} say who may ask and who may say yes; then sudo {me()} restart")) from None
    except OSError as err:
        raise Stop(f"no broker answers at {SOCKET} ({err.strerror}). This starts it, or says why it does not start: sudo {me()} {starts()}") from None


def my_key():
    return ROOT_KEY if os.getuid() == 0 else os.path.join(pwd.getpwuid(os.getuid()).pw_dir, ".uncode.key")


def sudo_yes(known, word="approve"):
    return f"{'sudo ' if known['by_root'] else ''}{me()} {word}"


def person(broker, *words):
    """How the broker knows whoever runs this, who must be a person for these words."""
    known = last(broker)
    if known["agent"]:
        raise Stop(f"here you are {known['you']}, who asks. This is for the person: " + (sudo_yes(known, shlex.join(words)) if known["by_root"] else "run it as their user, not as this one"))
    return known


def waiting(broker, known):
    return broker.waiting(SOCKET, "mine" if known["agent"] else "pending")


def shown(broker, known, q):
    more = f"  yes    {sudo_yes(known)} {q['id'][:12]}" if q["status"] == "waiting" else ""
    if q["status"] == "started" and (known["by_root"] or not known["agent"]):
        more = f"  ends?  it runs now, or was cut short. Then look outside, and: {sudo_yes(known, 'resolve')} {q['id'][:12]} done|failed WORDS"
    return "\n".join(filter(None, [broker.show(q), more]))


def pending(broker):
    known = last(broker)
    rows = waiting(broker, known)
    print("\n".join(shown(broker, known, q) for q in rows) if rows else "nothing waits")


def watch(broker):
    known, seen, quiet = last(broker), {}, False
    print(f"new requests are shown here as they come; stop with Ctrl-C. To say yes: {sudo_yes(known)} ID", flush=True)
    while True:
        try:
            rows = waiting(broker, known)
            for q in rows:
                if seen.get(q["id"]) != q["status"]:
                    print("\a" + shown(broker, known, q), flush=True)
            seen, quiet = {q["id"]: q["status"] for q in rows}, False
        except (OSError, broker.Refused) as err:
            if not quiet:
                print(broker.plain(f"no answer for now: {err}"), flush=True)
            quiet = True
        time.sleep(3)


def answer(broker, kind, words):
    person(broker, kind, *words)
    rows = [q for q in broker.waiting(SOCKET) if q["status"] == "waiting"]
    if not words and len(rows) != 1:
        raise Stop("nothing waits" if not rows else f"{len(rows)} requests wait: say which one, by the start of its id ({', '.join(q['id'][:12] for q in rows[:10])})")

    def look(q):
        if q["status"] != "waiting":
            raise broker.Refused(f"that request is {q['status']} already, so there is nothing to answer")
        print(broker.show(q), flush=True)
        if kind == "approve":  # what it is stands here again, below all that the agent wrote, however long that is
            print(broker.plain(f"Type yes to sign this, {q['entry']['detail']['data']['tool']} {q['id'][:12]}: "), end="", flush=True)
            if sys.stdin.readline().strip().lower() != "yes":
                raise broker.Refused("nothing was signed, and the request still waits")
    status = broker.answer(SOCKET, kind, words[0] if words else rows[0]["id"], my_key(), look)[1]
    print({"allowed": "signed: yes. It runs, once, when the agent asks again with the same key.", "denied": "signed: no. It will not be done."}.get(status, f"signed. The request is now {status}: another person has to say yes too."))


def resolve(broker, words):
    if len(words) < 3 or words[1] not in ("done", "failed"):
        raise Stop(f'say how it ended: {"sudo " if os.getuid() == 0 else ""}{me()} resolve ID done "seen at the bank", or failed "never arrived"')
    person(broker, "resolve", *words)
    q = broker.one_of(SOCKET, words[0])
    print(broker.plain(f"the request is now {broker.ask(SOCKET, op='resolve', id=q['id'], **{words[1]: ' '.join(words[2:])})}"))


def copy(broker, folder):
    """Written as the user who typed sudo: root writes nothing in a folder of theirs."""
    known, got = person(broker, "copy", folder), broker.ask(SOCKET, op="copy")
    head = broker.ask(SOCKET, op="last")["head"]
    you = os.environ.get("SUDO_USER", "")
    if os.getuid() == 0 and you not in ("", "root"):
        become(account(you, f"there is no user {you}"))
    os.umask(0o077)
    os.makedirs(folder, exist_ok=True)
    if os.path.lexists(os.path.join(folder, "log.json")):
        raise Stop(f"{folder} has a copy already: name a new folder")
    for name, text in dict(got["files"], **{"rules.json": json.dumps(got["rules"], indent=1)}).items():
        with open(os.path.join(folder, os.path.basename(name)), "x", encoding="utf-8") as fh:
            fh.write(text)
    at = shlex.quote(os.path.abspath(folder))
    print(f"the log and the rules are in {folder}, copied by {known['you']}. Keep this head somewhere the machine cannot change it, or give it to whoever may check later:\n{broker.plain(head)}\n"
          f"check it:  bash {CODE}/verify/verify.sh {at}/log.json {at}/rules.json --head {broker.plain(head)}\n"
          "This needs Go. On another machine it needs Go, Python and the repository of uncode, and there it is verify/verify.sh, with the same head")


def status(broker):
    try:
        known = last(broker)
    except Stop as err:
        runs = broker.answers(SOCKET)
        print(f"uncode {VERSION}{', the broker runs' if runs else ''}\n{err}")
        if os.getuid() == 0 and not runs:
            print("the last it said:\n" + output(broker))
        return 0 if runs else 1
    rows = waiting(broker, known)
    print("\n".join([f"uncode {VERSION}, the broker runs", f"  you     {known['you']}, who " + ("asks" if known["agent"] else f"says yes with: {sudo_yes(known)}"),
                     f"  waits   {sum(q['status'] == 'waiting' for q in rows)}", f"  log     last record {known['when'] or 'none yet'}, head {broker.plain(known['head'])}", f"  setup   {SETUP}"]))
    return 0


# ---- the agent's side ----
def ask(agent, words):
    b = agent.Broker(SOCKET)
    if not words:
        for t in b.tools():
            print(f"{t['name']}  {t['about']}" + (f" Needs a yes from {', '.join(t['approvers'])}." if t["approvers"] else "") + f"\n    {json.dumps(t['args'])}")
        return 0
    if len(words) not in (2, 3):
        raise Stop(f"""a call has a tool, a key of your own for this step, and its args as JSON in single quotes: {me()} ask hello first-try '{{"words": "good morning"}}'""")
    try:
        args = json.loads(words[2]) if len(words) == 3 else {}
    except ValueError as err:
        raise Stop(f"the args are not JSON: {err}") from None
    told = b.call(words[0], args, words[1])
    print(agent.in_words(told))
    return {"done": 0, "waiting": 3, "allowed": 3}.get(told["status"], 1)


# ---- the setup ----
def load(broker):
    """The setup, with the usual places for what it does not name and the kept secrets taken out of every result."""
    s = broker.load_setup(SETUP, SOCKET=SOCKET, LOG=STATE + "/log.json", STARTED=STARTED + "/calls")
    if s.SOCKET != SOCKET:
        raise broker.Refused(f"the setup says SOCKET = {s.SOCKET!r}, and `uncode` knocks at {SOCKET}: leave that line out")
    if isinstance(s.HIDE, list) and os.path.isdir(SECRETS):
        for name in os.listdir(SECRETS):
            with open(os.path.join(SECRETS, name), encoding="utf-8", errors="replace") as fh:
                s.HIDE.append(fh.read().strip("\r\n"))
        s.HIDE = sorted({t for t in s.HIDE if t}, key=lambda t: len(str(t)), reverse=True)
    return s


def judged(broker):
    """The setup and everything that would let an agent past the broker; run as the broker's own user."""
    why = python_open(broker)
    if why:
        return None, [why]
    s = load(broker)
    return s, [line.replace("use accept-log", f"use sudo {me()} accept-log") for line in broker.problems(s)]


def in_your_terminal(name):
    """Why a program that sudo starts as this user could type into the terminal it is started from, or None. It is
    tried and not read, because a later line in any of sudo's files can undo ours."""
    pid, fd = pty.fork()
    if not pid:
        os.execve("/bin/sh", ["sh", "-c", 'tty; echo; exec sudo -n -u "$0" tty', name], ENV)
    seen = b""
    while select.select([fd], [], [], 10)[0]:
        try:
            more = os.read(fd, 4096)
        except OSError:  # how Linux says that it ended; a Mac reads nothing
            break
        if not more:
            break
        seen += more
    os.close(fd)
    if os.waitpid(pid, os.WNOHANG)[0] == 0:
        time.sleep(1)
        if os.waitpid(pid, os.WNOHANG)[0] == 0:
            os.kill(pid, 9)
            os.waitpid(pid, 0)
    terminals = re.findall(r"^/dev/\S+", seen.decode("ascii", "replace"), re.M)
    if len(terminals) == 2 and terminals[0] != terminals[1]:
        return None
    if len(terminals) == 2:
        return f"sudo gives {name} your own terminal, where it could type `uncode approve` and `yes` for you. Run sudo {me()} restart. If this stays, another line in sudo's files says !use_pty: take it out"
    return f"sudo does not show which terminal it gives {name}, so it may be yours: {ascii(seen.decode('utf-8', 'replace').strip())[1:-1]}"


def check(broker, program=None, terminals=False):
    """Prints what is wrong. Gives the users who ask, or None when something is wrong. The setup runs as the
    broker's user, and what only root can see is looked at here: whether an agent becomes root without being asked,
    and, when sudo has been told about the agents already, whether it could type into your terminal."""
    if os.geteuid() == 0:
        r = as_user(broker_user(), "check", program=program)
        lines, bad, good = r.stdout.splitlines(), r.returncode != 0, "nothing unsafe was found in this setup"
        asks = [int(line.split()[2].rstrip(",")) for line in lines if line.startswith("asks    user ")]
        for p in pwd.getpwall():
            if p.pw_uid in asks:
                for why in filter(None, (root_unasked(p.pw_name), terminals and shutil.which("sudo", path=ENV["PATH"]) and in_your_terminal(p.pw_name))):
                    bad = True
                    print("UNSAFE  " + why)
                for g in grp.getgrall():
                    if g.gr_name in AS_ROOT and (p.pw_name in g.gr_mem or g.gr_gid == p.pw_gid):
                        good = "the setup itself is good, but read the NOTE above"
                        print(f"NOTE    {p.pw_name} is in the group {g.gr_name}. With `{AS_ROOT[g.gr_name]}` an agent that runs as {p.pw_name} can read every file here, your key too")
        print("\n".join([line for line in lines if not line.startswith("ok ")] + ([] if bad else [f"ok      {good}"])))
        return None if bad else asks
    if os.geteuid() != broker_user().pw_uid:
        raise Stop(f"only root and the broker can read the setup: sudo {me()} check")
    s, bad = judged(broker)
    for line in bad:
        print("UNSAFE  " + broker.plain(line))
    for word, users in (("asks   ", s.AGENTS), ("answers", s.PEOPLE)) if s else ():
        for uid, who in users.items():
            print(f"{word} user {uid}, " + broker.plain(f"in the log {who}"))
    print(f"{len(bad)} to put right" if bad else "ok      nothing unsafe was found in this setup")
    return None if bad else list(s.AGENTS)


def root_unasked(name):
    """Why this user could become root without being asked for a password, or ''."""
    sudo, p = shutil.which("sudo", path=ENV["PATH"]), pwd.getpwnam(name)
    if not sudo:
        return ""
    may = run(sudo, "-l", "-U", name).stdout
    if "not allowed to run sudo" in may:
        return ""
    if run(sudo, "-k", "-n", "true", **ids(p)).returncode == 0:
        return f"{name} becomes root with sudo and is asked for no password, so an agent that runs as {name} can too, and could say yes to itself"
    free = [line.strip() for line in may.splitlines() if "NOPASSWD" in line or "!authenticate" in line]
    return f"sudo lets {name} do this without a password, and so an agent that runs as {name}: {free[0]}" if free else ""


def secret(name):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name):
        raise Stop("the name of a secret is made of letters, digits, . _ and -, and begins with a letter or a digit")
    p = broker_user()
    text = getpass.getpass(f"the secret {name} (it is not shown): ") if sys.stdin.isatty() else sys.stdin.read()
    if not text.strip():
        raise Stop("nothing was given, so nothing was kept")
    become(p)
    new = f"{SECRETS}/.{name}.new"
    with os.fdopen(os.open(new, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as fh:
        fh.write(text.rstrip("\r\n"))
    os.replace(new, f"{SECRETS}/{name}")
    if not text.rstrip("\r\n").isascii() or not text.rstrip("\r\n").isprintable():
        print("NOTE  the tools of ready.py take a secret only when it is one line of plain letters, digits and signs, and this one is not")
    print(f"kept as {SECRETS}/{name}. The broker reads it when it starts: sudo {me()} restart")


def key(broker):
    """Make the key of whoever runs this, once, and print its public half."""
    path = my_key()
    if os.getuid() == 0:
        folder(os.path.dirname(path), 0o700)
    if os.path.lexists(path):
        return broker.signature.public_key(broker.keeper.read_key(path))
    return broker.keeper.keygen(path)


# ---- the service that keeps it running ----
def manager():
    return "launchd" if MAC else "systemd" if os.path.isdir("/run/systemd/system") else ""


def starts():
    """The word that starts the broker on this machine."""
    return "restart" if manager() else "serve"


def busy(broker):
    """What a person reads when a call runs now, or ''. A stop would cut it off, and the log could not say how it ended."""
    name = "log.json.running."
    runs = [n[len(name):] for n in (os.listdir(STATE) if os.path.isdir(STATE) else ()) if n.startswith(name)]
    runs = [rid[:12] for rid in runs if broker.keeper.running(STATE + "/log.json", rid) is True]
    return (f"a call runs now ({', '.join(runs)}), and this would cut it off, so nothing was changed. Try again when it has ended. "
            f"If it cannot wait: sudo pkill -u {USER}, then look at what came of it and say so with {me()} resolve") if runs else ""


def start(broker):
    """Start the broker, or start it again, and wait until it answers."""
    if manager() == "systemd":
        must("systemctl", "enable", "--quiet", "uncode")
        must("systemctl", "restart", "uncode")
    elif manager() == "launchd":
        halt()
        must("launchctl", "enable", f"system/{LABEL}")
        for left in range(50, -1, -1):  # what was stopped a moment ago may not be gone yet
            r = run("launchctl", "bootstrap", "system", PLIST)
            if r.returncode == 0:
                break
            if not left:
                raise Stop(f"launchd does not start the broker: {r.stdout.strip()}")
            time.sleep(0.2)
    until = time.monotonic() + 120  # it reads the whole log first
    while not broker.answers(SOCKET):
        if time.monotonic() > until:
            raise Stop("the broker was started and does not answer. The last it said:\n" + output(broker))
        time.sleep(0.2)


def halt():
    """Stop the service, and come back when it is gone: launchd can say so while the broker still ends."""
    if manager() == "systemd":
        run("systemctl", "stop", "uncode")
    elif manager() == "launchd":
        run("launchctl", "bootout", f"system/{LABEL}")
        until = time.monotonic() + 30
        while run("launchctl", "print", f"system/{LABEL}").returncode == 0 and time.monotonic() < until:
            time.sleep(0.1)


def output(broker):
    said = run("journalctl", "-u", "uncode", "-n", "12", "-o", "cat", "--no-pager") if manager() == "systemd" else run("tail", "-n", "12", OUTPUT)
    return "\n".join("  " + broker.plain(line) for line in said.stdout.splitlines())


def restart(broker):
    asks = check(broker)
    if asks is None:
        raise Stop("the setup was not taken" + (", and the broker that runs goes on with the one it had" if broker.answers(SOCKET) else "") + f". Put it right: sudo nano {SETUP}")
    if busy(broker):
        raise Stop(busy(broker))
    tell_sudo(asks)
    if not manager():
        raise Stop(f"the setup is good. This system has neither systemd nor launchd: stop `{me()} serve` where it runs, and start it again")
    start(broker)
    print("the broker runs with this setup")


def serve(broker):
    p = broker_user()
    if os.geteuid() not in (0, p.pw_uid):
        raise Stop(f"the broker runs as a user of its own: sudo {me()} serve")
    become(p)
    os.chdir("/")
    s, bad = judged(broker)
    if bad:
        raise Stop("\n".join("UNSAFE  " + broker.plain(line) for line in bad))
    broker.run(s)


def accept_log(broker, words):
    """Looked at first, as the broker's own user, and only then is a broker stopped."""
    p = broker_user()
    if os.geteuid() not in (0, p.pw_uid):
        raise Stop(f"this needs root: sudo {me()} accept-log")
    if os.geteuid() == 0:
        r = as_user(p, "accept-log", "look")
        why = r.stdout.strip() + "\nNothing was stopped or changed" if r.returncode else busy(broker)
        if why:
            raise Stop(why)
        halt()
        if broker.answers(SOCKET):
            raise Stop(f"a broker still runs: stop `{me()} serve` first")
        r = as_user(p, "accept-log")
        print(r.stdout, end="")
        if r.returncode:
            raise Stop(f"no broker runs now. When that is put right, again: sudo {me()} accept-log")
        if manager():
            start(broker)
            print("the broker runs with this log")
        return 0
    s = load(broker)
    bad = broker.problems(s, accepting=True)
    if bad:
        raise Stop("\n".join("UNSAFE  " + broker.plain(line) for line in bad))
    if words:
        if not broker.older(s):
            raise Stop("there is nothing to accept: the log is not older than what the broker has started")
        return 0
    os.umask(0o077)
    return broker.accept(s)


# ---- install and remove ----
def files(root):
    """Every file that the broker, the check of a log and the person need, by its name under root: one
    list, for the install and for the package. Go is here because two checkers must agree on a log."""
    def those(where, *ends):
        return [f"{where}/{n}" for n in sorted(os.listdir(os.path.join(root, where))) if n.endswith(ends) and not n.startswith((".", "test_")) and not n.endswith("_test.go")]
    bricks = ("level-0/hash", "level-0/valid_text", "level-1/chain", "level-1/signature", "level-2/record", "level-3/gate", "level-4/keeper", "level-5/toolbox")
    names = ["LICENSE", "NOTICE", *those("broker", ".py", ".md"), *(f"implementations/python/{b}/__init__.py" for b in bricks)]
    for b in bricks[:-1]:
        names += those("implementations/go/" + b.replace("_", "-"), ".go", "go.mod")
    return names + [f"verify/{n}" for n in ("README.md", "agree.py", "keep.py", "verify.py", "verify.sh")] + those("verify/go", ".go", "go.mod")


def put(path, text, mode=0o644, owner=None):
    """A new file in the place of the one that is there, whole or not at all."""
    new = os.path.join(os.path.dirname(path), f".{os.path.basename(path)}.new")
    if os.path.lexists(new):
        os.unlink(new)
    with os.fdopen(os.open(new, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as fh:
        fh.write(text if isinstance(text, bytes) else text.encode())
        os.fchmod(fh.fileno(), mode)
        if owner:
            os.fchown(fh.fileno(), owner.pw_uid, owner.pw_gid)
    os.replace(new, path)


def folder(path, mode, owner=None):
    if not os.path.isdir(path):
        os.mkdir(path, mode)
        os.chmod(path, mode)
        if owner:
            os.chown(path, owner.pw_uid, owner.pw_gid)
    uid = os.stat(path).st_uid
    if uid != (owner.pw_uid if owner else 0):
        raise Stop(f"{path} is there and belongs to user {uid}. If it is yours from an earlier install: sudo chown -R {owner.pw_name if owner else 'root'} {path}")


def make_user():
    """The broker's own user, whom nobody can log in as."""
    try:
        return pwd.getpwnam(USER)
    except KeyError:
        pass
    if MAC:
        taken = {p.pw_uid for p in pwd.getpwall()} | {g.gr_gid for g in grp.getgrall()}
        number = str(next(n for n in range(499, 400, -1) if n not in taken))
        for what, facts in (("Groups", {"PrimaryGroupID": number, "RealName": "uncode broker"}),
                            ("Users", {"UniqueID": number, "PrimaryGroupID": number, "RealName": "uncode broker", "UserShell": "/usr/bin/false", "NFSHomeDirectory": STATE, "IsHidden": "1", "Password": "*"})):
            must("dscl", ".", "-create", f"/{what}/{USER}")
            for name, value in facts.items():
                must("dscl", ".", "-create", f"/{what}/{USER}", name, value)
    else:
        must("useradd", "--system", "--user-group", "--no-create-home", "--home-dir", STATE, "--shell", "/bin/false", "--comment", "uncode broker", USER)
    for _ in range(50):
        try:
            return pwd.getpwnam(USER)
        except KeyError:
            time.sleep(0.1)  # a Mac says so a moment later
    raise Stop(f"the user {USER} was made, and the system does not know it")


def who_is_who(words):
    """The user the agent runs as and the user who says yes, from how the installer was called."""
    you = os.environ.get("SUDO_USER", "")
    you = "" if you == "root" else you
    if words:
        if len(words) != 2 or words[0] != "--agent-user":
            raise Stop("the installer takes nothing, or: --agent-user NAME")
        how = f"sudo sysadminctl -addUser {words[1]}" if MAC else f"sudo useradd --create-home {words[1]}"
        account(words[1], f"there is no user {words[1]}. Make one for the agent: {how}")
        if words[1] in (you, "root", USER):
            raise Stop("an agent with a user of its own is not you, not root and not the broker. If the agent runs as you, leave --agent-user out")
        return words[1], you or "root"
    if not you:
        raise Stop("you are root itself, so it does not show which user your agent runs as. Run this with sudo from that user, or say --agent-user NAME")
    return you, "root"


def install(broker, words):
    if os.geteuid() != 0:
        raise Stop("this needs root: sudo sh broker/install.sh")
    if HERE == CODE + "/broker":
        raise Stop("this is the installed copy. To bring it up to date, run broker/install.sh of the new version")
    for path in ("/opt", "/var/lib"):
        if not os.path.isdir(path):
            os.mkdir(path, 0o755)
        why = broker.open_to_others(path)
        if why:
            raise Stop(f"whoever can change {path} could put another broker there: {why}. Close it first: sudo chmod go-w {path}")
    os.umask(0o022)
    kept, (asks, says) = os.path.lexists(SETUP), ("", "")
    if kept and words:
        raise Stop(f"a setup is there already, and AGENTS in {SETUP} says who may ask. Change it there, then: sudo {me()} restart")
    if not kept:
        asks, says = who_is_who(words)
        why = root_unasked(asks)
        if why:
            raise Stop(why + ".\nEither let sudo ask for a password, or give the agent a user of its own: sudo sh broker/install.sh --agent-user NAME")

    new = CODE + ".new"
    if os.path.lexists(new):
        shutil.rmtree(new)
    root = os.path.dirname(HERE)
    os.mkdir(new)
    os.chmod(new, 0o700)
    for name in files(root):
        os.makedirs(os.path.join(new, os.path.dirname(name)), exist_ok=True)
        with open(os.path.join(root, name), "rb") as fh:
            put(os.path.join(new, name), fh.read(), 0o755 if name.endswith(".sh") else 0o644)
    os.mkdir(new + "/bin")
    put(new + "/bin/uncode", f'#!/bin/sh\nexec {shlex.join(PYTHON)} {CODE}/broker/uncode.py "$@"\n', 0o755)
    for at, _, _ in os.walk(new, topdown=False):
        os.chmod(at, 0o755)  # said again, because /opt may have an access list, as on GitHub's machines, and then the umask does not count
    program = new + "/broker/uncode.py"

    mine = make_user()
    for path, mode, owner in ((STATE, 0o700, mine), (SECRETS, 0o700, mine), (STARTED, 0o700, mine), (DOOR, 0o755, mine)):
        folder(path, mode, owner)
    if not kept:
        there = ROOT_KEY if says == "root" else os.path.join(pwd.getpwnam(says).pw_dir, ".uncode.key")
        if os.path.lexists(there):
            print(f"NOTE    this takes the key that is there already, {there} of {time.strftime('%d %b %Y', time.localtime(os.lstat(there).st_mtime))}. "
                  f"If an agent could ever read it: sudo {CODE}/bin/uncode remove, delete it with what that names, and install again")
        made = as_user(pwd.getpwnam(says), "key", program=program)
        if made.returncode:
            raise Stop(f"no key could be made for {says}: {made.stdout.strip()}")
        name = os.environ.get("SUDO_USER") or says
        with open(os.path.join(HERE, "example_setup.py"), encoding="utf-8") as fh:
            text = fh.read()
        for old, now in (('{"ana": "agent:ana"} ', repr({asks: "agent:" + asks})), ('{"root": "person:ana"} ', repr({says: "person:" + name})), ('"PUT THE KEY THAT uncode key PRINTS HERE"', repr(made.stdout.split()[-1]))):
            if text.count(old) != 1:
                raise Stop(f"example_setup.py does not have the line with {old}")
            text = text.replace(old, now)
        put(SETUP, text, 0o600, mine)
    ask = check(broker, program)
    if ask is None:
        shutil.rmtree(new)
        raise Stop(("the setup that is there was not taken, so nothing was changed" + (", and the broker that runs goes on" if broker.answers(SOCKET) else "") if kept else "the setup was not taken")
                   + f". Put it right (sudo nano {SETUP}) and run this again")
    if busy(broker):
        shutil.rmtree(new)
        raise Stop(busy(broker))
    tell_sudo(ask)

    old = CODE + ".old"
    if os.path.lexists(old):
        shutil.rmtree(old)
    if os.path.lexists(CODE):
        os.rename(CODE, old)
    os.rename(new, CODE)
    if os.path.isdir(old):
        shutil.rmtree(old)
    link()
    if manager() == "systemd":
        put(UNIT, f"[Unit]\nDescription=uncode broker: an agent asks, a person says yes\nStartLimitIntervalSec=0\n\n"
                  f"[Service]\nUser={USER}\nExecStart={COMMAND} serve\nRestart=always\nRestartSec=5\n\n[Install]\nWantedBy=multi-user.target\n")
        must("systemctl", "daemon-reload")
    elif manager() == "launchd":
        import plistlib
        put(PLIST, plistlib.dumps({"Label": LABEL, "UserName": USER, "ProgramArguments": [COMMAND, "serve"], "RunAtLoad": True, "KeepAlive": True,
                                   "StandardOutPath": OUTPUT, "StandardErrorPath": OUTPUT}))
    if manager():
        start(broker)
        print(f"uncode {VERSION} runs, and starts by itself with the machine ({manager()})")
    else:
        print(f"uncode {VERSION} is in place. This system has neither systemd nor launchd, so you start it yourself, after an upgrade too: sudo {me()} serve")
    if kept:
        print(f"your setup, key, secrets and log are as they were. See {me()} status")
        return
    give = "Give it to your agent:" if asks == os.environ.get("SUDO_USER") else f"As {asks}, for the agent:"
    first, yes = "" if asks == os.environ.get("SUDO_USER") else f"sudo -u {asks} ", f"{'sudo ' if says == 'root' else ''}{me()} approve"
    print(f"1. Ask, as your agent would:   {first}{me()} ask hello first-try\n2. Read it and say yes:        {yes}\n3. See it done, once:          {first}{me()} ask hello first-try\n"
          f"{give:<31}claude mcp add -s user uncode -- {me()} mcp\nPut in your own tools:         sudo nano {SETUP}, then sudo {me()} restart")


def tell_sudo(asks):
    """Two things that sudo does not do by itself everywhere. It forgets the password after this one command, so
    that every yes takes one. And it gives an agent with a user of its own a terminal of its own: in yours it could
    type `uncode approve` and `yes` for you, as sudo before 1.9.14 lets it."""
    visudo = shutil.which("visudo", path=ENV["PATH"])
    if not visudo or not os.path.isdir(os.path.dirname(SUDOERS)):
        return
    new = SUDOERS + ".new"  # sudo reads no name with a dot in it
    put(new, f"# Every yes to the uncode broker asks for the password again. sudo goes by the path that was typed, so both are here.\nDefaults!{COMMAND},{LINK} timestamp_timeout=0\n"
             "# An agent that is started with sudo -u gets a terminal of its own, and so cannot type into yours.\n" + "".join(f"Defaults>#{uid} use_pty\n" for uid in asks), 0o440)
    r = run(visudo, "-cf", new)
    if r.returncode:
        os.unlink(new)
        raise Stop(f"this sudo cannot be told to ask for the password at every yes, and to keep an agent out of your terminal: {r.stdout.strip()}")
    os.rename(new, SUDOERS)


def link():
    """A short name on everyone's path, only where nobody but root could put another program in its place."""
    where = os.path.dirname(LINK)
    if not os.path.isdir(where) and os.path.isdir(os.path.dirname(where)):
        os.mkdir(where, 0o755)
    broker = library()[0]
    if broker.open_to_others(where):
        print(f"others than root can write to {where}, so the command is not linked there: type {COMMAND}")
    elif os.path.lexists(LINK) and os.path.realpath(LINK) != COMMAND:
        print(f"{LINK} is another program, so the command is not linked there: type {COMMAND}")
    elif not os.path.lexists(LINK):
        os.symlink(COMMAND, LINK)


def remove(broker):
    if busy(broker):
        raise Stop(busy(broker))
    halt()
    if manager() == "systemd":
        run("systemctl", "disable", "--quiet", "uncode")
    linked = os.path.islink(LINK) and os.readlink(LINK) == COMMAND
    for path in (UNIT, PLIST, SUDOERS, *([LINK] if linked else [])):
        if os.path.lexists(path):
            os.unlink(path)
    if manager() == "systemd":
        run("systemctl", "daemon-reload")
    if os.path.isdir(CODE):
        shutil.rmtree(CODE)
    if broker.answers(SOCKET):
        print("a broker that nobody but you started still runs: stop `uncode serve` where it runs")
    you = os.environ.get("SUDO_USER", "")
    keys = [os.path.dirname(ROOT_KEY)] + ([os.path.join(account(you, f"there is no user {you}").pw_dir, ".uncode.key")] if you else [])
    print(f"the program is gone. The log is {STATE}/log.json; the setup and the secrets are beside it, and the user {USER} owns them.\n"
          f"If you gave it to Claude Code: claude mcp remove uncode -s user\n"
          f"To go on with the log, install again. To delete all of it, for good:\n"
          f"  sudo rm -r {' '.join([STATE, STARTED, DOOR, *filter(os.path.lexists, keys)])}\n"
          + ("  sudo dscl . -delete /Users/{0}; sudo dscl . -delete /Groups/{0}" if MAC else "  sudo userdel {0}").format(USER))


# ---- the command ----
def main(argv):
    what, words = argv[0] if argv else "pending", argv[1:]
    if what in ("help", "--help", "-h"):
        print(__doc__)
        return 0
    if what == "--version":
        print(VERSION)
        return 0
    takes = {"pending": (0, 0), "approve": (0, 1), "deny": (0, 1), "watch": (0, 0), "status": (0, 0), "resolve": (0, 99), "copy": (1, 1), "mcp": (0, 0), "ask": (0, 99), "check": (0, 0),
             "restart": (0, 0), "secret": (1, 1), "key": (0, 0), "accept-log": (0, 1), "serve": (0, 0), "remove": (0, 0), "python": (0, 0), "install": (0, 2)}
    if what not in takes:
        print(f"there is no `uncode {ascii(what)[1:-1]}`. What there is: {me()} help", file=sys.stderr)
        return 2
    if not takes[what][0] <= len(words) <= takes[what][1]:
        print(next((line for line in __doc__.splitlines() if line.startswith(f"  uncode {what} ")), __doc__), file=sys.stderr)
        return 2
    if sys.version_info < (3, 9):
        print(f"{sys.executable} is Python {sys.version.split()[0]}, and uncode needs 3.9 or later", file=sys.stderr)
        return 1
    broker, agent = library()
    sys.stdout.reconfigure(errors="backslashreplace")  # a letter that this terminal does not have
    try:
        forget()
        if what in ("restart", "secret", "remove"):
            need_root(" ".join([what, *words]))
        if what == "python":
            why = python_open(broker)
            print(why)
            return 1 if why else 0
        if what == "mcp":
            sys.stdin.reconfigure(encoding="utf-8", errors="replace")
            return agent.mcp(agent.Broker(SOCKET), sys.stdin, sys.stdout)
        if what == "ask":
            return ask(agent, words)
        if what == "status":
            return status(broker)
        if what == "check":
            return 1 if check(broker, terminals=True) is None else 0
        if what == "accept-log":
            return accept_log(broker, words)
        if what in ("approve", "deny"):
            answer(broker, what, words)
        elif what == "resolve":
            resolve(broker, words)
        elif what == "copy":
            copy(broker, words[0])
        elif what == "secret":
            secret(words[0])
        elif what == "key":
            print(key(broker))
        elif what == "install":
            install(broker, words)
        else:
            {"pending": pending, "watch": watch, "restart": restart, "serve": serve, "remove": remove}[what](broker)
    except KeyboardInterrupt:
        return 130
    except (Stop, agent.BrokerError, broker.Refused, broker.keeper.KeeperError, broker.box.ToolboxError, OSError) as err:
        print(broker.plain(str(err)) if not isinstance(err, Stop) else str(err), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
