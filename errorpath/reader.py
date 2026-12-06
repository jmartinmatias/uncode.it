"""The reader: find the functions whose description says an error must be raised or passed on.

It reads Python source without running it. A description is a function's docstring and, when a
spec file is given, the lines of that spec that name the function. Three ways of saying it are
read in docstrings: a Google "Raises:" section, Sphinx ":raises Name:" fields, a NumPy "Raises"
section; and plain sentences ("raises ValueError when ...", "errors from fn are passed on").
A sentence that says an error is NOT raised ("never raises", "is not re-raised") is no promise.

A promise is one of two kinds:
  raises     the function raises the named error under some condition
  passes_on  an error raised by a function it is given (or by its own work) comes out of it
"""
from __future__ import annotations

import ast
import doctest
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

ERROR_NAME = r"[A-Za-z_][A-Za-z0-9_.]*(?:Error|Exception|Exit|Interrupt|Warning|Timeout|Exhausted|Failure)\b|StopIteration\b|StopAsyncIteration\b"
PASS_ON = re.compile(r"re-?rais\w*|propagat\w*|pass(?:es|ed)? on\b|bubbl\w*|comes? out unchanged|let through"
                     r"|\b(?:error|exception)s? (?:from|of|raised by) the (?:last|final|callback|operation|function)"
                     , re.I)
NEGATION = re.compile(r"\b(?:never|not|no longer|cannot|without|instead of|rather than)\b|n't\b|\*\*not\*\*", re.I)
GENERIC = {"Exception", "BaseException"}


@dataclass
class Promise:
    kind: str            # "raises" or "passes_on"
    error: str           # the error's name; "Exception" when any error is meant
    text: str            # the words that make the promise
    source: str = "docstring"   # "docstring" or "spec"


@dataclass
class Target:
    path: str
    qualname: str        # "parse" or "Ledger.post"
    lineno: int
    params: list[str]
    is_async: bool
    promises: list[Promise] = field(default_factory=list)
    examples: list[dict] = field(default_factory=list)   # doctest examples that end in an error

    @property
    def name(self) -> str:
        return self.qualname.rsplit(".", 1)[-1]

    def to_dict(self) -> dict:
        return asdict(self)


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _kind(error: str, text: str) -> str:
    """A generic error with words of passing on is a passes_on promise; so is a generic error
    that is "the last error" of what the function was given. Anything else is a raise."""
    if PASS_ON.search(text):
        return "passes_on"
    if error in GENERIC:
        return "passes_on"
    return "raises"


def _sections(doc: str) -> list[tuple[str, str]]:
    """(error name, description) pairs from the structured parts of a docstring."""
    out: list[tuple[str, str]] = []
    lines = doc.expandtabs().split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        indent = len(line) - len(line.lstrip())
        # Sphinx: ":raises ValueError: when ..."
        m = re.match(r":raises?\s+([\w.]+)\s*:\s*(.*)", stripped)
        if m:
            text = [m.group(2)]
            i += 1
            while i < len(lines) and lines[i].strip() and not lines[i].strip().startswith(":"):
                text.append(lines[i].strip())
                i += 1
            out.append((m.group(1), _clean(" ".join(text))))
            continue
        # Google "Raises:" and NumPy "Raises" + a line of dashes
        google = re.fullmatch(r"Raises\s*:", stripped)
        numpy = stripped == "Raises" and i + 1 < len(lines) and re.fullmatch(r"-{3,}", lines[i + 1].strip())
        if google or numpy:
            i += 2 if numpy else 1
            entry: list[str] | None = None
            entry_indent = None
            while i < len(lines):
                cur = lines[i]
                s = cur.strip()
                ind = len(cur) - len(cur.lstrip())
                if not s:
                    i += 1
                    continue
                if (google and ind <= indent) or (numpy and ind < indent) or (numpy and re.fullmatch(r"-{3,}", s)):
                    break
                if numpy and i + 1 < len(lines) and re.fullmatch(r"-{3,}", lines[i + 1].strip()):
                    break   # the next NumPy section starts here
                if entry_indent is None:
                    entry_indent = ind
                head = re.match(r"([\w.]+)\s*(?::\s*(.*))?$", s)
                if ind == entry_indent and head and (google and ":" in s or numpy):
                    if entry:
                        out.append((entry[0], _clean(" ".join(entry[1:]))))
                    entry = [head.group(1), head.group(2) or ""]
                elif entry:
                    entry.append(s)
                i += 1
            if entry:
                out.append((entry[0], _clean(" ".join(entry[1:]))))
            continue
        i += 1
    return out


def _sentences(text: str) -> list[str]:
    return [s for s in (_clean(p) for p in re.split(r"(?<=[.;!?])\s+|\n\s*\n|\n\s*[-*]\s+", text)) if s]


def _negated(sentence: str, at: int) -> bool:
    """Is the verb at this place denied ("never raises", "is not re-raised")? Only the words
    just before it count: "raises ValueError when x is not a number" is a promise."""
    return bool(NEGATION.search(sentence[max(0, at - 28):at]))


RAISES = re.compile(r"\b(?:[Rr]aises?|[Rr]aising|[Tt]hrows?|[Tt]hrowing)\s+(?:an?\s+|the\s+)?[`*:~\w.]*?(" + ERROR_NAME + ")")
LAST = re.compile(r"\b(?:raises?|throws?)\S*\s+(?:the\s+)?\**(?:last|same|original|first)\**\s+(?:error|exception)\b", re.I)
IF_THROWS = re.compile(r"\bif\s+`?\w+`?\s+(?:throws|raises)\b.*\b(throws|raises|rejects)\b", re.I)
ABOUT_ERRORS = re.compile(r"\b(?:errors?|exceptions?|failures?|throws?|raises?)\b", re.I)


def _prose(text: str, source: str, known: frozenset[str] = frozenset()) -> list[Promise]:
    """Promises said in a plain sentence. `known` holds names of error classes that do not end
    in Error or Exception (a module's own SeatNotFound), so that they are read as errors too."""
    out: list[Promise] = []
    names = "|".join(sorted(map(re.escape, known), key=len, reverse=True))
    named = re.compile(r"\b(?:[Rr]aises?|[Rr]aising|[Tt]hrows?|[Tt]hrowing)\s+(?:an?\s+|the\s+)?[`*:~]*(" + names + r")\b") if names else None
    any_error = re.compile(r"(?<![\w.])(" + ERROR_NAME + (r"|(?:" + names + r")\b" if names else "") + ")")
    for s in _sentences(text):
        m = RAISES.search(s) or (named.search(s) if named else None)
        if m is None and PASS_ON.search(s):
            e = any_error.search(s)                     # "that LookupError propagates to the caller"
            p = PASS_ON.search(s)
            if e and not _negated(s, p.start()) and not re.search(r"\breturn(?:s|ed|ing)?\b", s[:p.start()], re.I):
                out.append(Promise("passes_on", e.group(1).split(".")[-1], s, source))
                continue
        if m:
            if not _negated(s, m.start()):
                name = m.group(1).split(".")[-1]
                out.append(Promise(_kind(name, s), name, s, source))
            continue
        m = LAST.search(s) or IF_THROWS.search(s)       # "Throws the LAST error", "If fn throws, tap throws"
        if m is None and ABOUT_ERRORS.search(s):
            m = PASS_ON.search(s)                       # "errors from fn are passed on"
        if m and re.search(r"\breturn(?:s|ed|ing)?\b", s[:m.start()], re.I):
            continue        # "Returns the first result, or the final error": handed back, not raised
        if m and not _negated(s, m.start(m.lastindex or 0)):
            out.append(Promise("passes_on", "Exception", s, source))
    return out


def read_docstring(doc: str, known: frozenset[str] = frozenset()) -> tuple[list[Promise], list[dict]]:
    """The promises a docstring makes, and its doctest examples that end in an error."""
    promises: list[Promise] = []
    structured = _sections(doc)
    for name, text in structured:
        if NEGATION.search(text) and not re.search(r"\b(?:if|when|unless)\b", text, re.I):
            continue
        short = name.split(".")[-1]
        line = f"{name}: {text}" if text else name
        promises.append(Promise(_kind(short, text), short, line))
    # prose, outside the structured sections and the examples
    body = re.sub(r"(?ms)^\s*(?:Raises\s*:|Raises\n\s*-{3,}).*?(?=^\s*\w[\w ]*:\s*$|^\s*\w[\w ]*\n\s*-{3,}|\Z)", "", doc)
    body = re.sub(r"(?m)^\s*:raises?\s.*$", "", body)
    body = re.sub(r"(?m)^\s*(?:>>>|\.\.\.|Traceback).*$", "", body)
    for p in _prose(body, "docstring", known):
        if not any(q.error == p.error and q.kind == p.kind for q in promises):
            promises.append(p)
    examples = []
    try:
        for ex in doctest.DocTestParser().get_examples(doc):
            if ex.exc_msg:
                examples.append({"source": ex.source.strip(), "error": ex.exc_msg.split(":")[0].strip().split(".")[-1]})
    except ValueError:
        pass
    for ex in examples:     # an example that ends in an error is a promise of that error
        if not any(q.error == ex["error"] for q in promises):
            promises.append(Promise("raises", ex["error"], f"the example `{ex['source']}` ends in {ex['error']}"))
    return promises, examples


def _params(fn: ast.FunctionDef | ast.AsyncFunctionDef) -> list[str]:
    a = fn.args
    names = [x.arg for x in a.posonlyargs + a.args + a.kwonlyargs]
    if a.vararg:
        names.append("*" + a.vararg.arg)
    return names


def _snake(name: str) -> str:
    return re.sub(r"(?<=[a-z0-9])([A-Z])", r"_\1", name).replace("-", "_").lower()


def read_spec(spec_text: str, names: list[str]) -> dict[str, list[Promise]]:
    """Promises in a spec, per function name. The simplest reading: a line that names one of the
    module's functions (in snake_case or camelCase) speaks of that function; a line that names
    none speaks of the function named in the spec's title ("# SPEC: retry"), when there is one."""
    title = re.search(r"(?m)^#\s*(?:SPEC\s*:\s*)?`?([\w-]+)`?\s*$", spec_text)
    default = _snake(title.group(1)) if title else None
    by_snake = {_snake(n): n for n in names}
    out: dict[str, list[Promise]] = {}
    in_code = False
    for raw in spec_text.split("\n"):
        if raw.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code or raw.lstrip().startswith("#"):
            continue
        line = re.sub(r"^\s*(?:[-*]|\d+\.)\s+", "", raw).strip()
        if not line:
            continue
        found = _prose(line, "spec")
        if not found:
            continue
        words = {_snake(w) for w in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", line)}
        owners = [by_snake[w] for w in by_snake if w in words]
        if not owners and default in by_snake:
            owners = [by_snake[default]]
        for owner in owners:
            out.setdefault(owner, []).extend(found)
    return out


def read_source(source: str, path: str = "<source>", spec_text: str | None = None) -> list[Target]:
    """Every function or method in the source whose description makes a promise."""
    tree = ast.parse(source)
    found: list[tuple[str, ast.FunctionDef | ast.AsyncFunctionDef]] = []

    def walk(body: list[ast.stmt], prefix: str) -> None:
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                found.append((prefix + node.name, node))
            elif isinstance(node, ast.ClassDef):
                walk(node.body, prefix + node.name + ".")

    walk(tree.body, "")
    # the module's own error classes: a class with a base, whose name or base looks like an error
    known = frozenset(c.name for c in ast.walk(tree) if isinstance(c, ast.ClassDef) and any(
        re.search(r"Error|Exception|Warning", ast.unparse(b)) for b in c.bases))
    spec = read_spec(spec_text, [q for q, _ in found if "." not in q]) if spec_text else {}
    targets = []
    for qualname, node in found:
        name = qualname.rsplit(".", 1)[-1]
        if name.startswith("_") and name != "__call__":
            continue   # private helpers and dunders are not the described surface
        promises, examples = read_docstring(ast.get_docstring(node) or "", known)
        for p in spec.get(qualname, []):
            if not any(q.error == p.error and q.kind == p.kind for q in promises):
                promises.append(p)
        if promises:
            targets.append(Target(path, qualname, node.lineno, _params(node),
                                  isinstance(node, ast.AsyncFunctionDef), promises, examples))
    return targets


def read_file(path: str | Path, spec: str | Path | None = None) -> list[Target]:
    spec_text = Path(spec).read_text(encoding="utf-8") if spec else None
    return read_source(Path(path).read_text(encoding="utf-8"), str(path), spec_text)
