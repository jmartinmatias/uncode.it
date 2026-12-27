"""uncode demo, uncode setup, and uncode check for root. OPERATE.md says how to use them, and command/uncode.py starts them."""
import grp
import importlib.util
import json
import os
import plistlib
import pty
import pwd
import re
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.realpath(__file__))
TREE = os.path.dirname(HERE)
PACKAGE = os.path.dirname(TREE) if os.path.basename(TREE) == "_tree" else None  # None in a checkout
MAC = sys.platform == "darwin"
USER, LABEL = "uncode-broker", "it.uncode.broker"
CODE, COMMAND = "/opt/uncode", "/usr/local/bin/uncode"
UNIT = f"/Library/LaunchDaemons/{LABEL}.plist" if MAC else "/etc/systemd/system/uncode-broker.service"
STATE, RECORD = "/var/lib/uncode", "/var/lib/uncode-started"
SETUP, OUTPUT = STATE + "/setup.py", STATE + "/output.txt"
SUDOERS = "/etc/sudoers.d/uncode"
HALF = ".half-made"  # what a file or a folder is called until it is whole
MARK = ", made by uncode setup"  # in the long name of a group that it makes on a Mac
SUDO_ENV = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LC_ALL": "C"}
# -I: without it Python would look for its own modules, such as queue, beside the bricks of that name.
STARTS = "#!/bin/sh\nexec {python} -IB " + CODE + '/__main__.py "$@"\n'
# RuntimeDirectory makes the folder of the socket again after a restart of the machine, which empties /run.
SERVICE = f"""[Unit]
Description=uncode broker: holds the tools of an agent

[Service]
User={USER}
ExecStart={{python}} -IB {CODE}/__main__.py serve
Restart=always
RestartSec=5
RuntimeDirectory=uncode
RuntimeDirectoryPreserve=yes

[Install]
WantedBy=multi-user.target
"""
if MAC:  # launchd starts it with the machine, and again when it ends
    SERVICE = plistlib.dumps({"Label": LABEL, "UserName": USER, "ProgramArguments": ["{python}", "-IB", CODE + "/__main__.py", "serve"], "RunAtLoad": True, "KeepAlive": True,
                              "StandardOutPath": OUTPUT, "StandardErrorPath": OUTPUT}).decode()
USUAL = "/Library/Developer/CommandLineTools/usr/bin/python3" if MAC else "/usr/bin/python3"  # the Python that only root can change

spec = importlib.util.spec_from_file_location("uncode_broker", os.path.join(HERE, "broker.py"))
broker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(broker)
Refused, SOCKET = broker.Refused, broker.SOCKET
RUN = os.path.dirname(SOCKET)


# ---- the demo ----
def demo(check):
    """One payment, from asking to checking. It uses the library: the broker refuses to run as the
    agent's own user, and a demo has one user. check is the checker of uncode verify."""
    keeper = broker.keeper
    with tempfile.TemporaryDirectory(prefix="uncode-demo-") as folder:
        log, rulesfile, keyfile, paid = (os.path.join(folder, name) for name in ("log.json", "rules.json", "ana.key", "paid.txt"))
        rules = {"money": {"approval": True, "approvers": ["person:ana"], "keys": {"person:ana": keeper.keygen(keyfile)}}}
        with open(rulesfile, "w") as fh:
            json.dump(rules, fh)
        open(paid, "w").close()

        def pay(args):
            with open(paid, "a") as fh:
                fh.write(f"{args}\n")

        def ask():
            return agent.call("pay", {"to": "acme", "euros": 80}, key="invoice-1042")

        def verdict():
            told = check([log, rulesfile])
            return "ok" if told["ok"] else f"refused: {told['reason']}"

        def step(what, got, want, times):
            with open(paid) as fh:
                seen = len(fh.readlines())
            print(f"{what:<55} {got}, payments: {seen}", flush=True)
            if not got.startswith(want) or seen != times:
                raise Refused(f"that should have been {want}, payments: {times}")

        keeper.open_log(log)
        agent = broker.box.toolbox(log, rules, "agent:payer", {"pay": {"fn": pay, "rule": "money"}})
        call = ask()
        step("The agent asks to pay acme 80 euros.", call["status"], "waiting", 0)
        step("Ana reads it and signs a yes with her key.", keeper.answer(log, rules, "approve", call["id"], "person:ana", keeper.read_key(keyfile))["status"], "allowed", 0)
        step("The agent asks again with the same key, invoice-1042.", ask()["status"], "done", 1)
        step("And once more, as after a crash.", ask()["status"], "done", 1)
        step("The checker reads the log.", verdict(), "ok", 1)
        with open(log) as fh:
            text = fh.read()
        with open(log, "w") as fh:
            fh.write(text.replace('"euros": 80', '"euros": 8'))
        step("Someone writes 8 euros over the 80, and it reads again.", verdict(), "refused", 1)
    print("\nThis was the library, all as one user, in a folder that is gone now. An agent that holds the password\n"
          "itself can go around it. The broker holds the password as a user of its own: see uncode setup.")
    return 0


# ---- the setup ----
def python():
    """The Python that the service will run on. The one of a venv is a link to it. On a Mac that is mostly
    Homebrew's, which belongs to a person, and then Apple's takes its place."""
    mine = os.path.realpath(sys.executable)
    path = USUAL if os.path.realpath(USUAL) == mine else mine
    why = broker.open_to_others(path)
    if why and MAC:
        path, why = USUAL, broker.open_to_others(USUAL)
    if why:
        raise Refused(f"the broker would run on {path}, and {why}. " + ("Apple's own Python is one that only root can change: xcode-select --install gets it" if MAC else
                      f"Install the package with a Python that only root can change, such as {USUAL}"))
    return path


def may_make(name):
    """Refuses a name that dscl would take and that would do harm: it writes over a group that is there, and an
    agent called admin would take the place of the administrators. useradd looks for itself."""
    if not MAC or user(name):
        return
    if not re.fullmatch("[a-z_][a-z0-9_-]{0,30}", name):
        raise Refused(f"{name!r} cannot be the name of a new user: small letters, digits, - and _")
    try:
        grp.getgrnam(name)
    except KeyError:
        return
    if MARK not in subprocess.run(["dscl", ".", "-read", "/Groups/" + name, "RealName"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True).stdout:
        raise Refused(f"a group called {name} is there, and setup did not make it. It would be written over: take another name")


def new_user(name, home=None):
    """A user nobody can log in as with a password: the agent's with a home, the broker's without."""
    if not MAC:
        run("useradd", *(("--create-home", "--") if home else ("--system", "--user-group", "--no-create-home", "--home-dir", STATE, "--shell", "/usr/sbin/nologin")), name)
        return
    taken = {p.pw_uid for p in pwd.getpwall()} | {g.gr_gid for g in grp.getgrall()}
    number = str(next(n for n in (range(501, 1000) if home else range(499, 400, -1)) if n not in taken))
    # A group of its own: in `staff`, where macOS puts everyone, it could look into the homes of the others.
    for what, facts in (("Groups", {"RealName": name + MARK, "PrimaryGroupID": number}),
                        ("Users", {"RealName": name, "IsHidden": "1", "Password": "*", "NFSHomeDirectory": home or STATE, "UserShell": "/bin/zsh" if home else "/usr/bin/false",
                                   "PrimaryGroupID": number, "UniqueID": number})):  # the number last: without it there is no such user yet
        run("dscl", ".", "-create", f"/{what}/{name}")
        for fact, value in facts.items():
            run("dscl", ".", "-create", f"/{what}/{name}", fact, value)
    until = time.monotonic() + 10  # macOS knows of it a moment later
    while not user(name):
        if time.monotonic() > until:
            raise Refused(f"the user {name} was made, and this system does not know it")
        time.sleep(0.1)


def homebrews(folder):
    """Whether this folder is one that Homebrew has on an Intel Mac, /usr/local/bin. It belongs to a person who may
    become root as it is, and an agent is not one of those."""
    if not MAC or broker.open_to_others(os.path.dirname(folder)):
        return False
    st, admin = os.stat(folder), grp.getgrnam("admin").gr_gid
    try:
        owner = pwd.getpwuid(st.st_uid)
    except KeyError:  # of a user who is gone, and whose number the next new user may get
        return False
    return not st.st_mode & 0o002 and (not st.st_mode & 0o020 or st.st_gid == admin) and admin in os.getgrouplist(owner.pw_name, owner.pw_gid)


def user(name):
    try:
        return pwd.getpwnam(name)
    except KeyError:
        return None


def first_setup(agent, person, key):
    """The text of the setup, made from the example."""
    if not (agent and person and key):
        raise Refused("the first time it needs --agent USER --person USER --key PUBLIC, where PUBLIC is what uncode keygen printed")
    if not broker.is_key(key):
        raise Refused(f"{key!r} is not a public key: uncode keygen FILE makes your key and prints the public half")
    if not user(person):
        raise Refused(f"this system has no user {person!r}")
    if len({agent, person, USER}) < 3 or user(agent) and user(agent).pw_uid in (0, user(person).pw_uid):
        raise Refused("the agent, the person and the broker need a user each, and the agent's may not be root")
    groups = {g.gr_name for g in map(grp.getgrgid, os.getgrouplist(agent, user(agent).pw_gid))} if user(agent) else set()
    groups = sorted(groups & {"sudo", "wheel", "admin", "docker", "lxd"})
    if groups:
        raise Refused(f"the user {agent} is in the group {', '.join(groups)}: an agent that can become root can read all that the broker holds")
    sudo = shutil.which("sudo")
    if user(agent) and sudo:
        said = subprocess.run([sudo, "-l", "-U", agent], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env={"LC_ALL": "C"}).stdout
        if "is not allowed to run sudo" not in said:
            raise Refused(f"the user {agent} may use sudo, or sudo does not say (look at sudo -l -U {agent}): an agent that can become another user can read all that the broker holds")
    with open(os.path.join(HERE, "example_setup.py"), encoding="utf-8") as fh:
        text = fh.read()
    mine = {"agent": agent, "agent:payer": f"agent:{agent}", "ana": person, "person:ana": f"person:{person}", "PUT THE KEY THAT keygen PRINTED HERE": key}
    return re.sub('"(%s)"' % "|".join(mine), lambda found: json.dumps(mine[found.group(1)]), text)


def files_of(folder):
    """What every file in a folder holds, but for what Python leaves there."""
    out = {}
    for at, folders, names in os.walk(folder):
        folders[:] = [f for f in folders if f != "__pycache__"]
        for path in (os.path.join(at, name) for name in names):
            with open(path, "rb") as fh:
                out[os.path.relpath(path, folder)] = fh.read()
    return out


def version(files):
    return re.search(r'__version__ = "(.*)"', files.get("__init__.py", b"").decode() + '__version__ = "none"').group(1)


def run(*command):
    done = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if done.returncode:
        raise Refused(f"{' '.join(command)}: {done.stdout.strip()}")


def write(path, text, mode, uid=0, gid=0):
    """A new file. It is filled under another name, so it is there whole or not at all, and it never
    takes the place of one that is there."""
    new = path + HALF
    try:
        with open(os.open(new, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as fh:
            fh.write(text)
            fh.flush()
            os.fchown(fh.fileno(), uid, gid)
            os.fchmod(fh.fileno(), mode)
            os.fsync(fh.fileno())
        os.link(new, path)
    except OSError as err:
        raise Refused(f"{path} could not be made: {err.strerror}") from None
    finally:
        if os.path.lexists(new):
            os.unlink(new)


def folder(path, mode):
    """A new folder of the broker's user, which has its name only once it is theirs."""
    new = path + HALF
    os.mkdir(new, 0o700)
    os.chown(new, user(USER).pw_uid, user(USER).pw_gid)
    os.chmod(new, mode)
    os.rename(new, path)


def look(path, code, setup=SETUP, aloud=True):
    """What check says of a setup, asked as the broker's user. It gives the users who may ask, or None when
    something is to be put right."""
    who = user(USER)
    done = subprocess.run([path, "-IB", code + "/__main__.py", "check", "--setup", setup], stdout=subprocess.PIPE, stderr=None if aloud else subprocess.DEVNULL, text=True,
                          user=who.pw_uid, group=who.pw_gid, extra_groups=[], cwd="/", env={"PATH": os.defpath})
    if aloud:
        print(done.stdout, end="", flush=True)
    return None if done.returncode else [int(uid) for uid in re.findall(r"^asks    user (\d+),", done.stdout, re.M)]


# sudo before 1.9.14 lets a program that it starts as another user share the terminal, and a program can put keys into
# the terminal that it has: the agent would type a yes for the person who started it.
def for_sudo(agents):
    return "# Made by uncode setup. An agent that is started with sudo -u gets a terminal of its own, and so cannot type into yours.\n" + "".join(
        f"Defaults>#{uid} use_pty\n" for uid in sorted(agents))


def tell_sudo(text):
    """sudo reads no file with a dot in its name, so it does not see this one before it is whole and checked."""
    new = SUDOERS + HALF
    with open(os.open(new, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o440), "w", encoding="utf-8") as fh:
        os.fchown(fh.fileno(), 0, 0)
        fh.write(text)
    said = subprocess.run(["visudo", "-cf", new], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=SUDO_ENV)
    if said.returncode:
        os.unlink(new)
        raise Refused(f"this sudo cannot be told to give an agent a terminal of its own: {said.stdout.strip()}")
    os.rename(new, SUDOERS)


def in_your_terminal(name):
    """Why a program that sudo starts as this user could type into the terminal it is started from, or None. It is
    tried and not read, because a later line in any of sudo's files can undo ours."""
    pid, fd = pty.fork()
    if not pid:
        os.execve("/bin/sh", ["sh", "-c", 'tty; echo; exec sudo -n -u "$0" tty', name], SUDO_ENV)  # some print no line break after it
    seen = b""
    while select.select([fd], [], [], 10)[0]:
        try:
            more = os.read(fd, 4096)
        except OSError:  # how Linux says that it ended
            break
        if not more:
            break
        seen += more
    os.close(fd)
    if not os.waitpid(pid, os.WNOHANG)[0]:
        time.sleep(1)
        if not os.waitpid(pid, os.WNOHANG)[0]:
            os.kill(pid, signal.SIGKILL)
            os.waitpid(pid, 0)
    terminals = re.findall(r"^/dev/\S+", seen.decode("ascii", "replace"), re.M)
    if len(terminals) == 2 and terminals[0] != terminals[1]:
        return None
    if len(terminals) == 2:
        return f"sudo gives {name} the terminal of whoever starts it, and there it could type uncode approve for you. sudo uncode setup puts that right; if it stays, take out the line in sudo's files that says !use_pty"
    return f"sudo does not show which terminal it gives {name}, so it may be yours: {ascii(seen.decode('utf-8', 'replace').strip())[1:-1]}"


def terminals(agents):
    """The agents that sudo would give your own terminal, with why."""
    if not shutil.which("sudo", path=SUDO_ENV["PATH"]):
        return []
    names = [p.pw_name for p in pwd.getpwall() if p.pw_uid in agents]
    return list(filter(None, map(in_your_terminal, names)))


def window(name):
    """A shell of the agent's user, in the terminal where this is typed, and apart from the person there. sudo alone is
    enough on Linux. On a Mac what a program opens runs as the user who logged in, also when sudo made it another one:
    an agent there could open a script that signs for the person (27 Dec 2026). So it gets a login of its own."""
    if os.getuid() != 0:
        raise Refused("it becomes another user: run it with sudo")
    who = user(name)
    if not who:
        raise Refused(f"this system has no user {name!r}")
    sudo, launchctl = (shutil.which(what, path=SUDO_ENV["PATH"]) for what in ("sudo", "launchctl"))
    if not sudo:
        raise Refused("there is no sudo here to do it")
    why = in_your_terminal(name)
    if why:
        raise Refused(why)
    apart = [launchctl, "asuser", str(who.pw_uid)] if MAC else []
    if MAC:  # tried and not taken for granted
        said = subprocess.run([*apart, sudo, "-n", "-u", name, launchctl, "manageruid"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=SUDO_ENV).stdout.strip()
        if said != str(who.pw_uid):
            raise Refused(f"macOS did not give {name} a login of its own: {ascii(said)[1:-1]}")
    command = [*apart, sudo, "-iu", name]
    os.execv(command[0], command)


def check(setup=SETUP):
    """uncode check for root, who sees more than the broker's user: also what sudo gives an agent."""
    if not user(USER) or not os.path.exists(CODE + "/__main__.py"):
        raise Refused("there is nothing to check yet: uncode setup comes first")
    agents = look(python(), CODE, setup)
    bad = [] if agents is None else terminals(agents)
    for why in bad:
        print("UNSAFE  " + why, file=sys.stderr)
    return 1 if agents is None or bad else 0


def load():
    """Have launchd start the broker now, and with the machine. One that was stopped a moment ago may not be gone yet."""
    run("launchctl", "enable", "system/" + LABEL)
    until = time.monotonic() + 15
    while True:
        try:
            return run("launchctl", "bootstrap", "system", UNIT)
        except Refused:
            if time.monotonic() > until:
                raise
            time.sleep(0.3)


def setup(agent=None, person=None, key=None, dry_run=False):
    """Make what is missing and leave what is there, but for the code: that becomes the one of this package."""
    if os.getuid() != 0:
        raise Refused("it makes users, and files that only root can change: run it with sudo")
    if not PACKAGE:
        raise Refused("this is a checkout: install the package and run the uncode of that, as OPERATE.md says")
    path, first, service = python(), not os.path.lexists(SETUP), "launchd" if MAC else "systemd" if os.path.isdir("/run/systemd/system") else None
    for place in (CODE, COMMAND, *([UNIT] if service else [])):  # GitHub's machines let everyone write to /opt
        above = os.path.dirname(place)
        why = os.path.isdir(above) and broker.open_to_others(above)
        if why and not (place == COMMAND and homebrews(above)):
            raise Refused(f"{place} would not be safe there: {why}. Close that to others first (chmod go-w)")
    if first:
        text = first_setup(agent, person, key)
    elif agent or person or key:
        with open(SETUP, encoding="utf-8", errors="replace") as fh:
            if not (agent and person and key) or fh.read() != first_setup(agent, person, key):
                raise Refused(f"{SETUP} is there, and it is not what these options would make. It is never written over: change it by hand, and run setup without them")
    for name in (*([agent] if first else []), USER):
        may_make(name)
    os.umask(0o022)
    made = []
    if not dry_run:
        for left in (place + HALF for place in (STATE, RECORD, RUN, SETUP, SUDOERS, COMMAND, UNIT)):  # by a run that was stopped
            if os.path.lexists(left):
                os.rmdir(left) if os.path.isdir(left) else os.unlink(left)
        for place in (STATE, CODE, COMMAND):  # a Mac has not all of these folders
            os.makedirs(os.path.dirname(place), exist_ok=True)

    def step(what, there, make):
        if not there:
            print(f"{'would make' if dry_run else 'making'}  {what}", flush=True)
            made.append(what)
            if not dry_run:
                make()

    def of_root(where, text, mode, what):
        there = os.path.lexists(where)
        step(f"{where}, {what}", there, lambda: write(where, text, mode))
        if there:
            with open(where, encoding="utf-8", errors="replace") as fh:
                if fh.read() != text:
                    print(f"left as it is: {where}, which is not what this version writes", flush=True)

    if first:
        step(f"the user {agent}, for the agent", user(agent), lambda: new_user(agent, f"/Users/{agent}"))
        if MAC:
            home = user(agent).pw_dir if user(agent) else f"/Users/{agent}"
            step(f"{home}, the agent's home", os.path.isdir(home), lambda: run("createhomedir", "-c", "-u", agent))
    step(f"the user {USER}", user(USER), lambda: new_user(USER))
    step(f"{STATE}, for the setup and the log, closed to others", os.path.isdir(STATE), lambda: folder(STATE, 0o700))
    step(f"{RECORD}, for the broker's own record, closed to others", os.path.isdir(RECORD), lambda: folder(RECORD, 0o700))
    step(f"{RUN}, for the socket", os.path.isdir(RUN), lambda: folder(RUN, 0o755))
    step(f"{SETUP}, with two example tools", not first, lambda: write(SETUP, text, 0o600, user(USER).pw_uid, user(USER).pw_gid))

    # The new code reads the setup and the log before it takes the place of the old.
    new, old, before = files_of(PACKAGE), files_of(CODE), CODE + ".old"
    code, staged = new != old, CODE + ".new" if new != old else CODE
    behind = bool(code and old) or os.path.isdir(before)  # it is there until the service has started again

    def copy():
        shutil.rmtree(staged, ignore_errors=True)
        os.mkdir(staged, 0o700)  # nobody else gets in before it is whole
        for name, raw in new.items():
            os.makedirs(os.path.dirname(os.path.join(staged, name)), exist_ok=True)
            with open(os.path.join(staged, name), "wb") as fh:
                fh.write(raw)
        for at, _, names in os.walk(staged, topdown=False):  # umask is not enough: a folder may have a default ACL, which goes before it
            for name in names:
                os.chmod(os.path.join(at, name), 0o644)
            os.chmod(at, 0o755)
    step(f"{CODE}, the code of {version(new)}" + (f" in place of that of {version(old)}" if old else ""), not code, copy)
    sudo = shutil.which("visudo", path=SUDO_ENV["PATH"]) and os.path.isdir(os.path.dirname(SUDOERS))
    what_sudo = f"{SUDOERS}, so that sudo gives the agent a terminal of its own"
    def told(agents):
        if not os.path.lexists(SUDOERS):
            return False
        with open(SUDOERS, encoding="utf-8", errors="replace") as fh:
            return fh.read() == for_sudo(agents)
    if dry_run:  # the code that is there reads the setup, since the broker's user may not see the new one
        agents = look(path, CODE, aloud=False) if user(USER) and os.path.exists(CODE + "/__main__.py") and not first else None
        step(what_sudo, not sudo or (told(agents) if agents else os.path.lexists(SUDOERS)), None)
    else:
        agents = look(path, staged)
        if agents is None:
            if code:
                shutil.rmtree(staged)
            raise Refused("the check above says what to put right. The code and the service are as they were: run this again after that")
        if sudo:
            step(what_sudo, told(agents), lambda: tell_sudo(for_sudo(agents)))
        shared = terminals(agents)
        for why in shared:
            print("UNSAFE  " + why, file=sys.stderr, flush=True)
        if code:
            if old:
                shutil.rmtree(before, ignore_errors=True)
                os.rename(CODE, before)
            os.rename(staged, CODE)
    of_root(COMMAND, STARTS.format(python=path), 0o755, "the command for every user")

    if service:
        of_root(UNIT, SERVICE.format(python=path), 0o644, "the service")
    if service == "launchd":
        this = "system/" + LABEL
        ran = enabled = subprocess.run(["launchctl", "print", this], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
        step("the service start, now and with the machine", enabled, load)
        again = lambda: run("launchctl", "kickstart", "-k", this)
    elif service:
        def is_(what):
            return subprocess.run(["systemctl", "is-" + what, "uncode-broker"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True).stdout.strip()
        ran, enabled = is_("active") in ("active", "activating"), is_("enabled") == "enabled"
        step("the service start, now and with the machine", enabled, lambda: run("systemctl", "enable", "--now", "uncode-broker"))
        again = lambda: run("systemctl", "restart", "uncode-broker")
    if service:
        step("the service start again with the new code", not (ran and behind), again)
        until = time.monotonic() + 60
        while not dry_run and (ran and behind or not enabled) and not broker.answers(SOCKET):
            if time.monotonic() > until:
                raise Refused(f"the broker did not answer within a minute: {f'sudo tail {OUTPUT}' if MAC else 'sudo journalctl -u uncode-broker'} says why")
            time.sleep(0.2)
        if enabled and not ran:
            print("The service is stopped: sudo systemctl start uncode-broker")
    else:
        print(("A broker runs, with the code and the setup that it started with. After a change stop it first. " if broker.answers(SOCKET) else "")
              + f"systemd does not run here, so nothing starts the broker but you: sudo -u {USER} uncode serve")
    if not dry_run:
        shutil.rmtree(before, ignore_errors=True)
    if not made:
        print("Everything was there already, and nothing was changed.")
    elif first and not dry_run:
        print(f"The two tools in {SETUP} are examples. {CODE}/_tree/OPERATE.md says how to put in your own.")
    return 1 if not dry_run and shared else 0


def main(what, **options):
    try:
        return {"demo": demo, "setup": setup, "check": check, "as": window}[what](**options)
    except (Refused, OSError) as err:
        print(f"refused: {err}", file=sys.stderr)
        return 1
