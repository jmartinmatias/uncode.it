"""uncode demo and uncode setup. OPERATE.md says how to use them, and command/uncode.py starts them."""
import grp
import importlib.util
import json
import os
import pwd
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.realpath(__file__))
TREE = os.path.dirname(HERE)
PACKAGE = os.path.dirname(TREE) if os.path.basename(TREE) == "_tree" else None  # None in a checkout
USER = "uncode-broker"
CODE, COMMAND, UNIT = "/opt/uncode", "/usr/local/bin/uncode", "/etc/systemd/system/uncode-broker.service"
STATE, RECORD, RUN = "/var/lib/uncode", "/var/lib/uncode-started", "/run/uncode"
SETUP, SOCKET = STATE + "/setup.py", RUN + "/broker.sock"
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

spec = importlib.util.spec_from_file_location("uncode_broker", os.path.join(HERE, "broker.py"))
broker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(broker)
Refused = broker.Refused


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
    """The Python that the service will run on. The one of a venv is a link to it."""
    mine, usual = os.path.realpath(sys.executable), "/usr/bin/python3"
    path = usual if os.path.realpath(usual) == mine else mine
    why = broker.open_to_others(path)
    if why:
        raise Refused(f"the broker would run on {path}, and {why}. Install the package with a Python that only root can change, such as {usual}")
    return path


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
    """A new file. It fails when there is one, and nobody else can read it before it is whole."""
    with open(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as fh:
        fh.write(text)
        fh.flush()
        os.fchown(fh.fileno(), uid, gid)
        os.fchmod(fh.fileno(), mode)


def setup(agent=None, person=None, key=None, dry=False):
    """Make what is missing and leave what is there, but for the code: that becomes the one of this package."""
    if os.getuid() != 0:
        raise Refused("it makes users, and files that only root can change: run it with sudo")
    if not PACKAGE:
        raise Refused("this is a checkout: install the package and run the uncode of that, as OPERATE.md says")
    path, first, systemd = python(), not os.path.lexists(SETUP), os.path.isdir("/run/systemd/system")
    if first:
        text = first_setup(agent, person, key)
    else:
        with open(SETUP, encoding="utf-8") as fh:
            text = fh.read()
        other = [given for given in (agent, person, key) if given and json.dumps(given) not in text]
        if other:
            raise Refused(f"{SETUP} is there and does not have {', '.join(other)}. It is never written over: change it by hand")
    os.umask(0o022)
    made = []

    def step(what, there, make):
        if not there:
            print(f"{'would make' if dry else 'making'}  {what}", flush=True)
            made.append(what)
            if not dry:
                make()

    def folder(where, mode):
        os.mkdir(where, 0o700)
        os.chown(where, user(USER).pw_uid, user(USER).pw_gid)
        os.chmod(where, mode)

    def of_root(where, text, mode, what):
        there = os.path.lexists(where)
        step(f"{where}, {what}", there, lambda: write(where, text, mode))
        if there:
            with open(where, encoding="utf-8") as fh:
                if fh.read() != text:
                    print(f"left as it is: {where}, which is not what this version writes", flush=True)

    if first:
        step(f"the user {agent}, for the agent", user(agent), lambda: run("useradd", "--create-home", "--", agent))
    step(f"the user {USER}", user(USER), lambda: run("useradd", "--system", "--user-group", "--no-create-home", "--home-dir", STATE, "--shell", "/usr/sbin/nologin", USER))
    step(f"{STATE}, for the setup and the log, closed to others", os.path.isdir(STATE), lambda: folder(STATE, 0o700))
    step(f"{RECORD}, for the broker's own record, closed to others", os.path.isdir(RECORD), lambda: folder(RECORD, 0o700))
    step(f"{RUN}, for the socket", os.path.isdir(RUN), lambda: folder(RUN, 0o755))
    step(f"{SETUP}, with two example tools", not first, lambda: write(SETUP, text, 0o600, user(USER).pw_uid, user(USER).pw_gid))

    # The new code reads the setup and the log before it takes the place of the old.
    new, old = files_of(PACKAGE), files_of(CODE)
    code, staged = new != old, CODE + ".new" if new != old else CODE

    def copy():
        shutil.rmtree(staged, ignore_errors=True)
        for name, raw in new.items():
            os.makedirs(os.path.dirname(os.path.join(staged, name)), exist_ok=True)
            with open(os.path.join(staged, name), "wb") as fh:
                fh.write(raw)
    step(f"{CODE}, the code of {version(new)}" + (f" in place of that of {version(old)}" if old else ""), not code, copy)
    if not dry:
        who = user(USER)
        if subprocess.run([path, "-IB", staged + "/__main__.py", "check"], user=who.pw_uid, group=who.pw_gid, extra_groups=[], cwd="/", env={"PATH": os.defpath}).returncode:
            if code:
                shutil.rmtree(staged)
            raise Refused("the check above says what to put right. The code and the service are as they were: run this again after that")
        if code:
            shutil.rmtree(CODE + ".old", ignore_errors=True)
            if old:
                os.rename(CODE, CODE + ".old")
            os.rename(staged, CODE)
            shutil.rmtree(CODE + ".old", ignore_errors=True)
    of_root(COMMAND, STARTS.format(python=path), 0o755, "the command for every user")

    if systemd:
        def is_(what):
            return subprocess.run(["systemctl", "--quiet", "is-" + what, "uncode-broker"], stderr=subprocess.DEVNULL).returncode == 0
        of_root(UNIT, SERVICE.format(python=path), 0o644, "the service")
        ran, enabled = is_("active"), is_("enabled")
        step("the service start, now and with the machine", enabled, lambda: run("systemctl", "enable", "--now", "uncode-broker"))
        step("the service start again with the new code", not (ran and code), lambda: run("systemctl", "restart", "uncode-broker"))
        until = time.monotonic() + 60
        while not dry and (ran and code or not enabled) and not broker.answers(SOCKET):
            if time.monotonic() > until:
                raise Refused("the broker did not answer within a minute: sudo journalctl -u uncode-broker says why")
            time.sleep(0.2)
        if enabled and not ran:
            print("The service is stopped: sudo systemctl start uncode-broker")
    else:
        print(f"systemd does not run here, so nothing starts the broker but you: sudo -u {USER} uncode serve")
    if not made:
        print("Everything was there already, and nothing was changed.")
    elif first and not dry:
        print(f"The two tools in {SETUP} are examples. {CODE}/_tree/OPERATE.md says how to put in your own.")
    return 0


def main(what, **options):
    try:
        return {"demo": demo, "setup": setup}[what](**options)
    except (Refused, OSError) as err:
        print(f"refused: {err}", file=sys.stderr)
        return 1
