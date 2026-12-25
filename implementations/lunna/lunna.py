#!/usr/bin/env python3
"""lunna: a small language for code that AI writes and people must be able to trust.

Run:  python3 lunna.py test <file-or-folder>... [--json] [--max-steps N]
      python3 lunna.py eval '<expression>' [--use file.lunna] [--json] [--max-steps N]

For agents: lunna code cannot read files, use the network, keep state or run forever (every
evaluation has a step budget), so it is safe to run code an agent wrote. With --json the result
is one JSON object: for each failure its kind, name, line, message and, for a law, the exact
counterexample. Exit code 0 means everything passed, 1 means a failure, 2 means bad usage.

Design (see specs/lunna/LANGUAGE.md):
- every value is immutable and every function is pure: no hidden state, no side effects
- one equality (==): structural, NaN equals NaN, 1 equals 1.0, a boolean is never a number
- one total order (compare, <): NaN after every number, strings by code point
- records list their keys in sorted order, always
- integers are exact at any size; division by zero is an error, never a silent infinity
- laws are part of the language: `law name(x: Type, ...) = expr` is checked on built-in edge
  cases (NaN, -0, 2^53 + 1, "", emoji, ...) plus random ones, and may cite its Lean proof
Zero dependencies; Python 3.9 or later.
"""
import math
import os
import random
import re
import sys
import threading

KEYWORDS = {"fn", "let", "law", "test", "use", "in", "if", "then", "else", "true", "false",
            "nothing", "nan", "inf", "proved"}
TOKEN = re.compile(r"""
    (?P<ws>[ \t\r\n]+|\#[^\n]*)
  | (?P<num>\d+\.\d+|\d+)
  | (?P<str>"(?:\\.|[^"\\])*")
  | (?P<id>[A-Za-z_][A-Za-z0-9_]*)
  | (?P<op>=>|==|!=|<=|>=|&&|\|\||[-+*/%<>!=(){}\[\],.:])
""", re.X)


class LunnaError(Exception):
    pass


class Pair:
    __slots__ = ("a", "b")

    def __init__(self, a, b):
        self.a, self.b = a, b


class Closure:
    __slots__ = ("params", "body", "env", "name")

    def __init__(self, params, body, env, name="fn"):
        self.params, self.body, self.env, self.name = params, body, env, name


class Builtin:
    """A function written in Python. `host` marks one a host program adds (nolo's ask and agents):
    a Python error inside it is a fault of that program, and is reported as one."""
    __slots__ = ("fn", "arity", "name", "host")

    def __init__(self, fn, arity, name, host=False):
        self.fn, self.arity, self.name, self.host = fn, arity, name, host


def unescape(s):
    def u(m):
        c = m.group(1)
        if c.startswith("u{"):
            code = int(c[2:-1], 16)
            if code > 0x10FFFF:  # until 25 Dec 2026 a Python error that ended the whole run
                raise LunnaError(f"\\{c} names no character: the last one is \\u{{10FFFF}}")
            return chr(code)
        return {"n": "\n", "t": "\t", '"': '"', "\\": "\\"}.get(c, c)
    return re.sub(r"\\(u\{[0-9A-Fa-f]+\}|.)", u, s[1:-1])


def number(text):
    if "." in text:
        return float(text)
    try:
        n = int(text)
    except ValueError:  # more digits than MAX_BITS allows
        n = 1 << (MAX_BITS + 1)
    need(n.bit_length() <= MAX_BITS, f"a whole number of more than {MAX_BITS} bits is too large")
    return n


def tokenize(src, path):
    out, i = [], 0
    while i < len(src):
        m = TOKEN.match(src, i)
        if not m:
            line = src.count("\n", 0, i) + 1
            raise LunnaError(f"{path}:{line}: unexpected character {src[i]!r}")
        i = m.end()
        kind = m.lastgroup
        if kind == "ws":
            continue
        text = m.group()
        line = src.count("\n", 0, m.start()) + 1
        if kind == "str" or kind == "num":
            try:
                unescape(text) if kind == "str" else number(text)
            except LunnaError as err:
                raise LunnaError(f"{path}:{line}: {err}") from None
        if kind == "id" and text in KEYWORDS:
            kind = "kw"
        if kind == "id" and text.startswith("__"):
            # Kept for the interpreter (29 Nov 2026): a scope's link to the scope around it is the
            # name __parent__, so lunna code could read the interpreter's scopes as a record, every
            # name in reach, and with let __parent__ = ... in ... replace the link for what it ran.
            raise LunnaError(f"{path}:{line}: names starting with __ are kept for the interpreter: {text}")
        out.append((kind, text, line))
    out.append(("eof", "", src.count("\n") + 1))
    return out


class Parser:
    def __init__(self, toks, path):
        self.t, self.i, self.path = toks, 0, path

    def peek(self, k=0):
        return self.t[min(self.i + k, len(self.t) - 1)]

    def at(self, text, k=0):
        tok = self.peek(k)
        return tok[0] in ("op", "kw") and tok[1] == text

    def next(self):
        # The end of the code where more is needed is a lunna error (29 Nov 2026: a program cut off
        # after "{" ran the parser past its last token, an IndexError).
        if self.i >= len(self.t):
            raise LunnaError(f"{self.path}:{self.t[-1][2]}: the code ends where more is needed")
        tok = self.t[self.i]
        self.i += 1
        return tok

    def expect(self, text):
        tok = self.next()
        if tok[0] not in ("op", "kw") or tok[1] != text:
            raise LunnaError(f"{self.path}:{tok[2]}: expected {text!r}, found {tok[1]!r}")
        return tok

    def ident(self):
        tok = self.next()
        if tok[0] != "id":
            raise LunnaError(f"{self.path}:{tok[2]}: expected a name, found {tok[1]!r}")
        return tok[1]

    def program(self):
        decls = []
        while self.peek()[0] != "eof":
            tok = self.next()
            line = tok[2]
            if tok[0] != "kw" or tok[1] not in ("fn", "let", "law", "test", "use"):
                raise LunnaError(f"{self.path}:{line}: expected fn, let, law, test or use, found {tok[1]!r}")
            if tok[1] == "use":
                decls.append(("use", self.ident(), line))
            elif tok[1] == "let":
                name = self.ident()
                self.expect("=")
                decls.append(("let", name, self.expr(), line))
            elif tok[1] == "fn":
                name = self.ident()
                self.expect("(")
                params = self.names(")")
                self.expect("=")
                decls.append(("let", name, ("lam", params, self.expr(), name), line))
            elif tok[1] == "test":
                s = self.next()
                if s[0] != "str":
                    raise LunnaError(f"{self.path}:{line}: test needs a name in quotes")
                self.expect("=")
                decls.append(("test", unescape(s[1]), self.expr(), line))
            else:
                name = self.ident()
                self.expect("(")
                params = []
                while not self.at(")"):
                    p = self.ident()
                    self.expect(":")
                    params.append((p, self.ident()))
                    if not self.at(")"):
                        self.expect(",")
                self.expect(")")
                self.expect("=")
                body = self.expr()
                proof = None
                if self.at("proved"):
                    self.next()
                    proof = unescape(self.next()[1])
                decls.append(("law", name, params, body, proof, line))
        return decls

    def names(self, close):
        out = []
        while not self.at(close):
            out.append(self.ident())
            if not self.at(close):
                self.expect(",")
        self.expect(close)
        return out

    def expr(self):
        if self.at("if"):
            self.next()
            c = self.expr()
            self.expect("then")
            a = self.expr()
            self.expect("else")
            return ("if", c, a, self.expr())
        if self.at("let"):
            self.next()
            name = self.ident()
            self.expect("=")
            v = self.expr()
            self.expect("in")
            return ("letin", name, v, self.expr())
        if self.peek()[0] == "id" and self.at("=>", 1):
            name = self.ident()
            self.next()
            return ("lam", [name], self.expr(), "fn")
        if self.at("(") and self.lambda_ahead():
            self.next()
            params = self.names(")")
            self.expect("=>")
            return ("lam", params, self.expr(), "fn")
        return self.binary(0)

    def lambda_ahead(self):
        k = 1
        if self.at(")", k):
            return self.at("=>", k + 1)
        while True:
            if self.peek(k)[0] != "id":
                return False
            k += 1
            if self.at(")", k):
                return self.at("=>", k + 1)
            if not self.at(",", k):
                return False
            k += 1

    LEVELS = [["||"], ["&&"], ["==", "!="], ["<", "<=", ">", ">="], ["+", "-"], ["*", "/", "%"]]

    def binary(self, lvl):
        if lvl == len(self.LEVELS):
            return self.unary()
        left = self.binary(lvl + 1)
        while self.peek()[0] == "op" and self.peek()[1] in self.LEVELS[lvl]:
            op = self.next()[1]
            left = ("bin", op, left, self.binary(lvl + 1))
        return left

    def unary(self):
        if self.at("!") or self.at("-"):
            return ("un", self.next()[1], self.unary())
        return self.postfix()

    def postfix(self):
        e = self.primary()
        while True:
            if self.at("("):
                self.next()
                args = []
                while not self.at(")"):
                    args.append(self.expr())
                    if not self.at(")"):
                        self.expect(",")
                self.next()
                e = ("call", e, args)
            elif self.at("."):
                self.next()
                e = ("field", e, self.ident())
            else:
                return e

    def primary(self):
        tok = self.next()
        kind, text, line = tok
        if kind == "num":
            return ("lit", number(text))
        if kind == "str":
            return ("lit", unescape(text))
        if kind == "id":
            return ("var", text, line)
        if kind == "kw" and text in ("true", "false", "nothing", "nan", "inf"):
            return ("lit", {"true": True, "false": False, "nothing": None, "nan": math.nan, "inf": math.inf}[text])
        if text == "(":
            e = self.expr()
            self.expect(")")
            return e
        if text == "[":
            items = []
            while not self.at("]"):
                items.append(self.expr())
                if not self.at("]"):
                    self.expect(",")
            self.next()
            return ("list", items)
        if text == "{":
            fields = []
            while not self.at("}"):
                k = self.next()
                key = unescape(k[1]) if k[0] == "str" else k[1]
                self.expect(":")
                fields.append((key, self.expr()))
                if not self.at("}"):
                    self.expect(",")
            self.next()
            return ("rec", fields)
        raise LunnaError(f"{self.path}:{line}: unexpected {text!r}")


# ---------------------------------------------------------------- values

def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def is_nan(v):
    return isinstance(v, float) and v != v


def type_name(v):
    if v is None:
        return "nothing"
    if isinstance(v, bool):
        return "boolean"
    if is_num(v):
        return "number"
    if isinstance(v, str):
        return "string"
    if isinstance(v, tuple):
        return "list"
    if isinstance(v, Pair):
        return "pair"
    if isinstance(v, dict):
        return "object"
    return "function"


RANK = {"nothing": 0, "boolean": 1, "number": 2, "string": 3, "list": 4, "pair": 5, "object": 6, "function": 7}


def eq(a, b):
    charge(1)  # one step for every pair of values compared (25 Dec 2026, see charge)
    ta, tb = type_name(a), type_name(b)
    if ta != tb:
        return False
    if ta == "string":
        charge(len(a) // 1024 if len(a) == len(b) else 0)
    if ta == "number":
        return (is_nan(a) and is_nan(b)) or a == b
    if ta == "list":
        return len(a) == len(b) and all(eq(x, y) for x, y in zip(a, b))
    if ta == "pair":
        return eq(a.a, b.a) and eq(a.b, b.b)
    if ta == "object":
        return a.keys() == b.keys() and all(eq(a[k], b[k]) for k in a)
    if ta == "function":
        return a is b
    return a == b


def cmp(a, b):
    charge(1)
    ta, tb = type_name(a), type_name(b)
    if ta != tb:
        return -1 if RANK[ta] < RANK[tb] else 1
    if ta == "string":
        charge(min(len(a), len(b)) // 1024)
    if ta == "number":
        if is_nan(a) or is_nan(b):
            return 0 if (is_nan(a) and is_nan(b)) else (1 if is_nan(a) else -1)
        return (a > b) - (a < b)
    if ta in ("string", "boolean"):
        return (a > b) - (a < b)
    if ta == "list":
        for x, y in zip(a, b):
            c = cmp(x, y)
            if c:
                return c
        return (len(a) > len(b)) - (len(a) < len(b))
    if ta == "pair":
        return cmp(a.a, b.a) or cmp(a.b, b.b)
    if ta == "object":
        return cmp(tuple(Pair(k, a[k]) for k in sorted(a)), tuple(Pair(k, b[k]) for k in sorted(b)))
    if ta == "function" and a is not b:
        raise LunnaError("two different functions cannot be ordered")
    return 0


def show(v):
    t = type_name(v)
    if t == "nothing":
        return "nothing"
    if t == "boolean":
        return "true" if v else "false"
    if t == "number":
        return "nan" if is_nan(v) else repr(v)
    if t == "string":
        return '"' + v + '"'
    if t == "list":
        return "[" + ", ".join(show(x) for x in v) + "]"
    if t == "pair":
        return f"pair({show(v.a)}, {show(v.b)})"
    if t == "object":
        return "{" + ", ".join(f"{k}: {show(v[k])}" for k in sorted(v)) + "}"
    return f"<{getattr(v, 'name', 'fn')}>"


def told(v):
    """v for a report, outside the budget of the run it is about; a value too large to write is named so."""
    STEPS[0] = 0
    try:
        return show(weigh(v))
    except LunnaError:
        return f"a {type_name(v)} too large to show"


# ---------------------------------------------------------------- evaluation

def need(cond, msg):
    if not cond:
        raise LunnaError(msg)


def call(f, args):
    if isinstance(f, Builtin):
        charge(1)  # map(xs, len) calls len once for each element, and no code of the program runs for it
        need(f.arity is None or f.arity == len(args), f"{f.name} takes {f.arity} argument(s), got {len(args)}")
        if f.host:
            # Not "X cannot take ...": that message blamed the caller for faults in the host's own code
            # and hid two of them (30 Nov 2026; BUGS rows 478 and 486 were found only with a probe).
            try:
                return f.fn(*args)
            except (LunnaError, RecursionError):
                raise
            except Exception as err:
                raise LunnaError(f"{f.name}: internal error ({type(err).__name__}: {err}); this is a fault in the program "
                                 "that runs this code, not in the code") from err
        try:
            return f.fn(*args)
        except (TypeError, AttributeError, KeyError, IndexError, ValueError, OverflowError) as err:
            # A built-in given the wrong kind of value is a lunna error, not a crash of the
            # interpreter (29 Nov 2026: 56 of 432 calls with wrong kinds, len(1.5) or map(true, 1)
            # say, ended in a Python traceback and no result, also under --json).
            raise LunnaError(f"{f.name} cannot take {', '.join(type_name(a) for a in args)}") from err
    if not (isinstance(f, Closure)):
        raise LunnaError(f"{show(weigh(f))} is not a function")
    need(len(f.params) == len(args), f"{f.name} takes {len(f.params)} argument(s), got {len(args)}")
    env = dict(zip(f.params, args))
    env["__parent__"] = f.env
    return ev(f.body, env)


def lookup(env, name, line):
    while env is not None:
        if name in env:
            return env[name]
        env = env.get("__parent__")
    raise LunnaError(f"line {line}: unknown name {name!r}")


def _int_size(a, b) -> None:
    if isinstance(a, int) and isinstance(b, int) and not isinstance(a, bool) and not isinstance(b, bool):
        bits = a.bit_length() + b.bit_length()
        need(bits <= MAX_BITS + 1, f"a whole number of more than {MAX_BITS} bits is too large")
        charge(bits // 64)


def arith(op, a, b):
    if op == "+" and isinstance(a, str) and isinstance(b, str):
        need(len(a) + len(b) <= MAX_TEXT, f"a string of more than {MAX_TEXT} characters is too large")
        charge((len(a) + len(b)) // 8)
        return a + b
    if op == "+" and isinstance(a, tuple) and isinstance(b, tuple):
        need(len(a) + len(b) <= MAX_ITEMS, f"a list of more than {MAX_ITEMS} elements is too large")
        charge(len(a) + len(b))
        return a + b
    if not (is_num(a) and is_num(b)):  # the message only when needed: show() of a huge number is costly
        raise LunnaError(f"{op} needs two numbers, got {show(weigh(a))} and {show(weigh(b))}")
    try:
        return _arith(op, a, b)
    except OverflowError:  # a whole number past about 1.8e308 meets a decimal one (25 Dec 2026: it ended the run)
        raise LunnaError(f"{op}: a whole number too large for a decimal result") from None


def _arith(op, a, b):
    if op in ("+", "-", "*"):
        _int_size(a, b)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    need(b != 0, "division by zero")
    if isinstance(a, int) and isinstance(b, int):  # long division: the work grows with the product of the two sizes
        x, y = a.bit_length() // 64, b.bit_length() // 64
        charge(x + max(x - y, 0) * y // 256)
    if op == "%":
        need(isinstance(a, int) and isinstance(b, int), "% needs two whole numbers")
        return a % b
    if isinstance(a, int) and isinstance(b, int) and a % b == 0:
        return a // b
    return a / b


STEPS = [0]
LIMIT = [2_000_000]
# Sizes and their cost (29 Nov 2026). The step budget counted evaluations, not what one evaluation
# built, so a few dozen steps could exhaust the machine: doubling a string 40 times ran 17 s and
# ended in MemoryError, range(10^12) tried to build it, and repeated squaring made integers of
# billions of digits. Now building a string, list or number costs steps by its size, and none may
# pass these sizes.
MAX_TEXT = 10_000_000      # characters in one string
MAX_ITEMS = 1_000_000      # elements in one list
MAX_BITS = 1_000_000       # bits in one integer (about 300,000 digits)
if hasattr(sys, "set_int_max_str_digits"):
    # Python by itself reads and writes whole numbers of at most 4,300 digits, so until 25 Dec 2026 a
    # longer one, which lunna computes and compares, could not be read, shown or hashed.
    sys.set_int_max_str_digits(MAX_BITS * 3 // 10 + 1_100)


def charge(n: int) -> None:
    """Count n more steps of work, and stop at the budget."""
    STEPS[0] += n
    if STEPS[0] > LIMIT[0]:
        raise LunnaError(f"step budget exceeded ({LIMIT[0]} steps): the code runs too long or never ends")


def weigh(v):
    """Charge for work that visits all of v: a step for each value inside it and one for each 8
    characters of its text, before the work is done. (25 Dec 2026: the work of a built-in was free.
    A value can hold one part many times, so `(x, _) => [x, x]` folded 40 times is a list with 2^40
    ends built in 200 steps, and one ==, show, hash or compare of it ran for ever; map(xs, show)
    over a long list cost three steps. A run is now stopped wherever its time goes.)"""
    todo = [v]
    while todo:
        x = todo.pop()
        if isinstance(x, tuple):
            charge(1 + len(x))
            todo.extend(x)
        elif isinstance(x, Pair):
            charge(1)
            todo += [x.a, x.b]
        elif isinstance(x, dict):
            charge(1 + len(x) + sum(map(len, x)) // 8)
            todo.extend(x.values())
        elif isinstance(x, str):
            charge(1 + len(x) // 8)
        elif isinstance(x, int):
            charge(1 + x.bit_length() // 64)
    return v


def ev(e, env):
    STEPS[0] += 1
    if STEPS[0] > LIMIT[0]:
        raise LunnaError(f"step budget exceeded ({LIMIT[0]} steps): the code runs too long or never ends")
    k = e[0]
    if k == "lit":
        return e[1]
    if k == "var":
        return lookup(env, e[1], e[2])
    if k == "call":
        return call(ev(e[1], env), [ev(a, env) for a in e[2]])
    if k == "lam":
        return Closure(e[1], e[2], env, e[3])
    if k == "if":
        c = ev(e[1], env)
        if not (isinstance(c, bool)):
            raise LunnaError(f"if needs true or false, got {show(weigh(c))}")
        return ev(e[2] if c else e[3], env)
    if k == "letin":
        return ev(e[3], {e[1]: ev(e[2], env), "__parent__": env})
    if k == "bin":
        op = e[1]
        if op in ("&&", "||"):
            a = ev(e[2], env)
            if not (isinstance(a, bool)):
                raise LunnaError(f"{op} needs true or false, got {show(weigh(a))}")
            if a == (op == "||"):
                return a
            b = ev(e[3], env)
            if not (isinstance(b, bool)):
                raise LunnaError(f"{op} needs true or false, got {show(weigh(b))}")
            return b
        a, b = ev(e[2], env), ev(e[3], env)
        if op == "==":
            return eq(a, b)
        if op == "!=":
            return not eq(a, b)
        if op in ("<", "<=", ">", ">="):
            c = cmp(a, b)
            return {"<": c < 0, "<=": c <= 0, ">": c > 0, ">=": c >= 0}[op]
        return arith(op, a, b)
    if k == "un":
        v = ev(e[2], env)
        if e[1] == "!":
            if not (isinstance(v, bool)):
                raise LunnaError(f"! needs true or false, got {show(weigh(v))}")
            return not v
        if not (is_num(v)):
            raise LunnaError(f"- needs a number, got {show(weigh(v))}")
        return -v
    if k == "list":
        return tuple(ev(x, env) for x in e[1])
    if k == "rec":
        return {key: ev(v, env) for key, v in e[1]}
    if k == "field":
        r = ev(e[1], env)
        if not (isinstance(r, dict) and e[2] in r):
            raise LunnaError(f"no field {e[2]!r} in {show(weigh(r))}")
        return r[e[2]]
    raise LunnaError(f"cannot evaluate {k}")


def b_try(f, handler):
    try:
        return call(f, [])
    except LunnaError as err:
        return call(handler, [str(err)])
    except RecursionError:
        return call(handler, ["recursion too deep"])


def b_fail(msg):
    raise LunnaError(msg if isinstance(msg, str) else show(weigh(msg)))


def _range(n):
    if not (isinstance(n, int) and not isinstance(n, bool)):
        raise LunnaError(f"range needs a whole number, got {show(weigh(n))}")
    need(n <= MAX_ITEMS, f"a list of more than {MAX_ITEMS} elements is too large")
    charge(max(n, 0))
    return tuple(range(n))


def b_sort(xs, c):
    import functools
    return tuple(sorted(xs, key=functools.cmp_to_key(lambda a, b: call(c, [a, b]))))


def b_fold(xs, init, f):
    acc = init
    for x in xs:
        acc = call(f, [acc, x])
    return acc


def b_get(r, key, default):
    weigh(key if isinstance(r, dict) else r)
    return r[key] if key in r else default


def b_has(r, key):
    """Whether a record has a field, or a list an element, by lunna's own ==. (Until 25 Dec 2026 a list
    was searched with Python's, where 1 is true: has([1], true) was true.)"""
    if isinstance(r, tuple):
        return any(eq(x, key) for x in r)
    weigh(key if isinstance(r, dict) else r)  # a record hashes the whole key; a text is searched whole
    return key in r


HASH_MAX_DEPTH = 200  # MAX_DEPTH of the level 0 brick valid-text: how deep a value hash takes may be nested


def canonical(v, room=HASH_MAX_DEPTH):
    """The canonical encoding of a value (specs/level-0/hash/SPEC.md): equal values, equal bytes.
    room: how many more lists, pairs and objects may lie inside one another from here down
    (7 Dec 2026: a value nested deeper than 200 is refused, as in every language)."""
    import struct
    t = type_name(v)
    if room <= 0 and t in ("list", "pair", "object"):
        raise LunnaError("hash: a value nested deeper than 200 lists and objects has no canonical encoding")
    if t == "nothing":
        return b"n"
    if t == "boolean":
        return b"t" if v else b"f"
    if t == "number":
        if isinstance(v, float):
            if is_nan(v):
                return b"dnan"
            if v in (math.inf, -math.inf):
                return b"dinf" if v > 0 else b"d-inf"
            if v != math.floor(v):
                return b"dx" + struct.pack(">d", v).hex().encode()
        return b"di" + str(int(v)).encode()
    if t == "string":
        try:
            raw = v.encode("utf-8")
        except UnicodeEncodeError:  # a lone surrogate is U+FFFD, as in every language (29 Nov 2026)
            raw = v.encode("utf-16-be", "surrogatepass").decode("utf-16-be", "replace").encode("utf-8")
        return b"s" + str(len(raw)).encode() + b":" + raw
    if t == "list":
        return b"l" + str(len(v)).encode() + b":" + b"".join(canonical(x, room - 1) for x in v)
    if t == "pair":
        return b"p" + canonical(v.a, room - 1) + canonical(v.b, room - 1)
    if t == "object":
        enc = {k: canonical(k) for k in v}
        keys = sorted(v, key=lambda k: enc[k][enc[k].index(b":") + 1:])
        if any(enc[a] == enc[b] for a, b in zip(keys, keys[1:])):
            raise LunnaError("hash: two keys of an object are the same text once a lone surrogate is read as U+FFFD")
        return b"o" + str(len(v)).encode() + b":" + b"".join(enc[k] + canonical(v[k], room - 1) for k in keys)
    raise LunnaError("hash: a function has no fingerprint")


def b_hash(v):
    import hashlib
    return hashlib.sha256(canonical(v)).hexdigest()


_ED = []


def b_verify_signature(value, sig, public):
    """Ed25519 check of a signature over hash(value). The arithmetic lives in the Python level 1
    signature brick; lunna itself cannot sign, because it holds no secrets."""
    if not _ED:
        import importlib.util
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "python", "level-1", "signature", "__init__.py")
        need(os.path.exists(path), "verify_signature: the signature brick is not installed beside lunna")
        spec = importlib.util.spec_from_file_location("uncode_signature_for_lunna", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _ED.append(mod)
    ok = lambda t, n: isinstance(t, str) and len(t) == n and all(c in "0123456789abcdef" for c in t)
    if not (ok(sig, 128) and ok(public, 64)):
        return False
    try:
        return _ED[0].ed25519_verify(bytes.fromhex(public), b_hash(value).encode("ascii"), bytes.fromhex(sig))
    except LunnaError:
        return False


SIGNATURE_STEPS = 2000  # what one check of a signature costs: it takes about as long as so many steps

BUILTINS = {
    "hash": Builtin(lambda v: b_hash(weigh(v)), 1, "hash"),
    "verify_signature": Builtin(lambda v, sig, public: charge(SIGNATURE_STEPS) or b_verify_signature(weigh(v), sig, public), 3, "verify_signature"),
    "canonical": Builtin(lambda v: canonical(weigh(v)).decode("utf-8"), 1, "canonical"),
    "len": Builtin(lambda x: len(x), 1, "len"),
    "map": Builtin(lambda xs, f: tuple(call(f, [x]) for x in xs), 2, "map"),
    "filter": Builtin(lambda xs, p: tuple(x for x in xs if call(p, [x]) is True), 2, "filter"),
    "fold": Builtin(b_fold, 3, "fold"),
    "all": Builtin(lambda xs, p: all(call(p, [x]) is True for x in xs), 2, "all"),
    "any": Builtin(lambda xs, p: any(call(p, [x]) is True for x in xs), 2, "any"),
    "range": Builtin(_range, 1, "range"),
    "keys": Builtin(lambda r: tuple(sorted(charge(len(r)) or r)), 1, "keys"),
    "get": Builtin(b_get, 3, "get"),
    "has": Builtin(b_has, 2, "has"),
    "type": Builtin(type_name, 1, "type"),
    "compare": Builtin(cmp, 2, "compare"),
    "show": Builtin(lambda v: show(weigh(v)), 1, "show"),
    "fail": Builtin(b_fail, 1, "fail"),
    "try": Builtin(b_try, 2, "try"),
    "pair": Builtin(Pair, 2, "pair"),
    "first": Builtin(lambda p: p.a, 1, "first"),
    "second": Builtin(lambda p: p.b, 1, "second"),
    "sort": Builtin(b_sort, 2, "sort"),
    "is_nan": Builtin(is_nan, 1, "is_nan"),
    "codepoints": Builtin(lambda s: tuple(ord(c) for c in charge(len(s)) or s), 1, "codepoints"),
}

# ---------------------------------------------------------------- laws

NAN = math.nan
INT_EDGE = [0, 1, -1, 2, 7, -13, 2**53, 2**53 + 1, -(2**63), 10**30]
NUM_EDGE = [0, 1, -1, 2, 7, 0.0, -0.0, 0.1, 1.5, -2.5, math.inf, -math.inf, NAN, 2**53 + 1]
STR_EDGE = ["", "a", "b", "ab", "A", "\uff61", "\U0001F600", "a\U0001F600", "\u00e9"]
LIST_EDGE = [(), (1,), (3, 1, 2), (NAN, 1.0), ((1, 2), ()), ("a", "\U0001F600"), (0, -0.0)]
ANY_EDGE = ([None, True, False] + NUM_EDGE[:3] + [0.0, 1.0, NAN] + STR_EDGE[:3] + ["\U0001F600"]
            + LIST_EDGE[:4] + [{}, {"a": 1}, {"a": 1, "b": (NAN,)}, Pair(1, "x")])


def _fn(name, f, n=1):
    return Builtin(f, n, name)


POOLS = {
    "Int": INT_EDGE,
    "Num": NUM_EDGE,
    "Bool": [True, False],
    "Str": STR_EDGE,
    "List": LIST_EDGE,
    "Any": ANY_EDGE,
    "Fn": [_fn("x+1", lambda x: arith("+", x, 1)), _fn("x*2", lambda x: arith("*", x, 2)),
           _fn("x-3", lambda x: arith("-", x, 3)), _fn("const 7", lambda x: 7), _fn("id", lambda x: x)],
    "Fn2": [_fn("a+b", lambda a, b: arith("+", a, b), 2), _fn("a-b", lambda a, b: arith("-", a, b), 2),
            _fn("a*b", lambda a, b: arith("*", a, b), 2), _fn("pair", Pair, 2)],
    "Pred": [_fn("x>0", lambda x: cmp(x, 0) > 0), _fn("even", lambda x: isinstance(x, int) and x % 2 == 0),
             _fn("always", lambda x: True), _fn("never", lambda x: False)],
}


def law_cases(name, params):
    pools = []
    for p, t in params:
        need(t in POOLS, f"law {name}: unknown type {t!r} (use one of {', '.join(POOLS)})")
        pools.append(POOLS[t])
    total = 1
    for p in pools:
        total *= len(p)
    if total <= 600:
        import itertools
        return list(itertools.product(*pools))
    rng = random.Random(name)
    cases = [tuple(p[i % len(p)] for p in pools) for i in range(max(len(p) for p in pools))]
    cases += [tuple(rng.choice(p) for p in pools) for _ in range(400)]
    return cases


# ---------------------------------------------------------------- modules and the test runner

class Module:
    def __init__(self, path):
        self.path, self.env, self.tests, self.laws = path, {"__parent__": dict(BUILTINS)}, [], []
        self.whole = False  # true once every declaration of the file was read


MODULES = {}


def load(path):
    path = os.path.abspath(path)
    if path in MODULES:
        need(MODULES[path].whole, f"{path}: this file is used by a file it uses itself")
        return MODULES[path]
    # In the table while it is loaded: a host program's function called by a top-level `let` looks there.
    m = MODULES[path] = Module(path)
    try:
        _load(m, path)
        m.whole = True
    finally:
        # A file that could not be loaded is not kept (25 Dec 2026: the half of it that was loaded
        # passed as the whole when the file was asked for again, so its tests were not run and it was
        # reported as ok).
        if not m.whole:
            del MODULES[path]
    return m


def _load(m, path):
    with open(path, encoding="utf-8") as fh:
        decls = Parser(tokenize(fh.read(), path), path).program()
    for d in decls:
        if d[0] == "use":
            here = os.path.dirname(path)
            target = os.path.join(here, d[1] + ".lunna")
            if not os.path.exists(target):  # not a sibling: look in the other level folders beside this one
                up = os.path.dirname(here)
                found = sorted(os.path.join(up, lv, d[1] + ".lunna") for lv in os.listdir(up)
                               if os.path.exists(os.path.join(up, lv, d[1] + ".lunna")))
                if not found:  # a file outside this checkout: the bricks are in the level folders beside this runner
                    home = os.path.dirname(os.path.abspath(__file__))
                    found = sorted(os.path.join(home, lv, d[1] + ".lunna") for lv in os.listdir(home)
                                   if os.path.exists(os.path.join(home, lv, d[1] + ".lunna")))
                need(len(found) == 1, f"use {d[1]}: {'no such file' if not found else 'found in more than one level'}")
                target = found[0]
            dep = load(target)
            m.env.update({k: v for k, v in dep.env.items() if k != "__parent__"})
        elif d[0] == "let":
            STEPS[0] = 0  # its own budget: until 25 Dec 2026 it had what the run before it left over, and after a run that spent its budget every later file failed
            m.env[d[1]] = ev(d[2], m.env)
        elif d[0] == "test":
            m.tests.append(d)
        else:
            m.laws.append(d)
    return m


def lean_theorems(start):
    d = os.path.abspath(start)
    while d != os.path.dirname(d):
        cand = os.path.join(d, "proofs", "lean", "Uncode")
        if os.path.isdir(cand):
            names = set()
            for f in os.listdir(cand):
                if f.endswith(".lean"):
                    with open(os.path.join(cand, f), encoding="utf-8") as fh:
                        names.update(re.findall(r"^theorem\s+([^\s(:{\[]+)", fh.read(), re.M))
            return names
        d = os.path.dirname(d)
    return None


def run_file(path, theorems):
    m = load(path)
    fails, cases, cited = [], 0, 0
    for _, name, body, line in m.tests:
        STEPS[0] = 0
        try:
            r = ev(body, m.env)
            if r is not True:
                fails.append({"kind": "test", "name": name, "line": line, "message": f"got {told(r)}, expected true"})
        except (LunnaError, RecursionError) as err:
            fails.append({"kind": "test", "name": name, "line": line, "message": str(err)})
    for _, name, params, body, proof, line in m.laws:
        if proof is not None:
            if theorems is not None and proof not in theorems:
                fails.append({"kind": "law", "name": name, "line": line,
                              "message": f"cites Lean theorem {proof!r}, which does not exist"})
            else:
                cited += 1
        for case in law_cases(name, params):
            cases += 1
            STEPS[0] = 0
            env = {p: v for (p, _), v in zip(params, case)}
            env["__parent__"] = m.env
            try:
                r = ev(body, env)
                ok = r is True
                why = "" if ok else f"got {told(r)}"
            except (LunnaError, RecursionError) as err:
                ok, why = False, str(err)
            if not ok:
                fails.append({"kind": "law", "name": name, "line": line, "message": why,
                              "counterexample": {p: told(v) for (p, _), v in zip(params, case)}})
                break
    return {"file": os.path.relpath(path), "tests": len(m.tests), "laws": len(m.laws), "cases": cases,
            "cite_lean": cited, "failures": fails}


def describe(f):
    where = f"{f['kind']} {f['name']!r} (line {f['line']})" if f["kind"] != "error" else "error"
    cx = f.get("counterexample")
    if cx:
        return f"{where} fails for " + ", ".join(f"{k} = {v}" for k, v in cx.items()) + f": {f['message']}"
    return f"{where}: {f['message']}"


def take_flag(argv, flag, has_value=False):
    if flag not in argv:
        return None
    i = argv.index(flag)
    if has_value:
        if i + 1 >= len(argv):
            raise LunnaError(f"{flag} needs a value")
        value = argv[i + 1]
        del argv[i:i + 2]
        return value
    del argv[i]
    return True


def cmd_eval(argv, as_json):
    use = take_flag(argv, "--use", True)
    if len(argv) != 1:
        raise LunnaError("eval takes one expression in quotes")
    env = {"__parent__": dict(BUILTINS)}
    if use:
        env.update({k: v for k, v in load(use).env.items() if k != "__parent__"})
    out = {"ok": True}
    try:
        parser = Parser(tokenize(argv[0], "<eval>"), "<eval>")
        tree = parser.expr()
        if parser.peek()[0] != "eof":
            raise LunnaError(f"unexpected {parser.peek()[1]!r} after the expression")
        STEPS[0] = 0
        v = ev(tree, env)
        out.update(steps=STEPS[0], value=told(v), type=type_name(v))
    except (LunnaError, RecursionError) as err:
        out = {"ok": False, "error": str(err)}
    if as_json:
        import json
        print(json.dumps(out, ensure_ascii=False))
    else:
        print(out["value"] if out["ok"] else "error: " + out["error"])
    return 0 if out["ok"] else 1


def main(argv):
    argv = list(argv)
    try:
        as_json = bool(take_flag(argv, "--json"))
        steps = take_flag(argv, "--max-steps", True)
        if steps is not None:
            LIMIT[0] = int(steps)
        if argv and argv[0] == "eval":
            return cmd_eval(argv[1:], as_json)
    except (LunnaError, ValueError) as err:
        print(f"usage error: {err}", file=sys.stderr)
        return 2
    if len(argv) < 2 or argv[0] != "test":
        print(__doc__)
        return 2
    files = []
    for p in argv[1:]:
        if os.path.isdir(p):
            for root, _, names in sorted(os.walk(p)):
                # A name starting with a dot is something a tool built, not a source: nolo writes
                # .<name>.build.lunna beside the file it compiles. Until 29 Nov 2026 such a file, caught
                # half written while the two ran at once, was tested as a source.
                files += [os.path.join(root, n) for n in sorted(names) if n.endswith(".lunna") and not n.startswith(".")]
        else:
            files.append(p)
    theorems = lean_theorems(files[0]) if files else None
    results = []
    for f in files:
        try:
            results.append(run_file(f, theorems))
        except (LunnaError, OSError, RecursionError, UnicodeDecodeError) as err:
            results.append({"file": os.path.relpath(f), "tests": 0, "laws": 0, "cases": 0, "cite_lean": 0,
                            "failures": [{"kind": "error", "name": "", "line": 0, "message": str(err)}]})
    totals = {k: sum(r[k] for r in results) for k in ("tests", "laws", "cases", "cite_lean")}
    totals["failures"] = sum(len(r["failures"]) for r in results)
    ok = totals["failures"] == 0
    if as_json:
        import json
        print(json.dumps({"ok": ok, "lean_names_checked": theorems is not None, "totals": totals, "files": results},
                         ensure_ascii=False, indent=1))
        return 0 if ok else 1
    for r in results:
        print(f"{'FAIL' if r['failures'] else 'ok  '} {r['file']}: {r['tests']} tests, {r['laws']} laws on "
              f"{r['cases']} cases, {r['cite_lean']} cite a Lean proof")
        for f in r["failures"]:
            print("     " + describe(f))
    lean = "Lean theorem names checked" if theorems is not None else "no proofs/lean folder found: citations not checked"
    print(f"\n{len(files)} files, {totals['tests']} tests, {totals['laws']} laws on {totals['cases']} cases, "
          f"{totals['cite_lean']} laws cite a Lean proof ({lean}), {totals['failures']} failure(s)")
    return 0 if ok else 1


if __name__ == "__main__":
    # Text with a lone surrogate (from a JSON escape such as "\\ud800") is printed as that escape
    # rather than ending the run with an encoding error (29 Nov 2026).
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="backslashreplace")
    sys.setrecursionlimit(1_000_000)
    threading.stack_size(512 * 1024 * 1024)
    result = []
    t = threading.Thread(target=lambda: result.append(main(sys.argv[1:])))
    t.start()
    t.join()
    sys.exit(result[0] if result else 1)
