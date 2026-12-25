#!/usr/bin/env python3
"""nolo: a language where the model is part of the language, and nothing it writes is trusted unchecked.

  python3 nolo.py build <file.nolo> [--model-cmd CMD | --model-script replies.json] [--json]
  python3 nolo.py test  <file.nolo>... [--live] [--allow-effects] [--model-cmd CMD | --model-script replies.json] [--json]
  python3 nolo.py format <file>... [--check]     rewrite each file in the one standard layout
  python3 nolo.py ast <file>                     the program as a JSON tree
  python3 nolo.py edit <file> '<json operations>' [--verify]   change the program by operations
  python3 nolo.py pending <file>                 agent runs waiting for an approval
  python3 nolo.py approve|deny <file> <request id> --as <who> [--key <keyfile>]   answer a waiting request
  python3 nolo.py resolve <file> <request id> --as <who> (--done '<json result>' | --failed '<reason>')
                                                 say how an action with an unknown outcome ended
  python3 nolo.py keygen <keyfile> [--as <who>]  make a signing key: the secret goes to the file, the public key is printed
  python3 nolo.py audit <file>...                replay every recorded gate log against the file's rules

Text is the source of truth; ast and edit are the structured view of the same program, for agents.
An edit cannot produce broken syntax: every piece is parsed before anything is written, the file
is rewritten in the standard layout, and all operations apply or none does. Operations:
  {"op": "add", "text": "<one declaration>"}                    append (law, test, fn, example, ...)
  {"op": "replace", "kind": "fn", "name": "f", "text": "..."}   replace one declaration in place
  {"op": "remove", "kind": "law", "name": "l"}
  {"op": "rename", "from": "old", "to": "new"}                  every use, refused if "new" exists
  {"op": "set_budget", "value": 3}
--verify runs the tests after the edit and puts the file back if any fails.

A .nolo file is lunna (pure, checked by laws; see specs/lunna/LANGUAGE.md) plus four lines:

  needs model                      permission: without it the file may not call a model
  budget 5                         most model calls one run may make
  intent f(a, b) = "what f does"   the model writes the body
  example f(1, 2) == 3             what the body must satisfy, with every law that mentions f

and one function, ask(question, type): a model call at run time whose answer must have the stated
type ("Num", "Str", "Bool", or a list of allowed answers).

Agents: a model that works in steps, calling tools, until it gives an answer nolo accepts.

  tool order_status = "Look up the status of an order by its id"     expose the fn order_status
  agent decide(order_id, complaint) = "goal" uses order_status returns ["refund", "wait"] steps 5 check allowed

A tool is a pure function of the file, so an agent cannot read files, use the network or change
anything. Each step the model replies {"tool": name, "args": [...]} or {"answer": value}. An answer
is accepted only if it has the type after `returns` and, when `check f` is given, f(inputs...,
answer) is true; a refused answer goes back to the model with the reason. `steps` bounds the loop
(default 6) and every model reply counts against the budget. The whole run is recorded in the lock
file and replayed by `nolo test`, which executes the tool calls again.

The gate (uncode level 3) for every tool call:

  rule "lookups" free                                    no approval needed
  rule "refunds-over-50" approval by "person:ana"        someone on the list must approve; never the agent
  rule "delete-account" approval                         anyone other than the agent must approve
  rule "wire-over-10000" approval by "person:ana", "person:ben", "person:cho" needs 2     two different people
  tool refund_large = "Refund an order over 50" under "refunds-over-50"

  key "person:ana" = "d75a98...511a"                     ana's public key: her approvals must be signed

Once a file declares keys, an approval or denial counts only if it carries the approver's
signature (Ed25519) over the decision, the request, their name and the time. `nolo keygen` makes a
key pair; `nolo approve ... --key <keyfile>` signs with the secret in that file. nolo never prints
a secret key. When a file declares rules, every tool an agent uses must be `under` one. Each call is then written
to a sealed log as a request before it runs and as done after. A call whose rule needs approval
stops the run: `nolo pending` lists it, `nolo approve` or `nolo deny` answers it, and `nolo test
--live` continues the run from where it stopped. A denial goes back to the model as a refusal.
`nolo test` rebuilds the log and fails if it differs from the recorded one; `nolo audit` checks
the recorded logs against the rules as they are now.

Effects: tools that act on the outside world.

  needs effects
  fn send_refund(order) = if total(order) > 500 then fail("too large") else {order: order, amount: total(order)}
  effect send_refund = "Refund an order" under "refunds-over-50" runs "python3 refund.py" timeout 30

An effect has two halves. The pure function of the same name decides exactly what will be sent,
or refuses; it can be tested and given laws like any other function. The command only carries it
out: it reads {"effect", "payload", "request"} as JSON on stdin and prints its result. The model
chooses the arguments and nothing else. Every effect runs under a rule, so it goes through the
gate: request, approval if the rule wants one, then "start" is written to the log and saved to
disk before the command runs, and "done" with the result, or "fail", after. An effect runs only
with --live --allow-effects. `nolo test` never runs one: it replays the recorded result. If nolo
is interrupted between start and the outcome, it will not run the command again: `nolo resolve`
records what a person found. So one request reaches the outside world at most once.

build: for each intent the model proposes a body; nolo runs the examples and laws; failures go
back to the model with the counterexample, up to 4 attempts; a body that passes is frozen in
<file>.lock. test: runs with the frozen bodies and recorded answers, so it needs no model and
gives the same result every time (--live calls the model for answers not yet recorded).

The model is any command that reads a prompt on stdin and prints its answer (for example
`claude -p`), given with --model-cmd or the NOLO_MODEL_CMD variable. Zero dependencies.
"""
import contextlib
import datetime
import decimal
import errno
import hashlib
import importlib.util
import json
import math
import os
import re
import socket
import stat
import subprocess
import sys
import threading
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("lunna", os.path.join(HERE, "..", "lunna", "lunna.py"))
lunna = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lunna)
LunnaError = lunna.LunnaError
_gspec = importlib.util.spec_from_file_location("uncode_gate", os.path.join(HERE, "..", "python", "level-3", "gate", "__init__.py"))
gate = importlib.util.module_from_spec(_gspec)
_gspec.loader.exec_module(gate)
chain = gate._chain
MAX_ATTEMPTS = 4


def _at(xs, i):
    lunna.need(isinstance(i, int) and 0 <= i < len(xs), f"at: index {lunna.show(i)} is outside a list of {len(xs)}")
    return xs[i]


def _join(xs, sep):
    size = sum(len(x) for x in xs) + len(sep) * len(xs)
    lunna.need(size <= lunna.MAX_TEXT, f"a string of more than {lunna.MAX_TEXT} characters is too large")
    lunna.charge(size // 8)
    return sep.join(xs)


def sized(f):
    """f, charged by the size of its first argument: until 25 Dec 2026 these built-ins cost no steps
    for the text or list they read and made."""
    def run(xs, *rest):
        lunna.charge(len(xs) // 8)
        return f(xs, *rest)
    return run


EXTRA = {
    "at": (_at, 2), "floor": (lambda x: math.floor(x), 1),
    "slice": (sized(lambda xs, a, b: xs[a:b]), 3),
    "lower": (sized(lambda s: s.lower()), 1), "upper": (sized(lambda s: s.upper()), 1), "trim": (sized(lambda s: s.strip()), 1),
    "chars": (sized(lambda s: tuple(s)), 1), "split": (sized(lambda s, sep: tuple(s.split(sep))), 2),
    "join": (_join, 2),
}
for _n, (_f, _a) in EXTRA.items():
    lunna.BUILTINS[_n] = lunna.Builtin(_f, _a, _n)


# ---------------------------------------------------------------- what nolo puts on disk
# The storage contract is specs/level-neg2/STORAGE.md: write a new file, sync it, rename it to the
# name, sync the folder.

# What the sync of a folder answers on a system that cannot sync a folder at all.
NO_FOLDER_SYNC = {errno.EINVAL, errno.EBADF, errno.ENOTSUP, errno.EOPNOTSUPP}


def sync_dir(folder):
    """Put a folder's names on disk. (8 Dec 2026: every failure was dropped, so a save whose
    folder could not be put on disk returned as done. Now a failure is raised, as an OSError,
    and nothing is done only where the system cannot sync a folder at all, which is exactly: on
    Windows, the folder cannot be opened for reading (a permission error); on any system, the
    sync itself answers EINVAL, EBADF, ENOTSUP or EOPNOTSUPP. The keeper has the same rule.)"""
    try:
        fd = os.open(folder or ".", os.O_RDONLY)
    except PermissionError:
        if os.name == "nt":
            return
        raise
    try:
        os.fsync(fd)
    except OSError as err:
        if err.errno not in NO_FOLDER_SYNC:
            raise
    finally:
        os.close(fd)


def write_file(path, text):
    """Put text at path in the four steps of a save: a new file beside it, synced, renamed to the
    name, the folder synced. (8 Dec 2026: `format` and `edit` wrote over the source file itself,
    so a crash while they wrote could leave it cut.) The new file gets the mode of the old one.
    A path that is a link is followed, as before: the file it points to is the one replaced."""
    real = os.path.realpath(path) if os.path.islink(path) else path
    try:
        mode = stat.S_IMODE(os.stat(real).st_mode)
    except OSError:
        mode = None
    tmp = f"{real}.{os.getpid()}.{os.urandom(4).hex()}.tmp"
    try:
        with open(tmp, "x", encoding="utf-8") as fh:
            fh.write(text)
            fh.flush()
            if mode is not None and hasattr(os, "fchmod"):
                os.fchmod(fh.fileno(), mode)
            os.fsync(fh.fileno())
        os.replace(tmp, real)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
    settle(real)


def in_place(message):
    """An error that says a file was written and is not known to be on disk: it is in place, a
    reader sees it, and a power cut may still take it back."""
    err = LunnaError(message)
    err.in_place = True
    return err


def settle(path):
    """Sync the folder of path after path was put into it; when that fails, say so."""
    try:
        sync_dir(os.path.dirname(os.path.abspath(path)))
    except OSError as err:
        raise in_place(f"{path} is in place, but its folder could not be synced ({err.strerror or err}): "
                       "it is not known to survive a power cut") from None


@contextlib.contextmanager
def one_writer(folder):
    """Held for the moment in which a lock file is read again and replaced, so two nolo commands on one
    file take turns. The system gives it back when a process dies. Where a folder cannot be locked
    (Windows, some network disks) the save goes on without it."""
    fd = None
    try:
        import fcntl
        fd = os.open(folder, os.O_RDONLY)
        fcntl.flock(fd, fcntl.LOCK_EX)
    except (ImportError, OSError):
        pass
    try:
        yield
    finally:
        if fd is not None:
            os.close(fd)


class Model:
    """A model is a command, or a scripted list of replies for tests."""

    def __init__(self, cmd=None, script=None):
        self.cmd, self.script, self.calls = cmd, script, 0
        self.label = "script" if script is not None else (cmd or "none")

    def ask(self, prompt):
        self.calls += 1
        if self.script is not None:
            if not self.script:
                raise LunnaError("the scripted model has no reply left")
            return self.script.pop(0)
        if not self.cmd:
            raise LunnaError("no model configured: pass --model-cmd or set NOLO_MODEL_CMD")
        try:
            r = subprocess.run(self.cmd, shell=True, input=prompt, capture_output=True, text=True, timeout=180)
        except subprocess.TimeoutExpired:
            raise LunnaError("the model did not answer within 180 s")
        if r.returncode != 0:
            raise LunnaError(f"the model command failed: {r.stderr.strip()[:200]}")
        return r.stdout


def json_text(value, **kw):
    """JSON with characters as they are, or as \\u escapes when the value holds a lone surrogate,
    which has no UTF-8 form (29 Nov 2026). Read back, it is the same value either way."""
    text = json.dumps(value, ensure_ascii=False, **kw)
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        text = json.dumps(value, ensure_ascii=True, **kw)
    return text


def check_lock(lock, path):
    """A lock file has the shape nolo writes, or it is refused with the place that is wrong (29 Nov
    2026: a lock file edited by hand, by a model or by a merge into another shape crashed build,
    test, audit and pending with a Python error, in 51 of 720 damaged copies of the examples)."""
    def bad(where, want):
        raise LunnaError(f"{path}: {where} must be {want}; fix it or delete the lock file to record again")

    def texts(v, where):
        if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
            bad(where, "a list of texts")

    def fields(v, where, need, may=()):
        if not isinstance(v, dict):
            bad(where, "an object")
        for name, kind in list(need) + [f for f in may if f[0] in v]:
            if name not in v:
                bad(f"{where}.{name}", "present")
            x = v[name]
            if kind == "texts":
                texts(x, f"{where}.{name}")
            elif kind is int:
                if not isinstance(x, int) or isinstance(x, bool):
                    bad(f"{where}.{name}", "a whole number")
            elif not isinstance(x, kind):
                bad(f"{where}.{name}", {str: "a text", list: "a list", dict: "an object"}[kind])

    if not isinstance(lock, dict):
        bad("the lock file", "an object")
    for part in ("intents", "answers", "agents"):
        if part in lock and not isinstance(lock[part], dict):
            bad(part, "an object")
    for name, e in lock.get("intents", {}).items():
        fields(e, f"intents.{name}", [("hash", str), ("code", str)], [("attempts", int), ("model", str), ("rejected", list)])
    for key, e in lock.get("answers", {}).items():
        fields(e, f"answers.{key}", [("answer", str)], [("question", str), ("model", str)])
    for key, e in lock.get("agents", {}).items():
        where = f"agents.{key}"
        fields(e, where, [("agent", str), ("inputs", "texts"), ("replies", "texts"), ("log", "texts")],
               [("status", str), ("model", str), ("answer", str), ("head", str), ("gate", list), ("waiting", dict)])
        if e.get("status") in ("waiting", "stopped", "started"):
            fields(e, where, [("waiting", dict)])
            fields(e["waiting"], f"{where}.waiting", [("id", str), ("what", str), ("rule", str)])
        for i, rec in enumerate(e.get("gate", [])):
            fields(rec, f"{where}.gate[{i}]", [("entry", dict)])
            fields(rec["entry"], f"{where}.gate[{i}].entry", [("who", str), ("when", str), ("what", str)], [("detail", dict)])


class Source:
    def __init__(self, path):
        self.path = os.path.abspath(path)
        self.needs_model, self.budget, self.intents, self.examples, self.rest = False, 0, [], [], []
        self.tools, self.agents, self.dirty, self.rules, self.tool_rules, self.keys = {}, [], False, {}, {}, {}
        self.effects, self.needs_effects, self.allow_effects = {}, False, False
        self.build_path = os.path.join(os.path.dirname(self.path), f".{os.path.basename(self.path)}.{os.getpid()}.build.lunna")
        with open(path, encoding="utf-8") as fh:
            for n, line in enumerate(fh.read().split("\n"), 1):
                s = line.strip()
                m = re.match(r'^intent\s+(\w+)\(([^)]*)\)\s*=\s*"(.*)"\s*$', s)
                if s == "needs model":
                    self.needs_model = True
                elif s == "needs effects":
                    self.needs_effects = True
                elif re.match(r"^budget\s+\d+$", s):
                    self.budget = int(s.split()[1])
                elif m:
                    self.intents.append({"name": m.group(1), "params": m.group(2).strip(), "what": m.group(3), "line": n})
                elif s.startswith("intent "):
                    raise LunnaError(f'{path}:{n}: write an intent as: intent name(a, b) = "what it does"')
                elif s.startswith("example "):
                    self.examples.append(s[len("example "):])
                elif s.startswith(("tool ", "agent ", "rule ", "key ", "effect ")):
                    item = make_item(s, f"{path}:{n}")
                    if item["kind"] == "tool":
                        self.tools[item["name"]] = item["what"]
                        if item["under"]:
                            self.tool_rules[item["name"]] = item["under"]
                    elif item["kind"] == "effect":
                        self.tools[item["name"]] = item["what"]
                        self.tool_rules[item["name"]] = item["under"]
                        self.effects[item["name"]] = {"runs": item["runs"], "timeout": item["timeout"]}
                    elif item["kind"] == "key":
                        if item["name"] in self.keys:
                            raise LunnaError(f"{path}:{n}: {item['name']!r} has two keys")
                        self.keys[item["name"]] = item["value"]
                    elif item["kind"] == "rule":
                        if item["name"] in self.rules:
                            raise LunnaError(f"{path}:{n}: rule {item['name']!r} is declared twice")
                        self.rules[item["name"]] = {"approval": item["approval"], "approvers": list(item["approvers"]), "needs": item["needs"]}
                    else:
                        self.agents.append(item)
                else:
                    self.rest.append(line)
        self.lock_path = self.path + ".lock"
        self.lock = self.read_lock()
        self.known = self.texts(self.lock)  # what this command knows to be in the file
        for a in self.agents:
            for t in a["uses"]:
                if t not in self.tools:
                    raise LunnaError(f"{path}: agent {a['name']} uses {t!r}, which is not declared with a tool line")
                if self.rules and t not in self.tool_rules:
                    raise LunnaError(f'{path}: this file declares rules, so tool {t!r} must say which one it runs under: tool {t} = "..." under "<rule>"')
        if self.effects and not self.needs_effects:
            raise LunnaError(f"{path}: this file declares an effect, so it must say: needs effects")
        for rule in self.rules.values():  # once keys are declared, an approval counts only when signed by a key holder
            if rule["approval"] and self.keys:
                rule["keys"] = {w: k for w, k in self.keys.items() if not rule["approvers"] or w in rule["approvers"]} or dict(self.keys)
        for t, r in self.tool_rules.items():
            if r not in self.rules:
                raise LunnaError(f"{path}: tool {t!r} runs under {r!r}, which is not declared with a rule line")

    def key(self, intent, as_typed=False):
        """What a frozen body was written for: the intent and its examples, in the standard layout.
        (Until 25 Dec 2026 as they were typed, so `nolo format` made every frozen body of a file that
        was not in that layout count as changed, and the model had to write them again. A body frozen
        under the old key still counts while the text is as it was.)"""
        params, what = intent["params"], intent["what"]
        mine = [e for e in self.examples if re.search(rf"\b{intent['name']}\(", e)]
        if not as_typed:
            params = ", ".join(x.strip() for x in params.split(",") if x.strip())
            try:
                what = quote(lunna.unescape(f'"{what}"'))[1:-1]
                mine = [fmt(parse_expr(e, "example")) for e in mine]
            except LunnaError:
                pass  # what cannot be read is reported when the file is run
        text = json.dumps([intent["name"], params, what, mine], ensure_ascii=False)
        return hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()[:16]

    def frozen(self, intent):
        entry = self.lock["intents"].get(intent["name"])
        return entry["code"] if entry and entry["hash"] in (self.key(intent), self.key(intent, as_typed=True)) else None

    def read_lock(self):
        lock = {"intents": {}, "answers": {}, "agents": {}}
        if os.path.exists(self.lock_path):
            with open(self.lock_path, encoding="utf-8") as fh:
                found = json.load(fh)
            check_lock(found, self.lock_path)
            lock.update(found)
        return lock

    @staticmethod
    def texts(lock):
        """Each entry of a lock file as text, by its part and its name."""
        return {(part, k): json.dumps(v, sort_keys=True) for part in ("intents", "answers", "agents") for k, v in lock[part].items()}

    def save(self):
        """Write what this command changed, and keep what another command wrote since this one read the
        file. (25 Dec 2026: the whole file was written as this command knew it. An approval given
        while a run was busy was lost at that run's next save, and two runs started after one
        approval both carried the effect out, under one request id.) When both changed the same entry
        nothing is written: a "start" that cannot be saved means the command of the effect is not run."""
        with one_writer(os.path.dirname(self.lock_path)):
            there = self.read_lock()
            mine, theirs = self.texts(self.lock), self.texts(there)
            for part, k in set(mine) | set(theirs):
                was, here, found = (t.get((part, k)) for t in (self.known, mine, theirs))
                if found == was:
                    continue
                if found == here and not (part == "agents" and self.lock[part][k].get("status") == "started"):
                    continue
                if here != was:  # two "started" of one second are the same text, and only the first may act
                    raise LunnaError(f"{self.lock_path}: another nolo changed {part}.{k} while this one was at work; "
                                     "what this one had for it was not written. Run it again")
                if found is None:
                    del self.lock[part][k]
                else:
                    self.lock[part][k] = there[part][k]
            self.write_lock()

    def write_lock(self):
        # Written whole to a new file, then put in place: until 29 Nov 2026 the lock file was opened
        # for writing first, so a value that could not be written (a lone surrogate from a model
        # reply such as "A1\\ud800") left it cut in the middle and every later run refused it. Such a
        # value is now written as a \\u escape, which reads back as the same value.
        text = json_text(self.lock, indent=1, sort_keys=True)
        tmp = f"{self.lock_path}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
            fh.flush()
            os.fsync(fh.fileno())  # on the disk, not only handed to it: "started" must survive a power cut
        os.replace(tmp, self.lock_path)
        self.known = self.texts(self.lock)
        settle(self.lock_path)  # and the new name with it (8 Dec 2026: a failure here was dropped)

    def compose(self, bodies):
        tests = [f'test "example {i}: {e.replace(chr(34), chr(39))}" = {e}' for i, e in enumerate(self.examples, 1)]
        return "\n".join(bodies + self.rest + tests) + "\n"

    def run(self, bodies, unwritten=()):
        """Run the file with these bodies. unwritten: the intents that have no body yet. An example, a
        test or a law that reaches one, by name or through a function of the file, is left out until
        that intent is built. (25 Dec 2026: they were run and failed with "unknown name", so a file
        with two intents could not be built when an example or a law named the second.)"""
        build = self.build_path
        with open(build, "w", encoding="utf-8") as fh:
            fh.write(self.compose(bodies))
        try:
            lunna.MODULES.pop(os.path.abspath(build), None)
            try:
                lunna.load(build)
            finally:
                os.remove(build)  # read once: nothing is left behind when a long run is cut off
            if unwritten:
                m = lunna.load(build)  # kept in MODULES
                m.tests = [t for t in m.tests if not reaches(t[2], m.env, unwritten)]
                m.laws = [l for l in m.laws if not reaches(l[3], m.env, unwritten)]
            return lunna.run_file(build, lunna.lean_theorems(self.path))
        except (LunnaError, RecursionError) as err:
            return {"tests": 0, "laws": 0, "cases": 0, "cite_lean": 0,
                    "failures": [{"kind": "error", "name": "", "line": 0, "message": str(err)}]}


def reaches(e, env, targets):
    """Whether an expression can come to one of the names in targets, following the functions of the file."""
    seen, todo = set(), names_in(e, set())
    while todo:
        name = todo.pop()
        if name in targets:
            return True
        if name not in seen:
            seen.add(name)
            if isinstance(env.get(name), lunna.Closure):
                todo |= names_in(env[name].body, set())
    return False


CARD = None


def language_card():
    global CARD
    if CARD is None:
        with open(os.path.join(HERE, "..", "lunna", "AGENTS.md"), encoding="utf-8") as fh:
            CARD = fh.read()
    return CARD


def strip_code(reply, already_defined=()):
    """Keep only the fn and let declarations of a reply: a model may echo the file's tests and
    laws, or redefine a helper the file already has, and none of that belongs in the frozen body."""
    m = re.search(r"```[a-z]*\n(.*?)```", reply, re.S)
    code = (m.group(1) if m else reply).strip()
    keep = []
    for block in re.split(r"(?m)^(?=(?:fn|let|law|test|use)\b)", code):
        d = re.match(r"(fn|let)\s+(\w+)", block)
        if d and d.group(2) not in already_defined:
            keep.append(block.strip())
    return "\n".join(keep)


def body_faults(src, intent, code, earlier=()):
    """What a body written by the model may not hold: anything but fn and let, and a name that already
    means something in this program. (25 Dec 2026: a reply could define `all`, `len` or `compare`
    beside its function. The laws, examples, tests and `check` rules of the file then ran on the
    model's own version of it, so a wrong body passed: with `fn all(xs, p) = true` every law that
    says `all(...)` holds.)"""
    try:
        decls = lunna.Parser(lunna.tokenize(code, "the body"), "the body").program()
        before = {d[1] for b in earlier for d in lunna.Parser(lunna.tokenize(b, "a body"), "a body").program()}
    except LunnaError:
        return []  # what cannot be read is reported when the file is run
    kinds = {n: "a built-in function" for n in lunna.BUILTINS}
    kinds.update({n: "a function this file already has" for n in before})
    kinds.update({n: "a tool of this file" for n in src.tools})
    kinds.update({i["name"]: "another intent of this file" for i in src.intents if i is not intent})
    kinds.update({a["name"]: "an agent of this file" for a in src.agents})
    kinds.pop(intent["name"], None)  # its own name is the author's choice, a built-in's or a tool's included
    out = [f"the body may hold only fn and let, not {d[0]}" for d in decls if d[0] != "let"]
    return out + [f"the body defines {d[1]}, which is {kinds[d[1]]}: give your helper another name"
                  for d in decls if d[0] == "let" and d[1] in kinds]


def build_intent(src, intent, done_bodies, model, later=(), unwritten=()):
    """later: the frozen bodies of intents declared after this one; unwritten: those without a body yet."""
    laws = [l for l in src.rest if l.strip().startswith("law ") and re.search(rf"\b{intent['name']}\(", l)]
    mine = [e for e in src.examples if re.search(rf"\b{intent['name']}\(", e)]
    prompt = (
        "Write one function in the lunna language. Reply with lunna code only, no prose.\n\n"
        + language_card()
        + "\nExtra built-ins: at(list, index), slice(list, from, to), floor(x), lower(s), upper(s), trim(s), "
        "chars(s), split(s, separator), join(list_of_strings, separator).\n\n"
        f"Function to write: fn {intent['name']}({intent['params']}) = ...\n"
        f"What it must do: {intent['what']}\n"
        + ("It must satisfy these examples:\n" + "\n".join("  " + e for e in mine) + "\n" if mine else "")
        + ("It must satisfy these laws for every input of the stated types:\n" + "\n".join("  " + l.strip() for l in laws) + "\n" if laws else "")
        + "You may define helper functions with fn before it. A helper may not have the name of a built-in function "
        "or of anything else this program has.\n"
    )
    defined = set(re.findall(r"(?m)^(?:fn|let)\s+(\w+)", "\n".join(src.rest)))
    feedback, history = "", []
    for attempt in range(1, MAX_ATTEMPTS + 1):
        code = strip_code(model.ask(prompt + feedback), defined)
        if not re.search(rf"^fn\s+{intent['name']}\(", code, re.M):
            problems = [f"the reply does not define fn {intent['name']}("]
        else:
            problems = body_faults(src, intent, code, done_bodies + list(later))
            if not problems:
                result = src.run(done_bodies + [code] + list(later), unwritten)
                problems = [lunna.describe(f) for f in result["failures"]]
        history.append({"attempt": attempt, "code": code, "problems": problems})
        if not problems:
            return code, history
        feedback = ("\nYour previous attempt was:\n" + code + "\nIt failed these checks:\n"
                    + "\n".join("  " + p for p in problems) + "\nReply with corrected lunna code only.\n")
    return None, history


def cmd_build(src, model):
    if src.intents and not src.needs_model:
        raise LunnaError(f"{src.path}: it has intents but no 'needs model' line")
    report, bodies = [], []
    install(src, model, True, [0], [])
    for at, intent in enumerate(src.intents):
        code = src.frozen(intent)
        rest = [(i["name"], src.frozen(i)) for i in src.intents[at + 1:]]
        if code is not None:
            report.append({"intent": intent["name"], "status": "already frozen", "attempts": 0})
        else:
            code, history = build_intent(src, intent, bodies, model, [c for _, c in rest if c is not None],
                                         {n for n, c in rest if c is None})
            if code is None:
                report.append({"intent": intent["name"], "status": "failed", "attempts": len(history), "history": history})
                return report, False
            src.lock["intents"][intent["name"]] = {"hash": src.key(intent), "code": code, "attempts": len(history),
                                                   "model": model.label, "rejected": history[:-1]}
            src.save()
            report.append({"intent": intent["name"], "status": "frozen", "attempts": len(history)})
        bodies.append(code)
    return report, True


def parse_answer(reply, kind):
    text = reply.strip().strip('"').strip()
    if isinstance(kind, tuple):
        for option in kind:
            if text.lower() == option.lower():
                return option
        raise LunnaError(f"the model answered {text[:60]!r}, which is not one of {lunna.show(kind)}")
    if kind == "Str":
        return text
    if kind == "Bool":
        if text.lower() in ("true", "yes"):
            return True
        if text.lower() in ("false", "no"):
            return False
        raise LunnaError(f"the model answered {text[:60]!r}, which is not true or false")
    if kind == "Num":
        try:
            return int(text) if re.fullmatch(r"-?\d+", text) else float(text)
        except ValueError:
            raise LunnaError(f"the model answered {text[:60]!r}, which is not a number")
    raise LunnaError(f'ask: unknown type {lunna.show(kind)} (use "Num", "Str", "Bool" or a list of answers)')


def make_ask(src, model, live, used):
    def ask(question, kind):
        lunna.need(isinstance(question, str), "ask: the question must be text")
        lunna.need(kind in ("Num", "Str", "Bool") if isinstance(kind, str) else
                   isinstance(kind, tuple) and len(kind) > 0 and all(isinstance(o, str) for o in kind),
                   'ask: the kind of answer must be "Num", "Str", "Bool" or a list of texts')
        if not src.needs_model:
            raise LunnaError("ask: this file has no 'needs model' line")
        key = hashlib.sha256(json.dumps([question, lunna.show(kind)], ensure_ascii=False).encode("utf-8", "surrogatepass")).hexdigest()[:16]
        if key in src.lock["answers"]:
            return parse_answer(src.lock["answers"][key]["answer"], kind)
        if not live:
            raise LunnaError(f"ask: no recorded answer for {question[:50]!r}; run again with --live")
        if used[0] >= src.budget:
            raise LunnaError(f"ask: the budget of {src.budget} model call(s) is spent")
        used[0] += 1
        form = ("one of: " + ", ".join(kind)) if isinstance(kind, tuple) else {"Num": "a number", "Bool": "true or false", "Str": "a short text"}.get(kind, "a short text")
        reply = model.ask(f"{question}\nAnswer with only {form}, nothing else.")
        value = parse_answer(reply, kind)
        src.lock["answers"][key] = {"question": question, "answer": reply.strip(), "model": model.label}
        return value
    return ask


MAX_DEPTH = 100


def too_deep(v):
    """Whether a value read from outside nolo nests lists and objects more than MAX_DEPTH deep. Without
    this bound a model reply or an effect result like [[[[...]]]] ran Python past its recursion limit
    (29 Nov 2026), and the whole test failed instead of the reply being refused."""
    todo = [(v, 0)]
    while todo:
        x, d = todo.pop()
        if d > MAX_DEPTH:
            return True
        if isinstance(x, list):
            todo.extend((y, d + 1) for y in x)
        elif isinstance(x, dict):
            todo.extend((y, d + 1) for y in x.values())
    return False


def load_outside(text, constants=True):
    """JSON from a model or a command: the value, or ValueError when it is not JSON or nests too deep."""
    try:
        v = json.loads(text) if constants else json.loads(text, parse_constant=lambda c: None)
    except RecursionError:
        raise ValueError("nested too deep")
    if too_deep(v):
        raise ValueError("nested too deep")
    return v


def to_value(v):
    if isinstance(v, list):
        return tuple(to_value(x) for x in v)
    if isinstance(v, dict):
        return {str(k): to_value(x) for k, x in v.items()}
    return v


def typed_answer(v, returns):
    if isinstance(returns, tuple):
        if isinstance(v, str) and v in returns:
            return v
        raise LunnaError(f"it must be one of {lunna.show(returns)}")
    ok = {"Num": lunna.is_num(v), "Str": isinstance(v, str), "Bool": isinstance(v, bool)}[returns]
    if not ok:
        raise LunnaError({"Num": "it must be a number", "Str": "it must be a text", "Bool": "it must be true or false"}[returns])
    return v


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def plain(v):
    """A lunna value as plain data the gate can hash and the lock file can hold."""
    if isinstance(v, (tuple, list)):
        return [plain(x) for x in v]
    if isinstance(v, dict):
        return {str(k): plain(x) for k, x in v.items()}
    if v is None or isinstance(v, (bool, int, str)) or (isinstance(v, float) and math.isfinite(v)):
        return v
    return lunna.show(v)


def run_effect(src, name, payload, rid):
    """Carry one effect out: the declared command gets the payload as JSON on stdin and prints its result."""
    fx = src.effects[name]
    try:
        r = subprocess.run(fx["runs"], shell=True, input=json_text({"effect": name, "payload": payload, "request": rid}),
                           capture_output=True, text=True, timeout=fx["timeout"], cwd=os.path.dirname(src.path))
    except subprocess.TimeoutExpired:
        return {"ok": False, "reason": f"no answer within {fx['timeout']} s: outcome unknown"}
    except OSError as err:
        return {"ok": False, "reason": f"the command could not be run: {err}"[:300]}
    if r.returncode != 0:
        return {"ok": False, "reason": f"the command ended with code {r.returncode}: {r.stderr.strip()[:200]}"}
    text = r.stdout.strip()[:4000]
    try:
        result = load_outside(text, constants=False)
    except ValueError:
        result = text
    return {"ok": True, "result": result}


def cmd_resolve(src, prefix, who, done, failed):
    """A person records how a started action ended, after checking the outside world."""
    if len(prefix) < 6:
        raise LunnaError("give at least 6 characters of the request id, so one keystroke cannot pick a request; see nolo pending")
    hits = [r for r in src.lock["agents"].values() if r.get("status") == "started" and r["waiting"]["id"].startswith(prefix)]
    if len(hits) != 1:
        raise LunnaError(f"{'no' if not hits else 'more than one'} started action with an unknown outcome starts with {prefix!r}; see nolo pending")
    if (done is None) == (failed is None):
        raise LunnaError("say how it ended: --done '<json result>' or --failed '<reason>'")
    r, log = hits[0], tuple(hits[0]["gate"])
    rid, at = r["waiting"]["id"], max(utc_now(), log[-1]["entry"]["when"])
    try:
        if done is not None:
            try:
                found = load_outside(done, constants=False)
            except ValueError:
                found = done
            log = gate.done(src.rules, log, rid, at, {"resolved_by": who, "result": found})
        else:
            log = gate.fail(src.rules, log, rid, at, f"resolved by {who}: {failed}")
    except ValueError as err:
        raise LunnaError(str(err))
    r["gate"], r["head"], r["status"] = list(log), chain.head(log), "stopped"
    src.save()
    return {"ok": True, "request": rid, "what": r["waiting"]["what"], "by": who, "outcome": "done" if done is not None else "failed"}


def waiting_runs(src):
    out = []
    for r in src.lock["agents"].values():
        if r.get("status") not in ("waiting", "stopped", "started"):
            continue
        w = dict(agent=r["agent"], inputs=r["inputs"], state=r["status"], **r["waiting"])
        try:
            w["approved_by"] = gate.approvals(src.rules, tuple(r["gate"]), w["id"])
            w["standing"] = gate.status(src.rules, tuple(r["gate"]), w["id"])
        except ValueError:
            w["approved_by"], w["standing"] = [], "the stored log does not check out"
        w["needs"] = gate._count(src.rules, w["rule"])
        out.append(w)
    return out


# What a killed keygen leaves (7 Dec 2026). The rule is the one the keeper uses for what killed
# writers leave (implementations/python/level-4/keeper, _own, _tag, _pid_alive, _sweep_keys), so
# either removes what the other left: a name says where its file was made and by which process,
# and the file goes only when that was here and the process is gone.
def pid_namespace():
    """The pid namespace of this process, where the system says it (Linux), else ""."""
    try:
        return os.readlink("/proc/self/ns/pid")
    except OSError:
        return ""


def host_tag():
    """Eight characters that stand for this host and pid namespace: the keeper's tag."""
    return hashlib.sha256((socket.gethostname() + "\n" + pid_namespace()).encode("utf-8", "replace")).hexdigest()[:8]


def thread_state(file):
    try:
        with open(file, encoding="ascii", errors="replace") as fh:
            return fh.read().rsplit(")", 1)[1].split()[0]
    except (OSError, IndexError):
        return ""


def pid_alive(pid):
    """Whether a process with this pid runs on this machine. One that has ended and was not
    collected by its parent yet (every thread a zombie) does not count."""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        pass  # it exists; we may not signal it
    try:
        threads = os.listdir(f"/proc/{pid}/task")
    except OSError:
        threads = []
    states = [s for s in (thread_state(f"/proc/{pid}/task/{t}/stat") for t in threads) if s]
    if states:
        return not all(s in ("Z", "X") for s in states)
    return thread_state(f"/proc/{pid}/stat") != "Z"


def sweep_keys(folder):
    """Remove what killed keygens left in folder: files named `<key file>.new.<pid>.<8 hex>.<tag>`,
    when the tag is this host and pid namespace and that process is gone. Such a file holds a
    secret key, or part of one. A file of a keygen that is still running, one made somewhere
    else, one named without a tag, and anything that is not a regular file is left alone. No
    file is opened or read here."""
    try:
        names = os.listdir(folder)
    except OSError:
        return
    tag = host_tag()
    for name in names:
        head, found, rest = name.rpartition(".new.")
        parts = rest.split(".")
        if not (found and head and len(parts) == 3 and parts[0].isascii() and parts[0].isdigit() and len(parts[0]) <= 10
                and len(parts[1]) == 8 and parts[2] == tag):
            continue
        file = os.path.join(folder, name)
        try:
            if not stat.S_ISREG(os.lstat(file).st_mode) or int(parts[0]) > 2 ** 31 - 1 or pid_alive(int(parts[0])):
                continue
            os.remove(file)
        except OSError:
            pass


def cmd_keygen(path, who):
    """A new Ed25519 key pair. The secret is written to the file, readable by its owner only, and never shown.
    Before anything else it removes what a killed keygen left in the folder (see sweep_keys)."""
    sweep_keys(os.path.dirname(os.path.abspath(path)))
    if os.path.exists(path):
        raise LunnaError(f"{path} exists; a key file is never overwritten")
    secret = os.urandom(32).hex()
    # (8 Dec 2026: the key was written straight into the key file and not synced, so a power cut
    # could leave a key file that was empty or cut. Now the four steps of a save: a new file,
    # readable by its owner only from the moment it is made, synced, then linked to the name,
    # which fails when the name is taken and so never replaces a key, then the folder synced.)
    # (7 Dec 2026: the name was <key file>.new.<pid>.<8 hex>. It now ends in the tag of this host
    # and pid namespace, so a later keygen can tell whose file it is.)
    mine = f"{path}.new.{os.getpid()}.{os.urandom(4).hex()}.{host_tag()}"
    try:
        fd = os.open(mine, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as fh:
            fh.write(secret + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.link(mine, path)
    except FileExistsError:
        raise LunnaError(f"{path} exists; a key file is never overwritten") from None
    finally:
        try:
            os.remove(mine)
        except OSError:
            pass
    try:
        sync_dir(os.path.dirname(os.path.abspath(path)))
    except OSError as err:
        # Nobody has seen the public key yet: the key is taken back, so nothing is left half made.
        try:
            os.remove(path)
        except OSError:
            pass
        raise LunnaError(f"cannot make a key at {path}: its folder could not be synced ({err.strerror or err}); "
                         "the key file was removed") from None
    public = gate._signature.public_key(secret)
    return {"ok": True, "keyfile": path, "public_key": public, "declare": f'key {quote(who or "person:<name>")} = "{public}"'}


def read_secret(path):
    try:
        with open(path, encoding="utf-8") as fh:
            secret = fh.read().strip()
    except OSError:
        raise LunnaError(f"cannot read the key file {path}")
    try:
        gate._signature.public_key(secret)
    except ValueError:
        raise LunnaError(f"{path} does not hold a signing key (64 hex characters)")
    return secret


def cmd_answer(src, prefix, who, kind, keyfile=None):
    """Write an approval or a denial of a waiting request into its run's gate log. The gate decides if who may."""
    hits = [r for r in src.lock["agents"].values() if r.get("status") == "waiting" and r["waiting"]["id"].startswith(prefix)]
    if len(hits) != 1:
        raise LunnaError(f"{'no' if not hits else 'more than one'} waiting request starts with {prefix!r}; see nolo pending")
    r, log = hits[0], tuple(hits[0]["gate"])
    rid = r["waiting"]["id"]
    try:
        standing = gate.status(src.rules, log, rid)
    except ValueError as err:
        raise LunnaError(str(err))
    if standing != "waiting":
        raise LunnaError(f"this request is already {standing}; run the file again with --live")
    at = max(utc_now(), log[-1]["entry"]["when"])
    signed = bool(src.rules.get(r["waiting"]["rule"], {}).get("keys"))
    if signed and not keyfile:
        raise LunnaError(f"rule {r['waiting']['rule']!r} needs a signed answer: add --key <your key file>")
    sig = None
    if keyfile:
        sig = gate._signature.sign(gate.approval_message("approval" if kind == "approve" else "denial", rid, who, at), read_secret(keyfile))
    try:
        log = (gate.approve if kind == "approve" else gate.deny)(src.rules, log, who, rid, at, sig)
    except ValueError as err:
        if "bad signature" in str(err):
            raise LunnaError(f"gate: bad signature: the key in {keyfile} is not the one this file declares for {who}")
        raise LunnaError(str(err))
    r["gate"], r["head"] = list(log), chain.head(log)
    src.save()
    standing = gate.status(src.rules, log, rid)
    return {"ok": True, "request": rid, "what": r["waiting"]["what"], "rule": r["waiting"]["rule"], "by": who, "standing": standing,
            "approved_by": gate.approvals(src.rules, log, rid), "needs": gate._count(src.rules, r["waiting"]["rule"]),
            "decision": "approved" if kind == "approve" else "denied", "signed": sig is not None}


def cmd_audit(src):
    """Check every recorded gate log against the rules of the file as it is now."""
    out = []
    for r in src.lock["agents"].values():
        if "gate" not in r:
            continue
        log = tuple(r["gate"])
        try:
            verdict = gate.audit(src.rules, log)
            if verdict["ok"] and chain.head(log) != r.get("head"):
                verdict = {"ok": False, "at": len(log), "reason": "the log was cut or the recorded head changed"}
        except Exception as err:  # a lock file edited into a shape the gate cannot read
            verdict = {"ok": False, "at": 0, "reason": f"unreadable log: {err}"}
        out.append({"agent": r["agent"], "inputs": r["inputs"], "status": r.get("status"), "records": len(log), "head": r.get("head"), **verdict})
    return out


def agent_prompt(src, a, args, log):
    form = ("one of " + ", ".join(json.dumps(o, ensure_ascii=False) for o in a["returns"])) if isinstance(a["returns"], tuple) else {"Num": "a number", "Str": "a text", "Bool": "true or false"}[a["returns"]]
    lines = [f"You are the agent {a['name']}. Goal: {a['what']}", "Inputs:"]
    lines += [f"  {n} = {lunna.show(v)}" for n, v in zip(a["params"], args)]
    lines.append("Tools, one call per reply:")
    lines += [f"  {t}: {src.tools[t]}" + (" (this acts on the outside world)" if t in src.effects else "")
              + (" (a person must approve each call)" if gate._needs(src.rules, src.tool_rules.get(t, "")) else "")
              for t in a["uses"]]
    lines.append('Reply with one JSON object and nothing else: {"tool": "<name>", "args": [...]} to call a tool, '
                 f'or {{"answer": ...}} to finish. The answer must be {form}.')
    if log:
        lines.append("What happened so far:")
        lines += [f"  {i}. {entry}" for i, entry in enumerate(log, 1)]
    return "\n".join(lines) + "\n"


def make_agent(src, a, model, live, used, runs):
    def run(*args):
        for x in args:
            lunna.weigh(x)  # what is shown to the model and recorded is charged like show itself
        # surrogatepass: the same bytes for any valid text, so recorded runs keep their keys, and no
        # error for a lone surrogate (29 Nov 2026: one in an input made the agent fail as "<agent> cannot take string")
        key = hashlib.sha256(json.dumps([a["name"], [lunna.show(x) for x in args]], ensure_ascii=False).encode("utf-8", "surrogatepass")).hexdigest()[:16]
        record = src.lock["agents"].get(key)
        replay = list(record["replies"]) if record else None
        if replay is None and not live:
            raise LunnaError(f"agent {a['name']}: no recorded run for these inputs; run again with --live")
        env = lunna.MODULES[os.path.abspath(src.build_path)].env
        log, replies, tool_calls = [], [], 0
        actor, glog, rec_gate = "agent:" + a["name"], (), (record or {}).get("gate", [])
        waiting = bool(record) and record.get("status") in ("waiting", "stopped", "started")

        def when():
            """The time of the next gate record: the recorded one on a replay, the clock on a live run."""
            if len(glog) < len(rec_gate):
                return rec_gate[len(glog)]["entry"]["when"]
            if not live:
                raise LunnaError(f"agent {a['name']}: the recorded run has no time for this step; run again with --live")
            return max(utc_now(), glog[-1]["entry"]["when"] if glog else "")

        def entry(status, **more):
            out = {"agent": a["name"], "inputs": [lunna.show(x) for x in args], "replies": replies, "log": log, "model": model.label,
                   "status": status}
            if src.rules:
                out.update(gate=list(glog), head=chain.head(glog))
            out.update(more)
            return out

        def fits(over=False):
            """The log built so far must be the recorded one, as far as both go; over: all of the
            recorded one is used up. (25 Dec 2026: this was looked at only at the end of a finished
            run. After a change to the program the rebuilt request had another id, so its recorded
            start was not found: `nolo test` put the shorter log over the recorded one and said to
            run again with --live --allow-effects, and that carried the effect out a second time.)"""
            same = 0
            while same < min(len(glog), len(rec_gate)) and glog[same] == rec_gate[same]:
                same += 1
            if same == (len(rec_gate) if over else min(len(glog), len(rec_gate))):
                return
            acts, began, lost = {}, [], False  # lost: something was started after the point where the two part
            for i, rec in enumerate(rec_gate):
                e = rec["entry"]
                d = e.get("detail") or {}
                if d.get("kind") == "request":
                    acts[str(rec.get("seal"))] = e["what"]
                elif d.get("kind") == "start":
                    began.append(f"{acts.get(str(d.get('ref')), 'an effect')} at {e['when']}")
                    lost = lost or i >= same
            if waiting and not lost:
                return  # it stopped before anything after that point was started: asking anew loses nothing
            raise LunnaError(f"agent {a['name']}: the gate log of this run no longer matches the recorded one "
                             "(the program, the rules or the lock file changed)"
                             + (f". Already started in the recorded run: {'; '.join(began)}. Nothing was run again and the record is kept. "
                                "Put the program back, or delete this run from the lock file to act anew" if began else ""))

        for _ in range(a["steps"]):
            if replay is not None and not replay and waiting and live:
                fits(over=True)
                replay = None  # the recorded part of a run that stopped for an approval is over: carry on with the model
            if replay is not None:
                if not replay:
                    if waiting:
                        raise LunnaError(f"agent {a['name']}: this run stopped for an approval and has more to do; run again with --live")
                    raise LunnaError(f"agent {a['name']}: the recorded run no longer fits the program; delete it from the lock file and run with --live")
                reply = replay.pop(0)
            else:
                if used[0] >= src.budget:
                    raise LunnaError(f"agent {a['name']}: the budget of {src.budget} model call(s) is spent")
                used[0] += 1
                reply = model.ask(agent_prompt(src, a, args, log))
            replies.append(reply.strip())
            try:
                msg = load_outside(reply[reply.index("{"):reply.rindex("}") + 1])
            except ValueError as err:
                log.append(f"your reply was not one JSON object of at most {MAX_DEPTH} levels" if str(err) == "nested too deep"
                           else "your reply was not one JSON object")
                continue
            try:  # text with a lone surrogate cannot be sealed in a record (6 Dec 2026), so it goes back as a mistake
                json.dumps(msg, ensure_ascii=False).encode("utf-8")
            except UnicodeEncodeError:
                log.append("your reply holds text that is not valid Unicode (a lone surrogate); send it again without")
                continue
            if "tool" in msg:
                # A reply whose tool is not a name or whose arguments are not a list goes back to the model
                # as a mistake, like a reply that is not JSON (29 Nov 2026: {"tool": "x", "args": true}
                # raised a Python error inside the agent, reported as "<caller> cannot take string").
                if not isinstance(msg["tool"], str) or not isinstance(msg.get("args", []), list):
                    log.append('your reply must name a tool and give its arguments as a list: {"tool": "name", "args": [...]}')
                    continue
                name, targs = msg["tool"], [to_value(x) for x in msg.get("args", [])]
                shown = f"{name}({', '.join(lunna.show(x) for x in targs)})"
                if name not in a["uses"]:
                    log.append(f"{shown}: refused, {name} is not one of your tools")
                    continue
                rid, payload = None, None
                if name in src.effects:  # the pure half decides what will be sent, or refuses, before anything is asked
                    try:
                        payload = plain(lunna.weigh(lunna.call(lunna.lookup(env, name, 0), targs)))
                    except LunnaError as err:
                        log.append(f"{shown}: refused, {err}")
                        continue
                if src.rules:
                    rule = src.tool_rules[name]
                    data = {"tool": name, "args": [plain(x) for x in targs]}
                    if name in src.effects:
                        data["payload"] = payload
                    try:
                        glog = gate.request(src.rules, glog, actor, shown, rule, when(), data)
                        rid = chain.head(glog)
                        while len(glog) < len(rec_gate):  # the answers people gave to this request, in the order recorded
                            nxt = rec_gate[len(glog)]["entry"]
                            d = nxt.get("detail") if isinstance(nxt.get("detail"), dict) else {}
                            if d.get("ref") != rid or d.get("kind") not in ("approval", "denial"):
                                break
                            answer = gate.approve if d["kind"] == "approval" else gate.deny
                            glog = answer(src.rules, glog, nxt["who"], rid, nxt["when"], d.get("sig"))
                        standing = gate.status(src.rules, glog, rid)
                    except ValueError as err:
                        raise LunnaError(f"agent {a['name']}: {err}")
                    fits()
                    if standing == "waiting":
                        src.lock["agents"][key] = entry("waiting", waiting={"id": rid, "what": shown, "rule": rule})
                        src.dirty = True
                        got, want = len(gate.approvals(src.rules, glog, rid)), gate._count(src.rules, rule)
                        raise LunnaError(f"agent {a['name']}: {shown} waits for an approval under rule {rule!r}"
                                        + (f" ({got} of {want} given). " if want > 1 else ". ") +
                                        f"Answer with: nolo approve <file> {rid[:12]} --as <who>, then run again with --live")
                    if standing == "denied":
                        log.append(f"{shown}: refused, {glog[-1]['entry']['who']} denied it under rule {rule}")
                        continue
                tool_calls += 1
                if name in src.effects:
                    def stop(status, message):
                        src.lock["agents"][key] = entry(status, waiting={"id": rid, "what": shown, "rule": rule})
                        src.save()
                        return LunnaError(f"agent {a['name']}: {shown} {message}")

                    def recorded(kind):
                        if len(glog) < len(rec_gate):
                            e = rec_gate[len(glog)]["entry"]
                            d = e.get("detail") if isinstance(e.get("detail"), dict) else {}
                            if d.get("ref") == rid and d.get("kind") == kind:
                                return e
                        return None

                    begun = recorded("start")
                    if begun:  # this already happened: read what was recorded, never run it again
                        glog = gate.start(src.rules, glog, rid, begun["when"])
                        ended, broke = recorded("done"), recorded("failure")
                        if ended:
                            glog = gate.done(src.rules, glog, rid, ended["when"], ended["detail"].get("result"))
                            log.append(f"{shown} returned {lunna.show(to_value(ended['detail'].get('result')))}")
                        elif broke:
                            glog = gate.fail(src.rules, glog, rid, broke["when"], broke["detail"].get("reason", ""))
                            log.append(f"{shown} failed: {broke['detail'].get('reason', '')}")
                        else:
                            raise stop("started", "was started and its outcome was never recorded. It will not be run again. Check the outside "
                                                  f"world, then: nolo resolve <file> {rid[:12]} --as <who> --done '<result>' or --failed '<reason>'")
                        continue
                    if not (live and src.allow_effects):
                        raise stop("stopped", "is allowed and would now act on the outside world. Run again with --live --allow-effects")
                    glog = gate.start(src.rules, glog, rid, when())
                    src.lock["agents"][key] = entry("started", waiting={"id": rid, "what": shown, "rule": rule})
                    try:
                        src.save()  # on disk before the command runs: a crash from here on cannot lead to a second run
                    except LunnaError as err:
                        if not getattr(err, "in_place", False):
                            raise
                        # (8 Dec 2026) "started" is written and not known to be on disk: the command
                        # must not run, or a power cut could let it run a second time.
                        raise in_place(f"agent {a['name']}: {shown} was not run: {err}. The lock file says it was started: "
                                       f"nolo resolve <file> {rid[:12]} --as <who> --failed 'not run'") from None
                    outcome = run_effect(src, name, payload, rid)
                    if outcome["ok"]:
                        glog = gate.done(src.rules, glog, rid, when(), outcome["result"])
                        log.append(f"{shown} returned {lunna.show(to_value(outcome['result']))}")
                    else:
                        glog = gate.fail(src.rules, glog, rid, when(), outcome["reason"])
                        log.append(f"{shown} failed: {outcome['reason']}")
                    src.lock["agents"][key] = entry("stopped", waiting={"id": rid, "what": shown, "rule": rule})
                    try:
                        src.save()
                    except LunnaError as err:
                        if not getattr(err, "in_place", False):
                            raise
                        raise in_place(f"agent {a['name']}: {shown} ran and its outcome is in the lock file; {err}") from None
                    continue
                try:
                    result = lunna.weigh(lunna.call(lunna.lookup(env, name, 0), targs))
                except LunnaError as err:
                    log.append(f"{shown} failed: {err}")
                    continue
                if rid:
                    glog = gate.done(src.rules, glog, rid, when())
                log.append(f"{shown} returned {lunna.show(result)}")
            elif "answer" in msg:
                try:
                    value = typed_answer(to_value(msg["answer"]), a["returns"])
                except LunnaError as err:
                    log.append(f"answer {json.dumps(msg['answer'], ensure_ascii=False)} refused: {err}")
                    continue
                if a["check"] and lunna.call(lunna.lookup(env, a["check"], 0), list(args) + [value]) is not True:
                    log.append(f"answer {lunna.show(value)} refused: it breaks the rule {a['check']}")
                    continue
                if src.rules and record is not None:
                    fits(over=True)
                if src.rules and record is not None and not waiting and chain.head(glog) != record.get("head"):
                    raise LunnaError(f"agent {a['name']}: the gate log of this run no longer matches the recorded one "
                                    "(the program, the rules or the lock file changed)")
                if record is None or waiting:
                    src.lock["agents"][key] = entry("done", answer=lunna.show(value))
                    src.dirty = True
                runs.append({"agent": a["name"], "inputs": [lunna.show(x) for x in args], "steps": len(replies),
                             "tool_calls": tool_calls, "refused": sum("refused" in e for e in log), "answer": lunna.show(value),
                             **({"gate_records": len(glog), "head": chain.head(glog)} if src.rules else {})})
                return value
            else:
                log.append('your reply had neither "tool" nor "answer"')
        raise LunnaError(f"agent {a['name']}: no accepted answer within {a['steps']} steps. Log: " + " | ".join(log)[:400])
    return run


def install(src, model, live, used, runs):
    lunna.BUILTINS["ask"] = lunna.Builtin(make_ask(src, model, live, used), 2, "ask", host=True)
    for a in src.agents:
        lunna.BUILTINS[a["name"]] = lunna.Builtin(make_agent(src, a, model, live, used, runs), len(a["params"]), a["name"], host=True)


def cmd_test(src, model, live):
    bodies = []
    for intent in src.intents:
        code = src.frozen(intent)
        if code is None:
            return {"file": os.path.relpath(src.path), "tests": 0, "laws": 0, "cases": 0, "cite_lean": 0, "model_calls": 0,
                    "failures": [{"kind": "error", "name": intent["name"], "line": intent["line"],
                                  "message": f"intent {intent['name']} has no frozen body, or its text or examples changed: run nolo build"}]}
        faults = body_faults(src, intent, code, bodies)
        if faults:
            return {"file": os.path.relpath(src.path), "tests": 0, "laws": 0, "cases": 0, "cite_lean": 0, "model_calls": 0,
                    "failures": [{"kind": "error", "name": intent["name"], "line": intent["line"],
                                  "message": f"intent {intent['name']}: {f}; delete its frozen body from the lock file and run nolo build"} for f in faults]}
        bodies.append(code)
    used, runs, before = [0], [], len(src.lock["answers"])
    install(src, model, live, used, runs)
    result = src.run(bodies)
    for a in src.agents:
        lunna.BUILTINS.pop(a["name"], None)
    if len(src.lock["answers"]) != before or src.dirty:
        src.save()
    result.update(file=os.path.relpath(src.path), model_calls=used[0], agent_runs=runs)
    return result


# ---------------------------------------------------------------- the structured view

STARTS = ("needs", "budget", "intent", "example", "tool", "effect", "agent", "rule", "key", "use", "let", "fn", "law", "test")
PREC = {"||": 1, "&&": 2, "==": 3, "!=": 3, "<": 4, "<=": 4, ">": 4, ">=": 4, "+": 5, "-": 5, "*": 6, "/": 6, "%": 6}


# Characters that show nothing or change the order the line is read in, and are not of the kinds in quote.
UNSEEN = set("\u061c\u200b\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2060\u2066\u2067\u2068\u2069\ufeff")


def quote(text):
    """text as it is written in a program. Control characters, line and paragraph marks, and
    characters nobody can see are written as \\u{...}. (25 Dec 2026: "\\u{D}" was written as the
    character itself, which the next reader of the file takes for the end of a line: `nolo format`
    changed the value. "\\u{202E}" became a mark that turns the rest of the line around.)"""
    names = {"\\": "\\\\", '"': '\\"', "\n": "\\n", "\t": "\\t"}
    return '"' + "".join(names.get(c) or (f"\\u{{{ord(c):X}}}" if c in UNSEEN or unicodedata.category(c) in ("Cc", "Zl", "Zp", "Cs") else c)
                         for c in text) + '"'


def agent_text(name, params, what, uses, returns, steps, check):
    shown = returns if isinstance(returns, str) else "[" + ", ".join(json.dumps(o, ensure_ascii=False) for o in returns) + "]"
    return (f"agent {name}({', '.join(params)}) = {quote(what)} uses {', '.join(uses)} returns {shown} steps {steps}"
            + (f" check {check}" if check else ""))


def fmt_lit(v):
    if v is None:
        return "nothing"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return quote(v)
    if isinstance(v, float):
        if v != v:
            return "nan"
        if v == math.inf:
            return "inf"
        # Never with an exponent, which the language does not have. (25 Dec 2026: this kept six decimals,
        # so a file holding 0.0000001 could not be formatted, shown as a tree or edited.)
        r = repr(v)
        if "e" in r:
            r = format(decimal.Decimal(r if abs(v) < 1 else v), "f")
        return r if "." in r else r + ".0"
    return str(v)


def fmt(e, p=0):
    k = e[0]
    if k == "lit":
        return fmt_lit(e[1])
    if k == "var":
        return e[1]
    if k == "call":
        return fmt(e[1], 8) + "(" + ", ".join(fmt(a) for a in e[2]) + ")"
    if k == "field":
        return fmt(e[1], 8) + "." + e[2]
    if k == "list":
        return "[" + ", ".join(fmt(x) for x in e[1]) + "]"
    if k == "rec":
        def key(name):
            return name if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name) and name not in lunna.KEYWORDS else quote(name)
        return "{" + ", ".join(f"{key(n)}: {fmt(v)}" for n, v in sorted(e[1], key=lambda f: f[0])) + "}"
    if k == "un":
        out, mine = e[1] + fmt(e[2], 7), 7
    elif k == "bin":
        mine = PREC[e[1]]
        out = f"{fmt(e[2], mine)} {e[1]} {fmt(e[3], mine + 1)}"
    else:
        mine = 0
        if k == "lam":
            params = e[1][0] if len(e[1]) == 1 else "(" + ", ".join(e[1]) + ")"
            out = f"{params} => {fmt(e[2])}"
        elif k == "if":
            out = f"if {fmt(e[1])} then {fmt(e[2])} else {fmt(e[3])}"
        else:
            out = f"let {e[1]} = {fmt(e[2])} in {fmt(e[3])}"
        return f"({out})" if p > 0 else out
    return f"({out})" if p > mine else out


def tree(e):
    k = e[0]
    if k == "lit":
        v = e[1]
        special = isinstance(v, float) and (v != v or v in (math.inf, -math.inf))
        return {"k": "lit", "v": fmt_lit(v) if special else v, "type": lunna.type_name(v)}
    if k == "var":
        return {"k": "var", "name": e[1]}
    if k == "call":
        return {"k": "call", "fn": tree(e[1]), "args": [tree(a) for a in e[2]]}
    if k == "field":
        return {"k": "field", "of": tree(e[1]), "name": e[2]}
    if k == "list":
        return {"k": "list", "items": [tree(x) for x in e[1]]}
    if k == "rec":
        return {"k": "record", "fields": {n: tree(v) for n, v in sorted(e[1], key=lambda f: f[0])}}
    if k == "un":
        return {"k": "unary", "op": e[1], "of": tree(e[2])}
    if k == "bin":
        return {"k": "binary", "op": e[1], "left": tree(e[2]), "right": tree(e[3])}
    if k == "lam":
        return {"k": "lambda", "params": e[1], "body": tree(e[2])}
    if k == "if":
        return {"k": "if", "cond": tree(e[1]), "then": tree(e[2]), "else": tree(e[3])}
    return {"k": "let", "name": e[1], "value": tree(e[2]), "in": tree(e[3])}


def shape(e):
    """An expression with line numbers dropped and record fields sorted, to compare two parses."""
    if isinstance(e, tuple):
        if e and e[0] == "var":
            return ("var", e[1])
        if e and e[0] == "rec":
            return ("rec", [(n, shape(v)) for n, v in sorted(e[1], key=lambda f: f[0])])
        if e and e[0] == "lam":
            return ("lam", list(e[1]), shape(e[2]))
        return tuple(shape(x) for x in e)
    if isinstance(e, list):
        return [shape(x) for x in e]
    return repr(e)


def parse_expr(text, where):
    parser = lunna.Parser(lunna.tokenize(text, where), where)
    e = parser.expr()
    if parser.peek()[0] != "eof":
        raise LunnaError(f"{where}: unexpected {parser.peek()[1]!r}")
    return e


def split_comments(chunk):
    code, comments, i = [], [], 0
    while i < len(chunk):
        m = lunna.TOKEN.match(chunk, i)
        if not m:
            raise LunnaError(f"unexpected character {chunk[i]!r}")
        if m.lastgroup == "ws" and m.group().startswith("#"):
            comments.append(m.group().rstrip())
            code.append(" ")
        else:
            code.append(m.group())
        i = m.end()
    return "".join(code).strip(), comments


def make_item(chunk, where):
    code, comments = split_comments(chunk)
    word = code.split(None, 1)[0]
    item = {"comments": comments}
    if word == "needs":
        if code.split() not in (["needs", "model"], ["needs", "effects"]):
            raise LunnaError(f"{where}: the permissions are: needs model, needs effects")
        item.update(kind="needs", name=code.split()[1], text="needs " + code.split()[1])
    elif word == "budget":
        if not re.fullmatch(r"budget\s+\d+", code):
            raise LunnaError(f"{where}: write a budget as: budget 3")
        item.update(kind="budget", name="", value=int(code.split()[1]), text=f"budget {int(code.split()[1])}")
    elif word == "intent":
        m = re.fullmatch(r'intent\s+(\w+)\s*\(([^)]*)\)\s*=\s*("(?:\\.|[^"\\])*")', code, re.S)
        if not m:
            raise LunnaError(f'{where}: write an intent as: intent name(a, b) = "what it does"')
        params = [x.strip() for x in m.group(2).split(",") if x.strip()]
        what = lunna.unescape(m.group(3))
        item.update(kind="intent", name=m.group(1), params=params, what=what,
                    text=f"intent {m.group(1)}({', '.join(params)}) = {quote(what)}")
    elif word == "tool":
        m = re.fullmatch(r'tool\s+(\w+)\s*=\s*("(?:\\.|[^"\\])*")(?:\s+under\s+("(?:\\.|[^"\\])*"))?', code, re.S)
        if not m:
            raise LunnaError(f'{where}: write a tool as: tool name = "what it does", optionally followed by: under "rule"')
        what, under = lunna.unescape(m.group(2)), lunna.unescape(m.group(3)) if m.group(3) else None
        item.update(kind="tool", name=m.group(1), what=what, under=under,
                    text=f"tool {m.group(1)} = {quote(what)}" + (f" under {quote(under)}" if under else ""))
    elif word == "effect":
        q = r'"(?:\\.|[^"\\])*"'
        m = re.fullmatch(rf'effect\s+(\w+)\s*=\s*({q})\s+under\s+({q})\s+runs\s+({q})(?:\s+timeout\s+(\d+))?', code, re.S)
        if not m or not lunna.unescape(m.group(4)).strip():
            raise LunnaError(f'{where}: write an effect as: effect name = "what it does" under "rule" runs "command" timeout 30')
        what, under, runs, timeout = lunna.unescape(m.group(2)), lunna.unescape(m.group(3)), lunna.unescape(m.group(4)), int(m.group(5) or 30)
        if not 1 <= timeout <= 3600:
            raise LunnaError(f"{where}: a timeout is between 1 and 3600 seconds")
        item.update(kind="effect", name=m.group(1), what=what, under=under, runs=runs, timeout=timeout,
                    text=f"effect {m.group(1)} = {quote(what)} under {quote(under)} runs {quote(runs)} timeout {timeout}")
    elif word == "key":
        m = re.fullmatch(r'key\s+("(?:\\.|[^"\\])*")\s*=\s*"([0-9a-f]{64})"', code, re.S)
        if not m or not lunna.unescape(m.group(1)):
            raise LunnaError(f'{where}: write a key as: key "who" = "<public key, 64 hex characters>"')
        item.update(kind="key", name=lunna.unescape(m.group(1)), value=m.group(2), text=f'key {quote(lunna.unescape(m.group(1)))} = "{m.group(2)}"')
    elif word == "rule":
        q = r'"(?:\\.|[^"\\])*"'
        m = re.fullmatch(rf'rule\s+({q})\s+(free|approval)(?:\s+by\s+({q}(?:\s*,\s*{q})*))?(?:\s+needs\s+(\d+))?', code, re.S)
        if not m or (m.group(2) == "free" and (m.group(3) or m.group(4))) or (m.group(4) and int(m.group(4)) < 1):
            raise LunnaError(f'{where}: write a rule as: rule "id" free, rule "id" approval, or rule "id" approval by "who", "who" needs 2')
        approvers = [lunna.unescape(x) for x in re.findall(q, m.group(3) or "")]
        if not lunna.unescape(m.group(1)) or not all(approvers):
            raise LunnaError(f"{where}: a rule id and an approver cannot be empty")
        needs = int(m.group(4) or 1)
        if approvers and needs > len(set(approvers)):
            raise LunnaError(f"{where}: the rule needs {needs} approvers and lists {len(set(approvers))}")
        item.update(kind="rule", name=lunna.unescape(m.group(1)), approval=m.group(2) == "approval", approvers=approvers, needs=needs,
                    text=f"rule {quote(lunna.unescape(m.group(1)))} {m.group(2)}" + (" by " + ", ".join(quote(x) for x in approvers) if approvers else "")
                         + (f" needs {needs}" if needs > 1 else ""))
    elif word == "agent":
        m = re.fullmatch(r'agent\s+(\w+)\s*\(([^)]*)\)\s*=\s*("(?:\\.|[^"\\])*")\s+uses\s+([\w\s,]+?)\s+returns\s+(\[.*?\]|Num|Str|Bool)'
                         r'(?:\s+steps\s+(\d+))?(?:\s+check\s+(\w+))?', code, re.S)
        if not m:
            raise LunnaError(f'{where}: write an agent as: agent name(a) = "goal" uses tool1, tool2 returns ["x", "y"] steps 5 check rule')
        params = [x.strip() for x in m.group(2).split(",") if x.strip()]
        uses = [x.strip() for x in m.group(4).split(",") if x.strip()]
        returns = m.group(5)
        if returns.startswith("["):
            # Allowed answers that are not well-formed JSON are a nolo error (29 Nov 2026: a cut-off or
            # mistyped list raised a JSONDecodeError out of the parser).
            try:
                options = json.loads(returns)
            except ValueError:
                options = None
            if not isinstance(options, list) or not options or not all(isinstance(o, str) for o in options):
                raise LunnaError(f"{where}: the allowed answers must be a list of texts")
            returns = tuple(options)
        steps, what = int(m.group(6) or 6), lunna.unescape(m.group(3))
        item.update(kind="agent", name=m.group(1), params=params, what=what, uses=uses, returns=returns, steps=steps, check=m.group(7),
                    text=agent_text(m.group(1), params, what, uses, returns, steps, m.group(7)))
    elif word == "example":
        e = parse_expr(code[len("example"):], where)
        item.update(kind="example", name=fmt(e), expr=e, text="example " + fmt(e))
    else:
        decls = lunna.Parser(lunna.tokenize(code, where), where).program()
        if len(decls) != 1:
            raise LunnaError(f"{where}: expected one declaration, found {len(decls)}")
        d = decls[0]
        if d[0] == "use":
            item.update(kind="use", name=d[1], text=f"use {d[1]}")
        elif d[0] == "test":
            item.update(kind="test", name=d[1], expr=d[2], text=f"test {quote(d[1])} = {fmt(d[2])}")
        elif d[0] == "law":
            ps = ", ".join(f"{n}: {t}" for n, t in d[2])
            item.update(kind="law", name=d[1], params=[{"name": n, "type": t} for n, t in d[2]], expr=d[3], proved=d[4],
                        text=f"law {d[1]}({ps}) = {fmt(d[3])}" + (f" proved {quote(d[4])}" if d[4] else ""))
        elif d[2][0] == "lam" and d[2][3] == d[1]:
            item.update(kind="fn", name=d[1], params=list(d[2][1]), expr=d[2][2],
                        text=f"fn {d[1]}({', '.join(d[2][1])}) = {fmt(d[2][2])}")
        else:
            item.update(kind="let", name=d[1], expr=d[2], text=f"let {d[1]} = {fmt(d[2])}")
    return item


def parse_items(text, where):
    items, chunk, start, blank = [], [], 0, False

    def flush():
        nonlocal chunk
        if chunk:
            item = make_item("\n".join(chunk), f"{where}:{start}")
            item["blank_before"] = chunk_blank
            items.append(item)
            chunk = []

    chunk_blank = False
    for n, line in enumerate(text.split("\n"), 1):
        first = line.split(None, 1)[0] if line.strip() else ""
        top = bool(line) and not line[0].isspace()
        if not line.strip():
            flush()
            blank = True
        elif top and line.startswith("#"):
            flush()
            items.append({"kind": "comment", "name": "", "text": line.rstrip(), "comments": [], "blank_before": blank})
            blank = False
        elif top and first in STARTS:
            flush()
            chunk, start, chunk_blank, blank = [line], n, blank, False
        elif chunk:
            chunk.append(line)
        else:
            raise LunnaError(f"{where}:{n}: expected a declaration ({', '.join(STARTS)}) or a comment")
    flush()
    return items


def render(items):
    out = []
    for i, item in enumerate(items):
        if i and item.get("blank_before"):
            out.append("")
        out.extend(item["comments"])
        out.append(item["text"])
    return "\n".join(out) + "\n"


def signature(items):
    return [(i["kind"], i["name"], i.get("value"), i.get("what"), i.get("params"), i.get("proved"), i.get("uses"),
             i.get("returns"), i.get("steps"), i.get("check"), i.get("under"), i.get("approval"), tuple(i.get("approvers") or ()), i.get("needs"), i.get("runs"), i.get("timeout"),
             shape(i["expr"]) if "expr" in i else None) for i in items if i["kind"] != "comment"]


def formatted(text, where):
    items = parse_items(text, where)
    out = render(items)
    if signature(parse_items(out, where)) != signature(items):
        raise LunnaError(f"{where}: formatting would change the program; nothing was written (please report this)")
    return out, items


def cmd_format(paths, check):
    files, changed = [], []
    for p in paths:
        if os.path.isdir(p):
            for root, _, names in sorted(os.walk(p)):
                files += [os.path.join(root, n) for n in sorted(names) if n.endswith((".nolo", ".lunna")) and not n.startswith(".")]
        else:
            files.append(p)
    for f in files:
        with open(f, encoding="utf-8") as fh:
            text = fh.read()
        out, _ = formatted(text, f)
        if out != text:
            changed.append(os.path.relpath(f))
            if not check:
                write_file(f, out)
    return files, changed


def cmd_ast(path):
    with open(path, encoding="utf-8") as fh:
        _, items = formatted(fh.read(), path)
    decls = []
    for i in items:
        d = {k: v for k, v in i.items() if k in ("kind", "name", "text", "params", "what", "value", "proved", "uses", "returns", "steps", "check", "under", "approval", "approvers", "needs", "runs", "timeout")}
        if "expr" in i:
            d["body"] = tree(i["expr"])
        if i["comments"]:
            d["comments"] = i["comments"]
        decls.append(d)
    return {"file": os.path.relpath(path), "needs_model": any(i["kind"] == "needs" for i in items),
            "budget": next((i["value"] for i in items if i["kind"] == "budget"), 0), "declarations": decls}


def rename_expr(e, old, new):
    if isinstance(e, tuple):
        if e and e[0] == "var":
            return ("var", new if e[1] == old else e[1], e[2])
        if e and e[0] == "lam":
            return ("lam", [new if x == old else x for x in e[1]], rename_expr(e[2], old, new), new if e[3] == old else e[3])
        if e and e[0] == "letin":
            return ("letin", new if e[1] == old else e[1], rename_expr(e[2], old, new), rename_expr(e[3], old, new))
        if e and e[0] in ("lit", "field"):
            return (e[0], rename_expr(e[1], old, new), e[2]) if e[0] == "field" else e
        if e and e[0] == "rec":
            return ("rec", [(n, rename_expr(v, old, new)) for n, v in e[1]])
        return tuple(rename_expr(x, old, new) if isinstance(x, (tuple, list)) else x for x in e)
    if isinstance(e, list):
        return [rename_expr(x, old, new) for x in e]
    return e


def names_in(e, acc):
    if isinstance(e, tuple):
        if e and e[0] == "var":
            acc.add(e[1])
        elif e and e[0] == "lam":
            acc.update(e[1])
            names_in(e[2], acc)
        elif e and e[0] == "letin":
            acc.add(e[1])
            names_in(e[2], acc)
            names_in(e[3], acc)
        elif e and e[0] == "rec":
            for _, v in e[1]:
                names_in(v, acc)
        elif e and e[0] != "lit":
            for x in e[1:]:
                names_in(x, acc)
    elif isinstance(e, list):
        for x in e:
            names_in(x, acc)
    return acc


def one_item(text, where):
    got = [i for i in parse_items(text, where) if i["kind"] != "comment"]
    if len(got) != 1:
        raise LunnaError(f"{where}: 'text' must hold exactly one declaration, found {len(got)}")
    return got[0]


def find(items, kind, name, where):
    hits = [n for n, i in enumerate(items) if i["kind"] == kind and i["name"] == name]
    if len(hits) != 1:
        raise LunnaError(f"{where}: found {len(hits)} declaration(s) of kind {kind!r} named {name!r}")
    return hits[0]


def apply_ops(items, ops):
    done = []
    for n, op in enumerate(ops, 1):
        where = f"operation {n}"
        if not isinstance(op, dict):
            raise LunnaError(f"{where}: an operation is an object such as {{\"op\": \"remove\", \"kind\": \"law\", \"name\": \"l\"}}")
        for field in ("op", "text", "kind", "name", "from", "to"):
            if field in op and not isinstance(op[field], str):
                raise LunnaError(f"{where}: {field!r} must be a text")
        kind = op.get("op")
        if kind == "add":
            item = one_item(op.get("text", ""), where)
            if any(i["kind"] == item["kind"] and i["name"] == item["name"] for i in items):
                raise LunnaError(f"{where}: a {item['kind']} named {item['name']!r} already exists; use replace")
            item["blank_before"] = False
            items.append(item)
            done.append(f"added {item['kind']} {item['name']}".strip())
        elif kind == "replace":
            at = find(items, op.get("kind"), op.get("name"), where)
            item = one_item(op.get("text", ""), where)
            if item["kind"] != op.get("kind"):
                raise LunnaError(f"{where}: the new text is a {item['kind']}, not a {op.get('kind')}")
            item["blank_before"], item["comments"] = items[at].get("blank_before", False), items[at]["comments"] + item["comments"]
            items[at] = item
            done.append(f"replaced {item['kind']} {op.get('name')}")
        elif kind == "remove":
            at = find(items, op.get("kind"), op.get("name"), where)
            del items[at]
            done.append(f"removed {op.get('kind')} {op.get('name')}")
        elif kind == "set_budget":
            value = op.get("value")
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise LunnaError(f"{where}: the budget must be a whole number, 0 or more")
            new = {"kind": "budget", "name": "", "value": value, "text": f"budget {value}", "comments": [], "blank_before": False}
            hits = [i for i, it in enumerate(items) if it["kind"] == "budget"]
            if hits:
                new["blank_before"], new["comments"] = items[hits[0]].get("blank_before", False), items[hits[0]]["comments"]
                items[hits[0]] = new
            else:
                after = max([i for i, it in enumerate(items) if it["kind"] == "needs"], default=-1)
                items.insert(after + 1, new)
            done.append(f"budget set to {value}")
        elif kind == "rename":
            old, new = op.get("from"), op.get("to")
            if not (isinstance(new, str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", new)) or new in lunna.KEYWORDS:
                raise LunnaError(f"{where}: {new!r} is not a valid name")
            used = set()
            for i in items:
                if i["kind"] in ("fn", "let", "intent", "agent"):
                    used.add(i["name"])
                used.update(i.get("params") or [] if i["kind"] in ("fn", "intent") else [])
                used.update(p["name"] for p in i.get("params") or [] if i["kind"] == "law")
                if "expr" in i:
                    names_in(i["expr"], used)
            if new in used or new in lunna.BUILTINS:
                raise LunnaError(f"{where}: the name {new!r} is already in use")
            if old not in used:
                raise LunnaError(f"{where}: the name {old!r} is not used in this file")
            for at, i in enumerate(items):
                if i["kind"] == "comment":
                    continue
                if i["kind"] == "intent":
                    params = [new if x == old else x for x in i["params"]]
                    text = f"intent {new if i['name'] == old else i['name']}({', '.join(params)}) = {quote(i['what'])}"
                elif i["kind"] in ("needs", "budget", "use", "rule", "key"):
                    continue
                elif i["kind"] == "effect":
                    text = re.sub(r"^effect \w+", "effect " + (new if i["name"] == old else i["name"]), i["text"])
                elif i["kind"] == "tool":
                    text = f"tool {new if i['name'] == old else i['name']} = {quote(i['what'])}" + (f" under {quote(i['under'])}" if i["under"] else "")
                elif i["kind"] == "agent":
                    sw = lambda x: new if x == old else x
                    # Written anew from its parts (25 Dec 2026: words like "uses a and returns b" inside the
                    # goal were taken for the list of tools, so a rename changed what the agent was told).
                    text = agent_text(sw(i["name"]), [sw(x) for x in i["params"]], i["what"], [sw(x) for x in i["uses"]],
                                      i["returns"], i["steps"], sw(i["check"]) if i["check"] else None)
                else:
                    e = rename_expr(i["expr"], old, new)
                    nm = new if i["name"] == old else i["name"]
                    if i["kind"] == "fn":
                        text = f"fn {nm}({', '.join(new if x == old else x for x in i['params'])}) = {fmt(e)}"
                    elif i["kind"] == "let":
                        text = f"let {nm} = {fmt(e)}"
                    elif i["kind"] == "example":
                        text = "example " + fmt(e)
                    elif i["kind"] == "test":
                        text = f"test {quote(i['name'])} = {fmt(e)}"
                    else:
                        ps = ", ".join(f"{new if q['name'] == old else q['name']}: {q['type']}" for q in i["params"])
                        text = f"law {i['name']}({ps}) = {fmt(e)}" + (f" proved {quote(i['proved'])}" if i["proved"] else "")
                fresh = one_item(text, where)
                fresh["blank_before"], fresh["comments"] = i.get("blank_before", False), i["comments"]
                items[at] = fresh
            done.append(f"renamed {old} to {new}")
        else:
            raise LunnaError(f"{where}: unknown op {kind!r} (use add, replace, remove, rename or set_budget)")
    return done


def cmd_edit(path, ops_text, verify, model):
    try:
        ops = load_outside(ops_text)
    except ValueError as err:
        raise LunnaError(f"the operations are not valid JSON: {err}")
    ops = ops if isinstance(ops, list) else [ops]
    with open(path, encoding="utf-8") as fh:
        before = fh.read()
    _, items = formatted(before, path)
    done = apply_ops(items, ops)
    after, _ = formatted(render(items), path)
    write_file(path, after)
    out = {"ok": True, "file": os.path.relpath(path), "changes": done, "verified": False}
    if verify:
        result = cmd_test(Source(path), model, False)
        out["verified"] = True
        if result["failures"]:
            write_file(path, before)
            out.update(ok=False, reverted=True, failures=[lunna.describe(f) for f in result["failures"]])
    return out


def visible(text):
    """A line that holds text of the model, for a person to decide on: control characters, line marks
    and format characters nobody can see come out as \\u{...}. The two joiners, which some scripts and
    emoji need, stay. (25 Dec 2026: `pending` printed the arguments
    a model chose as they were, so a call could take back its own line on the screen and write
    another one there: the approver read one payee and signed for another.)"""
    return "".join(f"\\u{{{ord(c):X}}}" if unicodedata.category(c) in ("Cc", "Cf", "Zl", "Zp") and c not in "\u200c\u200d" else c for c in text)


def main(argv):
    argv = list(argv)
    try:
        as_json = bool(lunna.take_flag(argv, "--json"))
        live = bool(lunna.take_flag(argv, "--live"))
        cmd = lunna.take_flag(argv, "--model-cmd", True) or os.environ.get("NOLO_MODEL_CMD")
        script = lunna.take_flag(argv, "--model-script", True)
        if script:
            with open(script, encoding="utf-8") as fh:
                script = json.load(fh)
        model = Model(cmd, script)
        check = bool(lunna.take_flag(argv, "--check"))
        verify = bool(lunna.take_flag(argv, "--verify"))
        if len(argv) >= 2 and argv[0] == "format":
            files, changed = cmd_format(argv[1:], check)
            if as_json:
                print(json.dumps({"ok": not (check and changed), "files": len(files), "changed": changed}))
            else:
                for f in changed:
                    print(("would change " if check else "formatted ") + f)
                print(f"{len(files)} file(s), {len(changed)} {'not in the standard layout' if check else 'changed'}")
            return 1 if (check and changed) else 0
        if len(argv) == 2 and argv[0] == "ast":
            print(json.dumps(cmd_ast(argv[1]), ensure_ascii=False, indent=1))
            return 0
        if len(argv) == 3 and argv[0] == "edit":
            out = cmd_edit(argv[1], argv[2], verify, model)
            print(json.dumps(out, ensure_ascii=False, indent=1))
            return 0 if out["ok"] else 1
        who = lunna.take_flag(argv, "--as", True)
        if len(argv) == 2 and argv[0] == "pending":
            runs = waiting_runs(Source(argv[1]))
            if as_json:
                print(json.dumps({"ok": True, "waiting": runs}, ensure_ascii=False, indent=1))
            else:
                for w in runs:
                    print(visible(f"{w['id'][:12]}  {w['agent']}({', '.join(w['inputs'])}): {w['what']} under rule {w['rule']!r}"
                                  + (f", {len(w['approved_by'])} of {w['needs']} approvals given" if w["needs"] > 1 else "")
                                  + (", outcome unknown: nolo resolve" if w["state"] == "started" and w["standing"] == "started" else
                                     "" if w["standing"] == "waiting" else f", {w['standing']}: run again with --live")))
                print(f"{sum(w['standing'] == 'waiting' for w in runs)} request(s) waiting for an approval, {len(runs)} run(s) stopped")
            return 0
        keyfile = lunna.take_flag(argv, "--key", True)
        allow_effects = bool(lunna.take_flag(argv, "--allow-effects"))
        done_text, failed_text = lunna.take_flag(argv, "--done", True), lunna.take_flag(argv, "--failed", True)
        if len(argv) == 3 and argv[0] == "resolve":
            if not who:
                raise LunnaError("say who checked: nolo resolve <file> <request id> --as <who> --done '<result>' or --failed '<reason>'")
            out = cmd_resolve(Source(argv[1]), argv[2], who, done_text, failed_text)
            print(json.dumps(out, ensure_ascii=False, indent=1) if as_json else
                  visible(f"recorded as {out['outcome']} by {who}: {out['what']}. Continue the run with: nolo test <file> --live"))
            return 0
        if len(argv) == 2 and argv[0] == "keygen":
            out = cmd_keygen(argv[1], who)
            print(json.dumps(out, ensure_ascii=False, indent=1) if as_json else
                  f"secret key written to {out['keyfile']} (keep it private; nolo never shows it)\nadd this line to the program:\n{out['declare']}")
            return 0
        if len(argv) == 3 and argv[0] in ("approve", "deny"):
            if not who:
                raise LunnaError(f"say who answers: nolo {argv[0]} <file> <request id> --as <who>")
            out = cmd_answer(Source(argv[1]), argv[2], who, argv[0], keyfile)
            print(json.dumps(out, ensure_ascii=False, indent=1) if as_json else
                  visible(f"{out['decision']} by {who}{', signed' if out['signed'] else ''}: {out['what']} under rule {out['rule']!r}. ")
                  + (f"{len(out['approved_by'])} of {out['needs']} approvals given; it still waits." if out["standing"] == "waiting"
                     else "Continue the run with: nolo test <file> --live"))
            return 0
        if len(argv) >= 2 and argv[0] == "audit":
            reports = [{"file": os.path.relpath(p), "runs": cmd_audit(Source(p))} for p in argv[1:]]
            ok = all(r["ok"] for f in reports for r in f["runs"])
            if as_json:
                print(json.dumps({"ok": ok, "files": reports}, ensure_ascii=False, indent=1))
            else:
                for f in reports:
                    for r in f["runs"]:
                        print(visible(f"{'ok  ' if r['ok'] else 'FAIL'} {f['file']} {r['agent']}({', '.join(r['inputs'])}): {r['records']} gate record(s)"
                              + ("" if r["ok"] else f", record {r['at']}: {r['reason']}") + (", waiting for an approval" if r["status"] == "waiting" else "")))
                    print(f"{f['file']}: {len(f['runs'])} run(s) with a gate log, {sum(not r['ok'] for r in f['runs'])} with a problem")
            return 0 if ok else 1
        if len(argv) < 2 or argv[0] not in ("build", "test"):
            print(__doc__)
            return 2
        if argv[0] == "build":
            report, ok = cmd_build(Source(argv[1]), model)
            if as_json:
                print(json.dumps({"ok": ok, "model_calls": model.calls, "intents": report}, ensure_ascii=False, indent=1))
            else:
                for r in report:
                    print(f"{r['intent']}: {r['status']}" + (f" after {r['attempts']} attempt(s)" if r["attempts"] else ""))
                    for h in r.get("history", []):
                        print(f"   attempt {h['attempt']} failed: " + "; ".join(h["problems"])[:300])
                print(f"{model.calls} model call(s)")
            return 0 if ok else 1
        results = []
        for path in argv[1:]:
            src = Source(path)
            src.allow_effects = allow_effects
            results.append(cmd_test(src, model, live))
        ok = not any(r["failures"] for r in results)
        if as_json:
            print(json.dumps({"ok": ok, "files": results}, ensure_ascii=False, indent=1))
        else:
            for r in results:
                print(f"{'FAIL' if r['failures'] else 'ok  '} {r['file']}: {r['tests']} tests, {r['laws']} laws on "
                      f"{r['cases']} cases, {r['model_calls']} model call(s)")
                for f in r["failures"]:
                    print("     " + visible(lunna.describe(f)))
        return 0 if ok else 1
    except (LunnaError, OSError, ValueError) as err:
        print(json.dumps({"ok": False, "error": str(err)}) if "--json" in sys.argv else f"error: {err}")
        return 1


if __name__ == "__main__":
    # Text with a lone surrogate (from a JSON escape such as "\\ud800") is printed as that escape
    # rather than ending the run with an encoding error (29 Nov 2026).
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="backslashreplace")
    sys.setrecursionlimit(1_000_000)
    threading.stack_size(512 * 1024 * 1024)
    out = []
    t = threading.Thread(target=lambda: out.append(main(sys.argv[1:])))
    t.start()
    t.join()
    sys.exit(out[0] if out else 1)
