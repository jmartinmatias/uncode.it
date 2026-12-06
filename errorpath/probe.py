"""The probe: call a function and see whether the error its description promises comes out.

It is what a generated test runs, and what the report is made from. For one promise the verdict is

  agrees       some call made the promised error come out
  disagrees    the description and the behaviour differ, with the call that shows it
  not_reached  no call got to the promised error, and nothing showed it being hidden

No model and no network are used; the calls are made from the function's signature.

How "disagrees" is decided:
  example     a doctest example in the docstring ends in the error, and running it does not
  planted     (passes_on) a function given to it raised, was called, and its error never came out
  swallowed   (raises) the promised error was raised inside the function's own module during a
              call and did not come out of that call
  unraisable  (raises) the error is a class of this module, and nothing the function can reach
              raises it (read from the source, not from a call)
  condition   (raises) the description names a parameter and a condition this probe can build
              ("If amount is negative"), the call was made, and it returned normally

An error is "strong" when a raise statement of the module itself raised it, and "weak" when it
came from elsewhere (int("x"), a call with arguments of the wrong shape). For a raises promise
the order is: a strong error that came out agrees; else a strong error swallowed disagrees;
else unraisable, then condition, disagree; else a weak error that came out agrees; else a weak
error swallowed disagrees; else not_reached.
"""
from __future__ import annotations

import ast
import asyncio
import builtins
import contextlib
import hashlib
import importlib.util
import inspect
import io
import itertools
import logging
import random
import re
import signal
import sys
import textwrap
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterator

MAX_CALLS = 400          # per promise
CALL_SECONDS = 1.0       # one call may take this long
PROMISE_SECONDS = 8.0    # all the calls for one promise
GENERIC = {"Exception", "BaseException"}
CALLABLE_NAMES = {"fn", "func", "f", "g", "callback", "cb", "handler", "operation", "op", "predicate", "pred",
                  "joiner", "reducer", "mapper", "action", "task", "work", "step", "hook", "listener", "factory",
                  "thunk", "fns", "funcs", "functions", "callbacks", "handlers", "steps", "tasks", "on_error",
                  "key", "transform", "combine", "check", "validator", "producer", "consumer", "loader"}
NUMBERS = [1, 0, -1, 2.5, 10 ** 9, -10 ** 9]
TEXTS = ["x", "", "12", " "]
LISTS: list = [[1, 2], [], ["x", "y"], [1, "x"], [None], [(0, 10), (5, 15)], [{"a": 1}]]
DICTS: list = [{"a": 1}, {}, {"x": "y"}]
UNTYPED = [1, "x", [1, 2], {"a": 1}, 0, -1, "", [], {}, None, 2.5, "12", 10 ** 9]
FOLLOW: list[tuple] = [(), (1,), ("x",), ([1, 2],), ({"a": 1},), ([],), (None,), (0,)]


@dataclass
class Outcome:
    verdict: str        # agrees | disagrees | not_reached
    evidence: str       # the call that shows it, in words
    how: str = ""       # example | planted | swallowed | unraisable | condition | came_out | ""


class _TimeUp(BaseException):
    pass


class Planted(Exception):
    """The error this probe plants in a function it hands over."""


class _Raiser:
    def __init__(self, make: Callable[[], BaseException] | None = None) -> None:
        self.called = False
        self.error = make() if make else Planted("planted by errorpath")

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        self.called = True
        raise self.error

    def __repr__(self) -> str:
        return "<a function that raises>"


class _Pending:
    """What an async function that raises gives back: the error comes when it is awaited."""

    def __init__(self, owner: "_AsyncRaiser") -> None:
        self.owner = owner

    def __await__(self) -> Any:
        self.owner.called = True
        raise self.owner.error
        yield   # pragma: no cover  (makes this a generator, as __await__ must be)


class _AsyncRaiser(_Raiser):
    """Raises when awaited. `called` is set only then: a function that never awaits what its
    callback returns is not using it as an async function, and that says nothing."""

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        return _Pending(self)

    def __repr__(self) -> str:
        return "<an async function that raises>"


def _benign(*args: Any, **kwargs: Any) -> Any:
    return args[0] if args else None


_benign.__qualname__ = "<a function that returns its argument>"


def load_module(path: str | Path) -> Any:
    """Import a file by its path, under a name of its own, so that two files with one name
    (two bricks' __init__.py) never meet."""
    path = Path(path).resolve()
    name = "_errorpath_" + hashlib.sha1(str(path).encode()).hexdigest()[:12]
    if name in sys.modules:
        return sys.modules[name]
    locations = [str(path.parent)] if path.name == "__init__.py" else None
    spec = importlib.util.spec_from_file_location(name, path, submodule_search_locations=locations)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


def _error_class(module: Any, name: str) -> type | None:
    found = getattr(module, name, None) or getattr(builtins, name, None)
    if isinstance(found, type):
        return found
    for value in vars(module).values():
        if isinstance(value, type) and value.__name__ == name:
            return value
    return None


def _is(exc_type: type, cls: type | None, name: str) -> bool:
    if cls is not None and issubclass(exc_type, cls):
        return True
    return name in {c.__name__ for c in exc_type.__mro__}


def _show(value: Any) -> str:
    if value is _benign:
        return "<a function>"
    try:
        text = repr(value)
    except Exception:
        text = f"<{type(value).__name__}>"
    return text if len(text) <= 40 else text[:37] + "..."


def _call_text(name: str, args: tuple, kwargs: dict) -> str:
    parts = [_show(a) for a in args] + [f"{k}={_show(v)}" for k, v in kwargs.items()]
    return f"{name}({', '.join(parts)})"


# ── one observed call ────────────────────────────────────────────────────────

@dataclass
class _Seen:
    error: BaseException | None     # what came out, None for a normal return
    inside: list[tuple[type, bool]] # (error type, strong) for each error raised in the module on the way
    value: Any = None
    strong: bool = False            # the error that came out was raised by a raise statement of the module


_RAISE_LINES: dict[str, set[int]] = {}


def _raise_lines(module_file: str) -> set[int]:
    """The lines of a file that are part of a raise statement."""
    if module_file not in _RAISE_LINES:
        lines: set[int] = set()
        try:
            tree = ast.parse(Path(module_file).read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Raise):
                    lines.update(range(node.lineno, (node.end_lineno or node.lineno) + 1))
        except (OSError, SyntaxError, ValueError):
            pass
        _RAISE_LINES[module_file] = lines
    return _RAISE_LINES[module_file]


async def _no_sleep(delay: float = 0, result: Any = None) -> Any:
    return result


async def _await(value: Any) -> Any:
    return await value


def _observe(thunk: Callable[[], Any], module_file: str) -> _Seen:
    """Run one call to its end (awaiting what it returns, reading what it yields) and say what
    came out and which errors were raised inside the module on the way."""
    inside: list[tuple[type, bool]] = []
    first: dict[int, bool] = {}     # error object -> was it raised by a raise statement of the module
    keep: list = []                 # holds the errors, so that their ids stay their own
    noted: set[int] = set()
    raise_lines = _raise_lines(module_file)

    def tracer(frame: Any, event: str, arg: Any) -> Any:
        if event == "exception":
            key = id(arg[1])
            mine = frame.f_code.co_filename == module_file
            if key not in first:        # where it was raised: the first frame that sees it
                first[key] = mine and frame.f_lineno in raise_lines
                keep.append(arg[1])
            if mine and key not in noted:
                noted.add(key)
                inside.append((arg[0], first[key]))
        return tracer

    def time_up(signum: int, frame: Any) -> None:
        raise _TimeUp()

    timed = hasattr(signal, "SIGALRM") and threading.current_thread() is threading.main_thread()
    old_trace, old_sleep, old_asleep = sys.gettrace(), time.sleep, asyncio.sleep
    old_handler = signal.signal(signal.SIGALRM, time_up) if timed else None
    logging.disable(logging.CRITICAL)
    time.sleep = lambda seconds: None       # a wait is not what is being looked at
    asyncio.sleep = _no_sleep               # type: ignore[assignment]
    seen = _Seen(None, inside)
    try:
        if timed:
            signal.setitimer(signal.ITIMER_REAL, CALL_SECONDS)
        sys.settrace(tracer)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            value = thunk()
            if inspect.isawaitable(value):
                value = asyncio.run(_await(value))
            if inspect.isgenerator(value):
                value = list(itertools.islice(value, 50))
            seen.value = value
    except _TimeUp:
        seen.error = TimeoutError(f"no answer in {CALL_SECONDS} s")
    except BaseException as exc:    # everything a function can throw is an observation here
        seen.error = exc
        seen.strong = first.get(id(exc), False)
    finally:
        sys.settrace(old_trace)
        if timed:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, old_handler)
        time.sleep, asyncio.sleep = old_sleep, old_asleep
        logging.disable(logging.NOTSET)
    return seen


def _followable(value: Any) -> bool:
    return callable(value) and not isinstance(value, type)


def _observations(thunk: Callable[[], Any], text: str, module_file: str) -> Iterator[tuple[str, _Seen, bool]]:
    """The call itself and, when it returns a function, calls of that function too. Yields
    (the call in words, what was seen, whether this is the end of the road)."""
    first = _observe(thunk, module_file)
    if first.error is not None or not _followable(first.value):
        yield text, first, True
        return
    yield text, first, False
    for follow in FOLLOW:
        seen = _observe(lambda: first.value(*follow), module_file)
        yield f"{text}({', '.join(_show(a) for a in follow)})", seen, False


# ── building calls from a signature ──────────────────────────────────────────

STR_METHODS = {"strip", "lstrip", "rstrip", "split", "rsplit", "splitlines", "lower", "upper", "startswith", "endswith",
               "partition", "rpartition", "encode", "format", "isdigit", "isalpha", "isalnum", "replace", "title",
               "casefold", "removeprefix", "removesuffix", "zfill", "isspace", "isnumeric", "join"}
DICT_METHODS = {"get", "items", "keys", "values", "setdefault", "update", "popitem"}
LIST_METHODS = {"append", "extend", "sort", "insert", "reverse"}
ITER_CALLS = {"len", "sum", "sorted", "list", "tuple", "set", "enumerate", "zip", "min", "max", "any", "all",
              "iter", "reversed", "map", "filter"}


@dataclass
class _Shape:
    """A function seen from the outside and, where its source can be read, a little from the
    inside: how each parameter is used, and the text and numbers written in its module."""
    params: list[inspect.Parameter]
    uses: dict[str, set[str]]
    texts: list[str]
    numbers: list


def _function_node(func: Callable) -> ast.AST | None:
    try:
        target = func.__init__ if isinstance(func, type) else func
        tree = ast.parse(textwrap.dedent(inspect.getsource(target)))
    except (OSError, TypeError, SyntaxError, IndentationError):
        return None
    return tree.body[0] if tree.body else None


def _uses(node: ast.AST | None, names: set[str]) -> dict[str, set[str]]:
    """How each parameter is used in the body: called, iterated, as text, as a mapping, in sums."""
    uses: dict[str, set[str]] = {n: set() for n in names}
    if node is None:
        return uses

    def name(x: ast.AST) -> str | None:
        return x.id if isinstance(x, ast.Name) and x.id in names else None

    called = {n.func.id for n in ast.walk(node) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    for n in ast.walk(node):
        if isinstance(n, ast.Call):
            if name(n.func):
                uses[n.func.id].add("call")
            if isinstance(n.func, ast.Attribute) and name(n.func.value):
                kind = ("text" if n.func.attr in STR_METHODS else "dict" if n.func.attr in DICT_METHODS
                        else "list" if n.func.attr in LIST_METHODS else None)
                if kind:
                    uses[n.func.value.id].add(kind)
            if isinstance(n.func, ast.Name) and n.func.id in ITER_CALLS:
                for a in n.args:
                    if name(a):
                        uses[a.id].add("iter")
            for a in n.args:
                if isinstance(a, ast.Starred) and name(a.value):
                    uses[a.value.id].add("iter")
        elif isinstance(n, (ast.For, ast.AsyncFor, ast.comprehension)) and name(n.iter):
            uses[n.iter.id].add("iter")
            if isinstance(n.target, ast.Name) and n.target.id in called:
                uses[n.iter.id].add("call")     # "for fn in fns: fn(x)": a parameter of functions
        elif isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow)):
            for side in (n.left, n.right):
                if name(side):
                    uses[side.id].add("number")
        elif isinstance(n, ast.Compare) and any(isinstance(op, (ast.Lt, ast.LtE, ast.Gt, ast.GtE)) for op in n.ops):
            for side in [n.left, *n.comparators]:
                if name(side):
                    uses[side.id].add("number")
        elif isinstance(n, ast.Subscript) and name(n.value):
            uses[n.value.id].add("index")
        elif isinstance(n, ast.Await) and name(n.value):
            uses[n.value.id].add("await")
    return uses


def _written(func: Callable) -> tuple[list[str], list]:
    """Short texts and numbers written in the function's module and docstring. A parser's unit
    letters or a limit's number are there, and inputs made from them get further in."""
    texts: list[str] = []
    numbers: list = []
    module = inspect.getmodule(func.__init__ if isinstance(func, type) else func)
    try:
        tree = ast.parse(inspect.getsource(module)) if module else None
    except (OSError, TypeError, SyntaxError):
        tree = None
    if tree is not None:
        docs = {id(n.value) for n in ast.walk(tree) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)}
        for n in ast.walk(tree):
            if isinstance(n, ast.Constant) and id(n) not in docs:
                if isinstance(n.value, str) and 0 < len(n.value) <= 12 and n.value not in texts:
                    texts.append(n.value)
                elif type(n.value) in (int, float) and abs(n.value) > 1 and n.value not in numbers:
                    numbers.append(n.value)
    doc = inspect.getdoc(func) or ""
    shown: list[str] = []
    for quoted in re.findall(r'"([^"\n]{1,24})"', doc) + re.findall(r"'([^'\n]{1,24})'", doc):
        # an example the docstring shows, and its two halves: a well-formed input cut short
        for piece in (quoted, quoted[:len(quoted) // 2], quoted[len(quoted) // 2:]):
            if piece and piece not in shown:
                shown.append(piece)
    return shown[:9] + [t for t in texts if t not in shown][:8], numbers[:4]


def _shape(func: Callable) -> _Shape:
    try:
        sig = inspect.signature(func)
        params = [p for p in sig.parameters.values() if p.kind is not inspect.Parameter.VAR_KEYWORD]
    except (TypeError, ValueError):
        params = []
    texts, numbers = _written(func)
    return _Shape(params, _uses(_function_node(func), {p.name for p in params}), texts, numbers)


def _is_callable_param(p: inspect.Parameter, shape: _Shape) -> bool:
    ann = "" if p.annotation is inspect.Parameter.empty else str(p.annotation).lower()
    if "callable" in ann or "awaitable" in ann or "coroutine" in ann:
        return True
    if p.default is not inspect.Parameter.empty and inspect.isroutine(p.default):
        return True
    if "call" in shape.uses.get(p.name, ()):
        return True
    known = shape.uses.get(p.name, set()) & {"text", "dict", "number", "index", "list"}
    return not ann and not known and p.name.lower() in CALLABLE_NAMES


def _values(p: inspect.Parameter, shape: _Shape) -> list:
    """Values to try for one parameter, the most ordinary first: from its annotation, else from
    how the body uses it, else a bit of everything."""
    if _is_callable_param(p, shape):
        return [_benign]
    ann = "" if p.annotation is inspect.Parameter.empty else str(p.annotation).lower()
    uses = shape.uses.get(p.name, set())
    texts = TEXTS + [t for lit in shape.texts for t in (lit, "x" + lit, "12" + lit)]
    numbers = NUMBERS + [n for lit in shape.numbers for n in (lit, lit + 1)]
    vals: list = []
    if re.search(r"\b(list|sequence|iterable|tuple|set|collection)\b", ann):
        vals += LISTS
    if re.search(r"\b(dict|mapping)\b", ann):
        vals += DICTS
    if re.search(r"\bstr\b", ann):
        vals += texts
    if re.search(r"\b(int|float)\b", ann):
        vals += numbers
    if re.search(r"\bbool\b", ann):
        vals += [True, False]
    if re.search(r"\bbytes\b", ann):
        vals += [b"x", b""]
    if not vals:
        if "text" in uses:
            vals += texts
        if "dict" in uses:
            vals += DICTS
        if "number" in uses:
            vals += numbers
        if "list" in uses or ("iter" in uses and "text" not in uses and "dict" not in uses):
            vals += LISTS + (["xy"] if "list" not in uses else [])
        if "index" in uses and not vals:
            vals += DICTS[:1] + LISTS[:1] + TEXTS[:1] + DICTS[1:2] + LISTS[1:2]
    if vals:
        vals = vals + [None] + ([3] if not any(type(v) in (int, float) for v in vals) else ["x"])
    else:
        vals = list(UNTYPED) + texts[len(TEXTS):][:6]
    if p.default is not inspect.Parameter.empty and not any(p.default is v for v in vals):
        vals.insert(0, p.default)
    return vals


def _bind(params: list[inspect.Parameter], chosen: dict[str, Any]) -> tuple[tuple, dict]:
    args: list = []
    kwargs: dict = {}
    for p in params:
        value = chosen[p.name]
        if p.kind is inspect.Parameter.VAR_POSITIONAL:
            args.extend(value)
        elif p.kind is inspect.Parameter.KEYWORD_ONLY:
            kwargs[p.name] = value
        else:
            args.append(value)
    return tuple(args), kwargs


def _pools(shape: _Shape) -> dict[str, list]:
    pools = {}
    for p in shape.params:
        vals = _values(p, shape)
        if p.kind is inspect.Parameter.VAR_POSITIONAL:
            vals = [(vals[0],), (), (vals[0], vals[0])] + [(v,) for v in vals[1:4]]
        pools[p.name] = vals
    return pools


def _mixed(shape: _Shape, pools: dict[str, list], name: str) -> bool:
    """Is this a parameter nothing is known about (so its values are of every kind)?"""
    p = next(q for q in shape.params if q.name == name)
    return (p.annotation is inspect.Parameter.empty and not shape.uses.get(name)
            and p.default is inspect.Parameter.empty and len(pools[name]) > 4)


def _bases(shape: _Shape, pools: dict[str, list]) -> list[dict[str, Any]]:
    """A few ordinary calls: every parameter at its first value; the parameters nothing is
    known about then take their second, third and fourth kind of value together."""
    out = []
    for k in range(4):
        out.append({n: pools[n][k] if _mixed(shape, pools, n) else pools[n][0] for n in pools})
    unique: list[dict] = []
    for b in out:
        if not any(_same(b, u) for u in unique):
            unique.append(b)
    return unique


def _same(a: dict, b: dict) -> bool:
    return all(type(a[k]) is type(b[k]) and (a[k] is b[k] or _show(a[k]) == _show(b[k])) for k in a)


def _plans(shape: _Shape, fixed: dict[str, Any] | None = None) -> Iterator[dict[str, Any]]:
    """Choices of arguments: the ordinary calls, then one parameter changed at a time, then
    every mix when there are few enough, else a fixed-seed sample of them. `fixed` holds
    parameters that keep one value."""
    pools = _pools(shape)
    for name, value in (fixed or {}).items():
        pools[name] = [value]
    seen: set[str] = set()

    def fresh(choice: dict) -> bool:
        key = "|".join(f"{type(v).__name__}:{_show(v)}" for v in choice.values())
        if key in seen:
            return False
        seen.add(key)
        return True

    bases = _bases(shape, pools)
    for base in bases:
        if fresh(base):
            yield base
    for base in bases:
        for name in pools:
            for value in pools[name]:
                choice = dict(base, **{name: value})
                if fresh(choice):
                    yield choice
    total = 1
    for vals in pools.values():
        total *= len(vals)
    if total <= MAX_CALLS * 4:
        names = list(pools)
        for combo in itertools.product(*(pools[n] for n in names)):
            choice = dict(zip(names, combo))
            if fresh(choice):
                yield choice
        return
    rng = random.Random(1)
    for _ in range(MAX_CALLS * 2):
        choice = {n: rng.choice(pools[n]) for n in pools}
        if fresh(choice):
            yield choice


WORDS = [   # a condition in words, and values that meet it
    (r"\bnegative\b|\bbelow zero\b|\bless than (?:zero|0)\b|< ?0\b", [-1, -2.5]),
    (r"\bnot positive\b|\bnon-?positive\b|<= ?0\b|\bzero or (?:less|negative)\b", [0, -1]),
    (r"\bzero\b|== ?0\b|\bis 0\b", [0]),
    (r"\bempty\b|\bblank\b|\bno (?:items|elements|entries|values)\b", ["", [], {}]),
    (r"\bnone\b|\bnull\b|\bnot (?:given|provided|set)\b", [None]),
    (r"\bnot (?:a |an )?(?:valid |well.formed |whole )?(?:number|numeric|integer|int|float|digits?)\b|\bnon-?numeric\b"
     r"|\bcannot be (?:parsed|read|converted)\b|\bmalformed\b|\bnot parse\w*\b|\binvalid\b|\bnot valid\b",
     ["not a number", "12x", "§"]),
    (r"\bnot (?:found|known|registered|present|defined)\b|\bunknown\b|\bmissing\b|\bdoes not exist\b|\bno such\b"
     r"|\bnot in\b|\bno \w+ (?:defines|has|contains|holds|matches|knows)\b|\b(?:is|are)n't in\b",
     ["no-such-name-errorpath"]),
    (r"\bnot callable\b|\bnot a function\b", [3]),
    (r"\bnot (?:a |an )?(?:str|string|text)\b", [3, None]),
    (r"\btoo (?:long|large|big|many|high)\b|\bexceeds?\b|\babove\b|\bgreater than\b|\bmore than\b|\bover\b",
     [10 ** 9, "x" * 5000]),
    (r"\btoo (?:small|low|short|few)\b|\bbelow\b|\bless than\b|\bunder\b|\bfewer than\b|\bat least\b",
     [-10 ** 9, [], [(0, 0)]]),
]
NOT_THAT = re.compile(r"\b(?:not|non)[- ](?:negative|empty|zero|blank|none|null)\b", re.I)


def _mentions(text: str, name: str) -> bool:
    return bool(re.search(r"(?<![\w.])" + re.escape(name.lower()) + r"(?![\w(])", text.lower()))


def _directed(text: str, shape: _Shape) -> list[tuple[str, Any]]:
    """(parameter, value) pairs that meet the condition the description states, when it names a
    parameter (or there is only one to mean) and uses words this probe knows."""
    lowered = text.lower()
    if NOT_THAT.search(lowered) or re.search(r"\bunless\b", lowered):
        return []
    plain = [p for p in shape.params
             if not _is_callable_param(p, shape) and p.kind is not inspect.Parameter.VAR_POSITIONAL]
    named = [p for p in plain if _mentions(text, p.name)]
    if not named and len(plain) == 1:
        named = plain
    if len(named) != 1:
        return []
    out = []
    for pattern, values in WORDS:
        if re.search(pattern, lowered):
            out.extend((named[0].name, v) for v in values)
    return out


# ── reading the source: can the error be raised at all? ──────────────────────

# Calls that raise none of the built-in errors in QUIET_ERRORS, whatever they are given.
QUIET_CALLS = {"len", "isinstance", "bool", "abs", "repr", "print", "id", "type", "callable", "sorted", "enumerate",
               "reversed", "any", "all", "sum", "str", "list", "tuple", "set", "frozenset", "hasattr", "issubclass"}
QUIET_METHODS = {"find", "rfind", "isspace", "isdigit", "isalpha", "isalnum", "startswith", "endswith", "strip",
                 "lstrip", "rstrip", "lower", "upper", "append", "extend", "get", "items", "keys", "values", "copy",
                 "add", "setdefault", "join", "clear", "count", "casefold", "title", "discard", "update"}
QUIET_ERRORS = (ValueError, LookupError, ZeroDivisionError)


def _could_raise_quietly(n: ast.AST, cls: type) -> bool:
    """Can this piece of syntax raise the built-in error `cls` with no raise statement?"""
    if isinstance(n, (ast.With, ast.AsyncWith, ast.Await, ast.Yield, ast.YieldFrom, ast.Import, ast.ImportFrom)):
        return True                                     # other code runs here; it may raise anything
    if issubclass(ValueError, cls) or issubclass(cls, ValueError):
        if isinstance(n, (ast.For, ast.AsyncFor, ast.comprehension, ast.Assign)):
            targets = n.targets if isinstance(n, ast.Assign) else [n.target]
            if any(isinstance(t, (ast.Tuple, ast.List)) for t in targets):
                return True                             # unpacking
        if isinstance(n, ast.FormattedValue) and n.format_spec is not None:
            return True
        if isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Mod, ast.Pow, ast.LShift, ast.RShift)):
            return True
    if issubclass(cls, LookupError) or issubclass(LookupError, cls):
        if isinstance(n, ast.Subscript) or isinstance(n, ast.Delete):
            return True
    if issubclass(cls, ArithmeticError) or issubclass(ArithmeticError, cls):
        if isinstance(n, (ast.BinOp, ast.AugAssign)) and isinstance(n.op, (ast.Div, ast.FloorDiv, ast.Mod, ast.Pow)):
            return True
    return False


def _unraisable(module: Any, qualname: str, cls: type | None) -> str:
    """Is there nothing, in what the function can reach inside the module, that could raise
    this error? Then the reason in words, else "". Two cases are judged, and no other:
      an error class this module defines: no raise statement could be it;
      ValueError, a lookup error or a division error: also no syntax that raises it by itself
      (unpacking, x[key], a division), and no call other than to the module's own functions
      and a short list of calls known to raise none of these.
    Careful on purpose: a bare raise, a raise of a variable, a call of a parameter, or any call
    not known to be quiet all mean "could be", and then nothing is claimed."""
    if cls is None:
        return ""
    own = getattr(cls, "__module__", None) == module.__name__
    if not own and not (cls.__module__ == "builtins" and issubclass(cls, QUIET_ERRORS)):
        return ""
    try:
        tree = ast.parse(inspect.getsource(module))
    except (OSError, TypeError, SyntaxError):
        return ""
    defs: dict[str, list[ast.AST]] = {}
    classes: dict[str, ast.ClassDef] = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            defs.setdefault(node.name, []).append(node)
        elif isinstance(node, ast.ClassDef):
            classes[node.name] = node
    start: ast.AST = tree
    for part in qualname.split("."):
        start = next((n for n in ast.iter_child_nodes(start)
                      if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.name == part), None)
        if start is None:
            return ""
    params = {a.arg for a in ast.walk(start) if isinstance(a, ast.arg)} - {"self", "cls"}
    todo, done = [start], set()
    while todo:
        node = todo.pop()
        if id(node) in done:
            continue
        done.add(id(node))
        for n in ast.walk(node):
            if isinstance(n, ast.Raise):
                exc = n.exc.func if isinstance(n.exc, ast.Call) else n.exc
                if not isinstance(exc, ast.Name):
                    return ""                       # bare raise, raise self.x(...): could be it
                raised = getattr(module, exc.id, None) or getattr(builtins, exc.id, None)
                if not isinstance(raised, type) or issubclass(raised, cls):
                    return ""                       # a variable, or the error itself
            elif not own and _could_raise_quietly(n, cls):
                return ""
            elif isinstance(n, ast.Call):
                f = n.func
                if isinstance(f, ast.Name) and f.id in params:
                    return ""                       # a function it was given may raise anything
                called = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None
                if not own and called not in defs and called not in classes and not (
                        called in QUIET_CALLS if isinstance(f, ast.Name) else called in QUIET_METHODS):
                    return ""                       # a call that is not known to be quiet
                if called in classes:
                    todo += [m for m in classes[called].body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))]
                todo += defs.get(called or "", [])
            elif isinstance(n, (ast.Subscript, ast.Attribute)) and isinstance(n.ctx, ast.Load):
                for special in ("__getitem__", "__getattr__", "__missing__"):
                    todo += defs.get(special, [])
    name = qualname.rsplit(".", 1)[-1]
    if own:
        return f"{cls.__name__} is a class of this module, and nothing {name} can reach in it raises {cls.__name__}"
    return f"nothing in {name} can raise {cls.__name__}: no raise of it, and no operation or call that gives one"


# ── the two kinds of promise ─────────────────────────────────────────────────

def _target(module: Any, qualname: str) -> tuple[Callable[[], Callable] | None, str]:
    """A way to get the function ready to call (for a method: on a fresh object), or why not."""
    parts = qualname.split(".")
    owner = module
    for part in parts[:-1]:
        owner = getattr(owner, part, None)
    func = getattr(owner, parts[-1], None) if owner is not None else None
    if func is None:
        return None, f"{qualname} is not in the module"
    if owner is module:
        return (lambda: func), ""
    raw = inspect.getattr_static(owner, parts[-1])
    if isinstance(raw, (staticmethod, classmethod)):
        return (lambda: getattr(owner, parts[-1])), ""
    module_file = getattr(module, "__file__", "") or ""
    shape = _shape(owner)
    for choice in itertools.islice(_plans(shape), 40):
        args, kwargs = _bind(shape.params, choice)
        if _observe(lambda: owner(*args, **kwargs), module_file).error is None:
            return (lambda: getattr(owner(*args, **kwargs), parts[-1])), ""
    return None, f"could not make a {owner.__name__} to call {parts[-1]} on"


def _run_example(module: Any, source: str, module_file: str) -> _Seen:
    scope = dict(vars(module))

    def thunk() -> Any:
        try:
            return eval(compile(source, "<example>", "eval"), scope)
        except SyntaxError:
            exec(compile(source, "<example>", "exec"), scope)
            return None

    return _observe(thunk, module_file)


def _after(seen: _Seen) -> str:
    return "returned " + _show(seen.value) if seen.error is None else f"raised {type(seen.error).__name__} instead"


def _check_raises(module: Any, qualname: str, error: str, text: str, examples: list[dict]) -> Outcome:
    cls = _error_class(module, error)
    module_file = getattr(module, "__file__", "") or ""
    name = qualname.rsplit(".", 1)[-1]

    relevant = [ex for ex in examples if ex.get("error") == error]
    for ex in relevant:
        seen = _run_example(module, ex["source"], module_file)
        if seen.error is None or not _is(type(seen.error), cls, error):
            got = "returned " + _show(seen.value) if seen.error is None else f"raised {type(seen.error).__name__}"
            return Outcome("disagrees", f"the docstring's own example `{ex['source']}` should raise {error}; it {got}", "example")
    if relevant:
        return Outcome("agrees", f"the docstring's example `{relevant[0]['source']}` raised {error}", "example")

    make, why = _target(module, qualname)
    if make is None:
        return Outcome("not_reached", why)
    is_method = "." in qualname
    shape = _shape(make())
    params = shape.params
    directed = _directed(text, shape)
    found = {"weak_out": "", "strong_in": "", "weak_in": "", "condition": ""}
    directed_raised = False
    deadline = time.monotonic() + PROMISE_SECONDS
    calls = 0

    def attempts() -> Iterator[tuple[dict, bool]]:
        pools = _pools(shape)
        for pname, value in directed:      # the stated condition first: on each ordinary call,
            for base in _bases(shape, pools):
                yield dict(base, **{pname: value}), True
        for pname, value in directed:      # then with each other parameter changed in turn
            for base in _bases(shape, pools)[:1]:
                for other in pools:
                    for v in pools[other] if other != pname else []:
                        yield dict(base, **{pname: value, other: v}), True
        for choice in _plans(shape):
            yield choice, False

    for choice, is_directed in attempts():
        if calls >= MAX_CALLS or time.monotonic() > deadline:
            break
        calls += 1
        args, kwargs = _bind(params, choice)
        func = make()
        said_call = _call_text(name, args, kwargs)
        observed = list(_observations(lambda: func(*args, **kwargs), said_call, module_file))
        if is_method and observed[-1][1].error is None and observed[-1][2]:
            # a method may only fail on an object that has been used: the same call again, a few times
            for again in range(2, 12):
                seen = _observe(lambda: func(*args, **kwargs), module_file)
                observed.append((f"{said_call}, call {again} on one object", seen, False))
                if seen.error is not None:
                    break
        for said, seen, final in observed:
            came_out = seen.error is not None and _is(type(seen.error), cls, error)
            if came_out and seen.strong:
                return Outcome("agrees", f"{said} raised {type(seen.error).__name__}", "came_out")
            if came_out:
                found["weak_out"] = found["weak_out"] or f"{said} raised {type(seen.error).__name__}"
                directed_raised = directed_raised or is_directed
                continue
            if error not in GENERIC:
                for exc_type, strong in seen.inside:
                    key = "strong_in" if strong else "weak_in"
                    if _is(exc_type, cls, error) and not found[key]:
                        found[key] = f"{said}: {error} was raised inside and did not come out; the call {_after(seen)}"
            if is_directed and final and seen.error is None and not found["condition"]:
                found["condition"] = f"{said} meets the stated condition and returned {_show(seen.value)}; no {error} came out"
    if found["strong_in"]:
        return Outcome("disagrees", found["strong_in"], "swallowed")
    cannot = "" if found["weak_out"] else _unraisable(module, qualname, cls)   # a call that raised it settles "can"
    if cannot:
        return Outcome("disagrees", cannot, "unraisable")
    if found["condition"] and not directed_raised:
        if found["weak_in"]:    # both show it; the swallowed error is the plainer account
            return Outcome("disagrees", found["weak_in"], "swallowed")
        return Outcome("disagrees", found["condition"], "condition")
    if found["weak_out"]:
        return Outcome("agrees", found["weak_out"], "came_out")
    if found["weak_in"]:
        return Outcome("disagrees", found["weak_in"], "swallowed")
    return Outcome("not_reached", f"{calls} calls of {name}, none reached {error}")


def _in_chain(error: BaseException, planted: list[BaseException]) -> bool:
    """The planted error itself, or an error that names it as its cause (raise ... from)."""
    cur: BaseException | None = error
    for _ in range(10):
        if cur is None:
            return False
        if any(cur is p for p in planted):
            return True
        cur = cur.__cause__
    return False


def _planted_error(module: Any, error: str) -> Callable[[], BaseException] | None:
    """For a promise that names the error passed on ("ConnectionError: the error from the last
    attempt"): a maker of that very kind of error, so that code which only lets that kind
    through, or only retries on it, is met on its own ground."""
    cls = _error_class(module, error)
    if error in GENERIC or cls is None or not issubclass(cls, Exception):
        return None
    try:
        cls("planted by errorpath")
    except Exception:
        return None
    return lambda: cls("planted by errorpath")


def _check_passes_on(module: Any, qualname: str, text: str, error: str = "Exception") -> Outcome:
    maker = _planted_error(module, error)
    module_file = getattr(module, "__file__", "") or ""
    name = qualname.rsplit(".", 1)[-1]
    make, why = _target(module, qualname)
    if make is None:
        return Outcome("not_reached", why)
    shape = _shape(make())
    params = shape.params
    takers = [p for p in params if _is_callable_param(p, shape)]
    if not takers:
        return Outcome("not_reached", f"{name} takes no function to plant an error in")
    named = [p for p in takers if _mentions(text, p.name)]
    plant_sets = [[p] for p in (named or takers)]
    if len(takers) > 1:
        plant_sets.append(takers)       # every function it is given raises
    deadline = time.monotonic() + PROMISE_SECONDS
    calls = 0
    # A function that awaits what its callback returns is using it as an async function; what
    # it does with an async function that raises is then what counts. Async raisers go second
    # and, when one of them was awaited, their verdict replaces the plain raisers'.
    verdicts: dict[type, Outcome | None] = {}
    is_async = inspect.iscoroutinefunction(make()) or inspect.isasyncgenfunction(make())
    for kind in (_Raiser, _AsyncRaiser) if is_async else (_Raiser,):
        came_out = hidden = ""
        for plant in plant_sets:
            for many in (1, 2):
                for choice in itertools.islice(_plans(shape, {p.name: None for p in plant}), 40):
                    if calls >= MAX_CALLS or time.monotonic() > deadline or came_out:
                        break
                    calls += 1
                    raisers: list[_Raiser] = []
                    for p in plant:
                        if p.kind is inspect.Parameter.VAR_POSITIONAL:
                            made = tuple(kind(maker) for _ in range(many))
                            raisers.extend(made)
                            choice[p.name] = made
                        else:
                            raisers.append(kind(maker))
                            choice[p.name] = raisers[-1]
                    planted = [r.error for r in raisers]
                    args, kwargs = _bind(params, choice)
                    func = make()
                    for said, seen, _final in _observations(lambda: func(*args, **kwargs), _call_text(name, args, kwargs), module_file):
                        if seen.error is not None and _in_chain(seen.error, planted):
                            came_out = f"{said}: the error raised by the function it was given came out"
                            break
                        if any(r.called for r in raisers) and not hidden:
                            hidden = f"{said}: the function it was given raised, and that error did not come out; the call {_after(seen)}"
                if not any(p.kind is inspect.Parameter.VAR_POSITIONAL for p in plant):
                    break       # "how many" only matters for *functions
        verdicts[kind] = (Outcome("agrees", came_out, "came_out") if came_out
                          else Outcome("disagrees", hidden, "planted") if hidden else None)
    verdict = verdicts.get(_AsyncRaiser) or verdicts[_Raiser]
    return verdict or Outcome("not_reached", f"{calls} calls of {name}, the planted function was never called")


def check_promise(module: Any, qualname: str, promise: dict, examples: list[dict] | None = None) -> Outcome:
    """Does `qualname` in `module` keep this promise? `promise` has kind, error and text."""
    try:
        if promise["kind"] == "passes_on":
            return _check_passes_on(module, qualname, promise.get("text", ""), promise.get("error", "Exception"))
        return _check_raises(module, qualname, promise["error"], promise.get("text", ""), examples or [])
    except Exception as exc:   # the probe's own trouble is never a verdict on the code
        return Outcome("not_reached", f"the probe failed: {type(exc).__name__}: {exc}")
