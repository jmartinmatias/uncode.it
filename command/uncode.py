#!/usr/bin/env python3
"""uncode: an agent asks, a rule or a person decides, and a log shows it.

  uncode demo                               see that happen, in a folder that is removed again

For the person who decides:
  uncode pending                            what waits for an answer
  uncode approve ID --key FILE              sign a yes      (deny: a no)
  uncode resolve ID --done TEXT             say how a call ended that was left started      (or --failed TEXT)
  uncode copy FOLDER                        the log and the rules, for whoever checks them
  uncode keygen FILE                        make your key; it prints the public half
  uncode status                             does it answer, what waits; exit code 0, 1 when a person is needed, 2 when it does not work

For whoever runs the broker (OPERATE.md):
  uncode setup --agent USER --person USER --key PUBLIC      as root: make the broker's user, folders, code and service (--dry-run: only say so)
  uncode check                              say what is unsafe about the setup, and run nothing
  uncode serve                              hold the tools and answer
  uncode accept-log                         go on with a log that is older than what the broker has started

For the agent:
  uncode mcp                                the tools of the broker, for an agent that speaks the Model Context Protocol

For whoever checks a log:
  uncode verify LOG RULES [--head STAMP] [--kept STAMPS]

--socket PATH and --setup PATH name another broker than the one at the usual place.
"""
import contextlib
import importlib.util
import io
import json
import os
import re
import sys

SOCKET, SETUP = "/run/uncode/broker.sock", "/var/lib/uncode/setup.py"
# In the package the folders stand under uncode/_tree as they do in the repository.
HERE = os.path.dirname(os.path.realpath(__file__))
TREE = os.path.join(HERE, "_tree") if os.path.isdir(os.path.join(HERE, "_tree")) else os.path.dirname(HERE)
OF_THE_BROKER = {"check": SETUP, "serve": SETUP, "accept-log": SETUP, "pending": SOCKET, "approve": SOCKET, "deny": SOCKET, "resolve": SOCKET, "copy": SOCKET, "status": SOCKET}


def part(*where):
    """One program of the package, loaded from its place in the folders."""
    path = os.path.join(TREE, *where)
    spec = importlib.util.spec_from_file_location("uncode_" + os.path.splitext(where[-1])[0], path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def take(args, name, otherwise=None):
    """The value of an option, taken out of the arguments."""
    if name not in args:
        return otherwise
    at = args.index(name)
    if at + 1 == len(args) or name in args[at + 1:]:
        sys.exit(f"uncode: {name} needs one value, once")
    value = args[at + 1]
    del args[at:at + 2]
    return value


def checked(args):
    """What the Python checker says of a log and its rules."""
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        part("verify", "verify.py").main(args)
    return json.loads(said.getvalue())


def verify(args):
    """The Python checker alone. It is one of three: verify/verify.sh in the repository asks for two that agree."""
    head, kept = take(args, "--head"), take(args, "--kept")
    if len(args) != 2 or any(a.startswith("-") for a in args):
        sys.exit("usage: uncode verify LOG RULES [--head STAMP] [--kept STAMPS]")
    if head is not None and not re.fullmatch("[0-9a-f]{64}", head):
        sys.exit("not verified: --head needs a stamp of 64 characters (0-9, a-f)")
    got = checked(args + ([kept] if kept is not None else []))
    if not got["ok"]:
        print(f"refused: {got['reason']}")
        return 1
    if head is not None and got["head"] != head:
        print(f"refused: the log ends at {got['head'][:16]}, not at the stamp you expected, {head[:16]}: records are missing or added")
        return 1
    print(f"ok: {got['records']} records, head {got['head']}")
    if head is None:
        print("No --head was given, so this cannot show whether the newest records were cut off.")
    print("One checker said so. For a verdict of two or three that share no code, use verify/verify.sh from the repository.")
    return 0


def main(argv):
    args = list(argv)
    what = args.pop(0) if args else ""
    if what in OF_THE_BROKER:
        where = take(args, "--setup" if OF_THE_BROKER[what] == SETUP else "--socket", OF_THE_BROKER[what])
        return part("broker", "broker.py").main([what, where, *args])
    if what == "mcp" and args in ([], ["--socket", args[-1] if args else ""]):
        agent = part("broker", "agent.py")
        agent.mcp(agent.Broker(args[-1] if args else SOCKET), sys.stdin, sys.stdout)
        return 0
    if what == "keygen" and len(args) == 1:
        return part("implementations", "python", "level-4", "keeper", "__init__.py").main(["keygen", args[0]])
    if what == "verify":
        return verify(args)
    if what == "demo" and not args:
        return part("broker", "operate.py").main("demo", check=checked)
    if what == "setup":
        options = {name: take(args, "--" + name) for name in ("agent", "person", "key")}
        if args in ([], ["--dry-run"]):
            return part("broker", "operate.py").main("setup", dry=bool(args), **options)
    print(__doc__)
    return 0 if what in ("help", "--help", "-h") else 2


def start():
    return main(sys.argv[1:])


if __name__ == "__main__":
    sys.exit(start())
