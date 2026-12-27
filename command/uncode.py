#!/usr/bin/env python3
"""uncode: an agent asks, a rule or a person decides, and a log shows it.

  uncode demo                               see that happen, in a folder that is removed again

For the person who decides:
  uncode pending                            what waits for an answer
  uncode approve ID --key FILE              show it, ask, and sign a yes that is good for a day (--for 2h: shorter; --yes: do not ask)
  uncode deny ID --key FILE                 sign a no; it also takes back a yes, until the call starts
  uncode resolve ID --done TEXT             say how a call ended that was left started      (or --failed TEXT)
  uncode copy FOLDER                        the log and the rules, for whoever checks them
  uncode keygen FILE                        make your key; it prints the public half
  uncode status                             does it answer, what waits; exit code 0, 1 when a person is needed, 2 when it does not work

For whoever runs the broker (OPERATE.md):
  uncode setup --agent USER --person USER --key PUBLIC      as root: make the broker's user, folders, code and service (--dry-run: only say so)
  uncode as USER                            as root: a shell of the agent's user, apart from yours; start the agent there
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

SETUP = "/var/lib/uncode/setup.py"
# In the package the folders stand under uncode/_tree as they do in the repository.
HERE = os.path.dirname(os.path.realpath(__file__))
TREE = os.path.join(HERE, "_tree") if os.path.isdir(os.path.join(HERE, "_tree")) else os.path.dirname(HERE)
COMMANDS = {  # how many words each takes besides its options, its options with a value, and those of which it needs one
    "demo": (0, (), ()),
    "pending": (0, ("--socket",), ()),
    "approve": (1, ("--key", "--for", "--socket"), ("--key",)),
    "deny": (1, ("--key", "--socket"), ("--key",)),
    "resolve": (1, ("--done", "--failed", "--socket"), ("--done", "--failed")),
    "copy": (1, ("--socket",), ()),
    "keygen": (1, (), ()),
    "status": (0, ("--socket",), ()),
    "setup": (0, ("--agent", "--person", "--key"), ()),
    "as": (1, (), ()),
    "check": (0, ("--setup",), ()),
    "serve": (0, ("--setup",), ()),
    "accept-log": (0, ("--setup",), ()),
    "mcp": (0, ("--socket",), ()),
    "verify": (2, ("--head", "--kept"), ()),
}


def part(*where):
    """One program of the package, loaded from its place in the folders."""
    path = os.path.join(TREE, *where)
    spec = importlib.util.spec_from_file_location("uncode_" + os.path.splitext(where[-1])[0], path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read(what, args):
    """The words and the options after a command. A slip ends it with exit code 2 and one line that names it."""
    (count, known, needs), left, words, options = COMMANDS[what], list(args), [], {}

    def slip(why):
        print(f"uncode {what}: {why}. uncode help shows how to write it", file=sys.stderr)
        sys.exit(2)
    while left:
        arg = left.pop(0)
        if arg in ("--help", "-h"):
            print("\n".join(line for line in __doc__.splitlines() if line.startswith(f"  uncode {what} ")) + "\n\nuncode help lists every command")
            sys.exit(0)
        if (arg, what) in (("--dry-run", "setup"), ("--yes", "approve")):
            options[arg] = True
        elif arg in known:
            if not left or arg in options:
                slip(f"{arg} needs one value, once")
            options[arg] = left.pop(0)
        elif arg.startswith("-"):
            slip(f"there is no option {arg}")
        else:
            words.append(arg)
    if len(words) != count:
        slip(f"besides its options it takes {count} word{'' if count == 1 else 's'}, not {len(words)}")
    if needs and sum(name in options for name in needs) != 1:
        slip(f"it needs {' or '.join(needs)}")
    return words, options


def checked(args):
    """What the Python checker says of a log and its rules."""
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        part("verify", "verify.py").main(args)
    return json.loads(said.getvalue())


def verify(files, head=None, kept=None):
    """The Python checker alone. verify/verify.sh in the repository asks several that must agree."""
    if head is not None and not re.fullmatch("[0-9a-f]{64}", head):
        sys.exit("not verified: --head needs a stamp of 64 characters (0-9, a-f)")
    got = checked(files + ([kept] if kept is not None else []))
    if not got["ok"]:
        print(f"refused: {got['reason']}" + (f" (record {got['at']}, counted from 0)" if "at" in got else ""))
        return 1
    if head is not None and got["head"] != head:
        print(f"refused: the log ends at {got['head'][:16]}, not at the stamp you expected, {head[:16]}: records are missing or added")
        return 1
    print(f"ok: {got['records']} records, head {got['head']}")
    if head is None:
        print("No --head was given, so this cannot show whether the newest records were cut off.")
    print("One checker said so. For a verdict of several that share no code, use verify/verify.sh from the repository.")
    return 0


def main(argv):
    what = argv[0] if argv else ""
    if what in ("", "help", "--help", "-h"):
        print(__doc__)
        return 0 if what else 2
    if what not in COMMANDS:
        print(f"uncode: there is no command {what}. uncode help lists them", file=sys.stderr)
        return 2
    words, options = read(what, argv[1:])
    if what == "mcp":
        agent = part("broker", "agent.py")
        agent.mcp(agent.Broker(options.get("--socket", agent.SOCKET)), sys.stdin, sys.stdout)
        return 0
    if os.path.exists(os.path.join(HERE, "__init__.py")) and "uncode" not in sys.modules:
        # uncode setup starts this file by its path, and Python then knows no package. A setup imports uncode.ready.
        spec = importlib.util.spec_from_file_location("uncode", os.path.join(HERE, "__init__.py"), submodule_search_locations=[HERE])
        sys.modules["uncode"] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules["uncode"])
    if what == "check" and os.geteuid() == 0:
        return part("broker", "operate.py").main(what, setup=os.path.abspath(options.get("--setup", SETUP)))
    for name in ("--setup", "--socket"):
        if name in COMMANDS[what][1]:
            broker = part("broker", "broker.py")
            where = options.pop(name, SETUP if name == "--setup" else broker.SOCKET)
            return broker.main([what, where, *words, *(text for option in options.items() for text in option if text is not True)])
    if what == "keygen":
        return part("implementations", "python", "level-4", "keeper", "__init__.py").main(["keygen", *words])
    options = {name[2:].replace("-", "_"): value for name, value in options.items()}
    if what == "verify":
        return verify(words, **options)
    if what == "demo":
        options["check"] = checked
    if what == "as":
        options["name"] = words[0]
    return part("broker", "operate.py").main(what, **options)


def start():
    return main(sys.argv[1:])


if __name__ == "__main__":
    sys.exit(start())
