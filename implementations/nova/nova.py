#!/usr/bin/env python3
"""nova: a language where the model is part of the language, and nothing it writes is trusted unchecked.

  python3 nova.py build <file.nova> [--model-cmd CMD | --model-script replies.json] [--json]
  python3 nova.py test  <file.nova>... [--live] [--model-cmd CMD | --model-script replies.json] [--json]

A .nova file is clai (pure, checked by laws; see specs/clai/LANGUAGE.md) plus four lines:

  needs model                      permission: without it the file may not call a model
  budget 5                         most model calls one run may make
  intent f(a, b) = "what f does"   the model writes the body
  example f(1, 2) == 3             what the body must satisfy, with every law that mentions f

and one function, ask(question, type): a model call at run time whose answer must have the stated
type ("Num", "Str", "Bool", or a list of allowed answers).

build: for each intent the model proposes a body; nova runs the examples and laws; failures go
back to the model with the counterexample, up to 4 attempts; a body that passes is frozen in
<file>.lock. test: runs with the frozen bodies and recorded answers, so it needs no model and
gives the same result every time (--live calls the model for answers not yet recorded).

The model is any command that reads a prompt on stdin and prints its answer (for example
`claude -p`), given with --model-cmd or the NOVA_MODEL_CMD variable. Zero dependencies.
"""
import hashlib
import importlib.util
import json
import math
import os
import re
import subprocess
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("clai", os.path.join(HERE, "..", "clai", "clai.py"))
clai = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(clai)
ClaiError = clai.ClaiError
MAX_ATTEMPTS = 4


def _at(xs, i):
    clai.need(isinstance(i, int) and 0 <= i < len(xs), f"at: index {clai.show(i)} is outside a list of {len(xs)}")
    return xs[i]


EXTRA = {
    "at": (_at, 2), "floor": (lambda x: math.floor(x), 1),
    "slice": (lambda xs, a, b: xs[a:b], 3),
    "lower": (lambda s: s.lower(), 1), "upper": (lambda s: s.upper(), 1), "trim": (lambda s: s.strip(), 1),
    "chars": (lambda s: tuple(s), 1), "split": (lambda s, sep: tuple(s.split(sep)), 2),
    "join": (lambda xs, sep: sep.join(xs), 2),
}
for _n, (_f, _a) in EXTRA.items():
    clai.BUILTINS[_n] = clai.Builtin(_f, _a, _n)


class Model:
    """A model is a command, or a scripted list of replies for tests."""

    def __init__(self, cmd=None, script=None):
        self.cmd, self.script, self.calls = cmd, script, 0
        self.label = "script" if script is not None else (cmd or "none")

    def ask(self, prompt):
        self.calls += 1
        if self.script is not None:
            if not self.script:
                raise ClaiError("the scripted model has no reply left")
            return self.script.pop(0)
        if not self.cmd:
            raise ClaiError("no model configured: pass --model-cmd or set NOVA_MODEL_CMD")
        try:
            r = subprocess.run(self.cmd, shell=True, input=prompt, capture_output=True, text=True, timeout=180)
        except subprocess.TimeoutExpired:
            raise ClaiError("the model did not answer within 180 s")
        if r.returncode != 0:
            raise ClaiError(f"the model command failed: {r.stderr.strip()[:200]}")
        return r.stdout


class Source:
    def __init__(self, path):
        self.path = os.path.abspath(path)
        self.needs_model, self.budget, self.intents, self.examples, self.rest = False, 0, [], [], []
        with open(path, encoding="utf-8") as fh:
            for n, line in enumerate(fh.read().split("\n"), 1):
                s = line.strip()
                m = re.match(r'^intent\s+(\w+)\(([^)]*)\)\s*=\s*"(.*)"\s*$', s)
                if s == "needs model":
                    self.needs_model = True
                elif re.match(r"^budget\s+\d+$", s):
                    self.budget = int(s.split()[1])
                elif m:
                    self.intents.append({"name": m.group(1), "params": m.group(2).strip(), "what": m.group(3), "line": n})
                elif s.startswith("intent "):
                    raise ClaiError(f'{path}:{n}: write an intent as: intent name(a, b) = "what it does"')
                elif s.startswith("example "):
                    self.examples.append(s[len("example "):])
                else:
                    self.rest.append(line)
        self.lock_path = self.path + ".lock"
        self.lock = {"intents": {}, "answers": {}}
        if os.path.exists(self.lock_path):
            with open(self.lock_path, encoding="utf-8") as fh:
                self.lock = json.load(fh)

    def key(self, intent):
        mine = [e for e in self.examples if re.search(rf"\b{intent['name']}\(", e)]
        text = json.dumps([intent["name"], intent["params"], intent["what"], mine], ensure_ascii=False)
        return hashlib.sha256(text.encode()).hexdigest()[:16]

    def frozen(self, intent):
        entry = self.lock["intents"].get(intent["name"])
        return entry["code"] if entry and entry["hash"] == self.key(intent) else None

    def save(self):
        with open(self.lock_path, "w", encoding="utf-8") as fh:
            json.dump(self.lock, fh, ensure_ascii=False, indent=1, sort_keys=True)
            fh.write("\n")

    def compose(self, bodies):
        tests = [f'test "example {i}: {e.replace(chr(34), chr(39))}" = {e}' for i, e in enumerate(self.examples, 1)]
        return "\n".join(bodies + self.rest + tests) + "\n"

    def run(self, bodies):
        build = os.path.join(os.path.dirname(self.path), "." + os.path.basename(self.path) + ".build.clai")
        with open(build, "w", encoding="utf-8") as fh:
            fh.write(self.compose(bodies))
        try:
            clai.MODULES.pop(os.path.abspath(build), None)
            return clai.run_file(build, clai.lean_theorems(self.path))
        except (ClaiError, RecursionError) as err:
            return {"tests": 0, "laws": 0, "cases": 0, "cite_lean": 0,
                    "failures": [{"kind": "error", "name": "", "line": 0, "message": str(err)}]}
        finally:
            os.remove(build)


CARD = None


def language_card():
    global CARD
    if CARD is None:
        with open(os.path.join(HERE, "..", "clai", "AGENTS.md"), encoding="utf-8") as fh:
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


def build_intent(src, intent, done_bodies, model):
    laws = [l for l in src.rest if l.strip().startswith("law ") and re.search(rf"\b{intent['name']}\(", l)]
    mine = [e for e in src.examples if re.search(rf"\b{intent['name']}\(", e)]
    prompt = (
        "Write one function in the clai language. Reply with clai code only, no prose.\n\n"
        + language_card()
        + "\nExtra built-ins: at(list, index), slice(list, from, to), floor(x), lower(s), upper(s), trim(s), "
        "chars(s), split(s, separator), join(list_of_strings, separator).\n\n"
        f"Function to write: fn {intent['name']}({intent['params']}) = ...\n"
        f"What it must do: {intent['what']}\n"
        + ("It must satisfy these examples:\n" + "\n".join("  " + e for e in mine) + "\n" if mine else "")
        + ("It must satisfy these laws for every input of the stated types:\n" + "\n".join("  " + l.strip() for l in laws) + "\n" if laws else "")
        + "You may define helper functions with fn before it.\n"
    )
    defined = set(re.findall(r"(?m)^(?:fn|let)\s+(\w+)", "\n".join(src.rest)))
    feedback, history = "", []
    for attempt in range(1, MAX_ATTEMPTS + 1):
        code = strip_code(model.ask(prompt + feedback), defined)
        if not re.search(rf"^fn\s+{intent['name']}\(", code, re.M):
            problems = [f"the reply does not define fn {intent['name']}("]
        else:
            result = src.run(done_bodies + [code])
            problems = [clai.describe(f) for f in result["failures"]]
        history.append({"attempt": attempt, "code": code, "problems": problems})
        if not problems:
            return code, history
        feedback = ("\nYour previous attempt was:\n" + code + "\nIt failed these checks:\n"
                    + "\n".join("  " + p for p in problems) + "\nReply with corrected clai code only.\n")
    return None, history


def cmd_build(src, model):
    if src.intents and not src.needs_model:
        raise ClaiError(f"{src.path}: it has intents but no 'needs model' line")
    report, bodies = [], []
    for intent in src.intents:
        code = src.frozen(intent)
        if code is not None:
            report.append({"intent": intent["name"], "status": "already frozen", "attempts": 0})
        else:
            code, history = build_intent(src, intent, bodies, model)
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
        raise ClaiError(f"the model answered {text[:60]!r}, which is not one of {clai.show(kind)}")
    if kind == "Str":
        return text
    if kind == "Bool":
        if text.lower() in ("true", "yes"):
            return True
        if text.lower() in ("false", "no"):
            return False
        raise ClaiError(f"the model answered {text[:60]!r}, which is not true or false")
    if kind == "Num":
        try:
            return int(text) if re.fullmatch(r"-?\d+", text) else float(text)
        except ValueError:
            raise ClaiError(f"the model answered {text[:60]!r}, which is not a number")
    raise ClaiError(f'ask: unknown type {clai.show(kind)} (use "Num", "Str", "Bool" or a list of answers)')


def make_ask(src, model, live, used):
    def ask(question, kind):
        clai.need(isinstance(question, str), "ask: the question must be text")
        if not src.needs_model:
            raise ClaiError("ask: this file has no 'needs model' line")
        key = hashlib.sha256(json.dumps([question, clai.show(kind)], ensure_ascii=False).encode()).hexdigest()[:16]
        if key in src.lock["answers"]:
            return parse_answer(src.lock["answers"][key]["answer"], kind)
        if not live:
            raise ClaiError(f"ask: no recorded answer for {question[:50]!r}; run again with --live")
        if used[0] >= src.budget:
            raise ClaiError(f"ask: the budget of {src.budget} model call(s) is spent")
        used[0] += 1
        form = ("one of: " + ", ".join(kind)) if isinstance(kind, tuple) else {"Num": "a number", "Bool": "true or false", "Str": "a short text"}.get(kind, "a short text")
        reply = model.ask(f"{question}\nAnswer with only {form}, nothing else.")
        value = parse_answer(reply, kind)
        src.lock["answers"][key] = {"question": question, "answer": reply.strip(), "model": model.label}
        return value
    return ask


def cmd_test(src, model, live):
    bodies = []
    for intent in src.intents:
        code = src.frozen(intent)
        if code is None:
            return {"file": os.path.relpath(src.path), "tests": 0, "laws": 0, "cases": 0, "cite_lean": 0, "model_calls": 0,
                    "failures": [{"kind": "error", "name": intent["name"], "line": intent["line"],
                                  "message": f"intent {intent['name']} has no frozen body, or its text or examples changed: run nova build"}]}
        bodies.append(code)
    used, before = [0], len(src.lock["answers"])
    clai.BUILTINS["ask"] = clai.Builtin(make_ask(src, model, live, used), 2, "ask")
    result = src.run(bodies)
    if len(src.lock["answers"]) != before:
        src.save()
    result.update(file=os.path.relpath(src.path), model_calls=used[0])
    return result


def main(argv):
    argv = list(argv)
    try:
        as_json = bool(clai.take_flag(argv, "--json"))
        live = bool(clai.take_flag(argv, "--live"))
        cmd = clai.take_flag(argv, "--model-cmd", True) or os.environ.get("NOVA_MODEL_CMD")
        script = clai.take_flag(argv, "--model-script", True)
        if script:
            with open(script, encoding="utf-8") as fh:
                script = json.load(fh)
        model = Model(cmd, script)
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
        results = [cmd_test(Source(p), model, live) for p in argv[1:]]
        ok = not any(r["failures"] for r in results)
        if as_json:
            print(json.dumps({"ok": ok, "files": results}, ensure_ascii=False, indent=1))
        else:
            for r in results:
                print(f"{'FAIL' if r['failures'] else 'ok  '} {r['file']}: {r['tests']} tests, {r['laws']} laws on "
                      f"{r['cases']} cases, {r['model_calls']} model call(s)")
                for f in r["failures"]:
                    print("     " + clai.describe(f))
        return 0 if ok else 1
    except (ClaiError, OSError, ValueError) as err:
        print(json.dumps({"ok": False, "error": str(err)}) if "--json" in sys.argv else f"error: {err}")
        return 1


if __name__ == "__main__":
    sys.setrecursionlimit(1_000_000)
    threading.stack_size(512 * 1024 * 1024)
    out = []
    t = threading.Thread(target=lambda: out.append(main(sys.argv[1:])))
    t.start()
    t.join()
    sys.exit(out[0] if out else 1)
