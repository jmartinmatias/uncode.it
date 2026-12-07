"""Compare the bricks of levels 0 to 2 that are plain functions with their Lean definitions.

One driver for many bricks. For each brick in TABLE below it makes random cases, runs the Lean
definitions the brick's theorems are about (proofs/lean/diff/PureDiff.lean, which imports them and
restates none) and the brick in Python, TypeScript, Go, Rust and lunna, and compares the answers.

A case is one line of words: the brick, the form (which of its functions), the arguments. Numbers
are small whole numbers. A function argument is a name from a fixed vocabulary that Lean and every
language's runner has (see PureDiff.lean): `add:3`, `mul:-2`, `even`, `lt:4`, `sub2`, `failon:2`...
Each language answers one line per case, in the same form.

Where each side runs:
  lean        proofs/lean/diff/PureDiff.lean, through Lean's interpreter
  python      here, the bricks loaded with implementations/python/bricks.py
  lunna       here, the .lunna bricks run by the lunna interpreter (implementations/lunna/lunna.py)
  typescript  scripts/pure_diff/pure_diff_ts.ts
  go          scripts/pure_diff/go (its own module)
  rust        implementations/rust/level-{0,1,2}/examples/pure_diff.rs, one per level crate

A brick's row in TABLE says: its name and level, the Lean definitions that are run, how a case is
made, the call in each language, and where the cases are held to the ground the Lean model and
the languages share. A form a language does not have is listed in `missing`; such a language
answers `-` and is left out of that case.

    python3 scripts/pure_diff.py [cases] [seed] [--only brick,brick] [--langs python,go]
    needs lean on PATH; node, go and cargo when present
"""
import importlib.util
import os
import random
import shutil
import subprocess
import sys
import time

from diff_common import lean_rows, rust_example

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(ROOT, "scripts", "pure_diff")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


_bricks = load("uncode_bricks_pd", os.path.join(ROOT, "implementations", "python", "bricks.py"))
lunna = load("lunna_pd", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))


def py(level, name):
    """The Python brick."""
    return _bricks.brick(level, name)


_LUNNA_ENV = {}


def lu(level, file, name):
    """The lunna function `name` of implementations/lunna/level-<level>/<file>.lunna, callable from here."""
    key = (level, file)
    if key not in _LUNNA_ENV:
        _LUNNA_ENV[key] = lunna.load(os.path.join(ROOT, "implementations", "lunna", "level-%d" % level, file + ".lunna")).env
    f = lunna.lookup(_LUNNA_ENV[key], name, 0)
    g = lambda *args: lunna.call(f, list(args))
    g.f = f  # the lunna function value itself, to hand to another lunna function
    return g


def lcall(f, *args):
    """Call a lunna function value (what a lunna brick gave back)."""
    return lunna.call(f, list(args))


# ---------------------------------------------------------------- the vocabulary of functions

class Failed(Exception):
    """What a function of the vocabulary raises when it fails; its text is the error."""


def unary(s):
    name, _, k = s.partition(":")
    k = int(k) if k else 0
    return {"id": lambda x: x, "neg": lambda x: -x, "add": lambda x: x + k, "mul": lambda x: x * k,
            "const": lambda x: k}[name]


def test(s):
    name, _, k = s.partition(":")
    k = int(k) if k else 0
    return {"even": lambda x: x % 2 == 0, "lt": lambda x: x < k, "gt": lambda x: x > k, "eq": lambda x: x == k,
            "always": lambda x: True, "never": lambda x: False}[name]


def binary(s):
    return {"add2": lambda a, b: a + b, "sub2": lambda a, b: a - b, "mul2": lambda a, b: a * b,
            "fst2": lambda a, b: a, "snd2": lambda a, b: b}[s]


def failing(s, error=Failed):
    name, _, rest = s.partition(":")
    if name == "ok":
        return unary(rest)

    def failon(x):
        if x == int(rest):
            raise error("e" + rest)
        return x

    def fail(x):
        raise error("e" + rest)
    return {"failon": failon, "fail": fail}[name]


def lf(f, arity=1):
    """A Python function as a lunna function value."""
    return lunna.Builtin(f, arity, "fn")


def l_unary(s):
    return lf(unary(s))


def l_test(s):
    return lf(test(s))


def l_binary(s):
    return lf(binary(s), 2)


def l_failing(s):
    return lf(failing(s, lunna.LunnaError))


# ---------------------------------------------------------------- making cases

def num(rng):
    return rng.choice([0, 1, -1, 2, 3]) if rng.random() < .4 else rng.randint(-9, 9)


def r_unary(rng):
    return rng.choice(["id", "neg", "add:%d", "add:%d", "mul:%d", "mul:%d", "const:%d"]).replace("%d", str(rng.randint(-4, 4)))


def r_test(rng):
    return rng.choice(["even", "even", "lt:%d", "gt:%d", "eq:%d", "always", "never"]).replace("%d", str(rng.randint(-4, 4)))


def r_binary(rng):
    return rng.choice(["add2", "sub2", "sub2", "mul2", "fst2", "snd2"])


def r_bool(rng):
    return rng.choice(["true", "false"])


def r_list(rng, item=num, low=0, high=6):
    xs = [item(rng) for _ in range(rng.randint(low, high))]
    return [len(xs)] + xs


def take_list(words):
    """A list at the head of the words (its length, then its elements) and what is left."""
    n = int(words[0])
    return words[1:1 + n], words[1 + n:]


def r_value(rng, depth, kinds):
    """A value, head first (see PureDiff.lean). kinds: the leaf and node kinds a case may hold."""
    k = rng.choice(kinds if depth > 0 else [x for x in kinds if x not in "PLO"])
    if k == "i":
        return ["i%d" % num(rng)]
    if k == "s":
        return ["s" + rng.choice(["", "a", "b", "ab", "number", "nothing"])]
    if k in "LO":
        n = rng.randint(0, 3)
        if k == "L":
            return ["L%d" % n] + [w for _ in range(n) for w in r_value(rng, depth - 1, kinds)]
        keys = sorted(rng.sample(["a", "b", "c", "d"], n))
        return ["O%d" % n] + [w for key in keys for w in [key] + r_value(rng, depth - 1, kinds)]
    if k == "P":
        return ["P"] + r_value(rng, depth - 1, kinds) + r_value(rng, depth - 1, kinds)
    return [{"n": "nan", "f": "fn"}.get(k, k)]


def read_value(words, make):
    """The value at the head of the words, built with `make`, and what is left."""
    w, rest = words[0], words[1:]
    if w in ("N", "nan", "fn", "T", "F"):
        return make[w](), rest
    if w == "P":
        a, rest = read_value(rest, make)
        b, rest = read_value(rest, make)
        return make["P"](a, b), rest
    if w[0] == "i":
        return int(w[1:]), rest
    if w[0] == "s":
        return w[1:], rest
    items = []
    for _ in range(int(w[1:])):
        if w[0] == "O":
            key, rest = rest[0], rest[1:]
        v, rest = read_value(rest, make)
        items.append((key, v) if w[0] == "O" else v)
    return make[w[0]](items), rest


PY_VALUE = {"N": lambda: None, "nan": lambda: float("nan"), "fn": lambda: (lambda x: x), "T": lambda: True, "F": lambda: False,
            "P": lambda a, b: py(0, "pair").pair(a, b), "L": list, "O": dict}
LU_VALUE = {"N": lambda: None, "nan": lambda: float("nan"), "fn": lambda: lf(lambda x: x), "T": lambda: True, "F": lambda: False,
            "P": lunna.Pair, "L": tuple, "O": dict}


def r_two_values(rng, kinds):
    """Two values: the same one twice, one with a small change, or two made apart."""
    a = r_value(rng, 3, kinds)
    r = rng.random()
    if r < .35:
        return a + a
    if r < .7:
        b = list(a)
        i = rng.randrange(len(b))
        if b[i][0] == "i":
            b[i] = "i%d" % (int(b[i][1:]) + 1)
        elif b[i] in ("T", "F"):
            b[i] = "F" if b[i] == "T" else "T"
        elif b[i] == "nan":
            b[i] = "i0"
        elif b[i] == "N":
            b[i] = "F"
        elif b[i] == "L0":
            b[i] = "O0"
        return a + b
    return a + r_value(rng, 3, kinds)


def r_num_or_nan(rng):
    return "nan" if rng.random() < .25 else num(rng)


# ---------------------------------------------------------------- answers

def show(v):
    if v is None:
        return "none"
    if v is True or v is False:
        return "true" if v else "false"
    if isinstance(v, (list, tuple)):
        return "[" + " ".join(show(x) for x in v) + "]"
    if isinstance(v, float) and v == int(v):
        return str(int(v))
    return str(v)


def _none_on(error, thunk):
    """The answer, or None when the brick refused with this kind of error."""
    try:
        return thunk()
    except error:
        return None


def to_num(w):
    return float("nan") if w == "nan" else int(w)


def to_opt(w):
    return None if w == "none" else int(w)


TABLE = []


def brick(name, level, lean, gen, python, lunna, typescript, go, rust, missing=None, apart=None):
    """One row. gen(rng): the words of a case after the brick's name, the form first.
    python(form, words) and lunna(form, words): the answer. typescript, go, rust: the call, as
    written in that language's runner under the same brick and form.
    missing: {language: [forms it does not have]}.
    apart: {language: test(form, words)}, true for the cases where that language differs from the
    Lean model by design or by a finding that is written beside it; the language is left out of
    those cases and compared on all the others."""
    TABLE.append({"name": name, "level": level, "lean": lean, "gen": gen, "python": python, "lunna": lunna,
                  "typescript": typescript, "go": go, "rust": rust, "missing": missing or {}, "apart": apart or {}})


def pick(rng, forms):
    """One of the forms of a brick: {form: how its arguments are made}."""
    form = rng.choice(sorted(forms))
    return [form] + list(forms[form](rng))


def by_form(forms):
    return lambda form, w: forms[form](w)


# ================================================================ level 0

brick("identity", 0, ["L0.identity"],
      lambda rng: ["identity", num(rng)],
      lambda form, w: py(0, "identity").identity(int(w[0])),
      lambda form, w: lu(0, "identity", "identity")(int(w[0])),
      "identity(x)", "identity.Identity(x)", "identity::identity(x)")

brick("compose", 0, ["L0.compose", "L0.composeRight", "L0.composeAll"],
      lambda rng: pick(rng, {"compose": lambda r: [r_unary(r), r_unary(r), num(r)],
                             "right": lambda r: [r_unary(r), r_unary(r), num(r)],
                             "all": lambda r: r_list(r, r_unary, 0, 4) + [num(r)]}),
      by_form({"compose": lambda w: py(0, "compose").compose(unary(w[0]), unary(w[1]))(int(w[2])),
               "right": lambda w: py(0, "compose").compose_right(unary(w[0]), unary(w[1]))(int(w[2])),
               "all": lambda w: py(0, "compose").compose_all(*[unary(f) for f in take_list(w)[0]])(int(w[-1]))}),
      by_form({"compose": lambda w: lcall(lu(0, "compose", "compose")(l_unary(w[0]), l_unary(w[1])), int(w[2])),
               "right": lambda w: lcall(lu(0, "compose", "compose_right")(l_unary(w[0]), l_unary(w[1])), int(w[2])),
               "all": lambda w: lcall(lu(0, "compose", "compose_all")(tuple(l_unary(f) for f in take_list(w)[0])), int(w[-1]))}),
      "compose(f, g)(x), composeRight(f, g)(x), composeAll(...fns)(x)",
      "compose.Compose(f, g)(x), compose.ComposeRight(f, g)(x), compose.ComposeAll(fns...)(x)",
      "compose::compose(f, g)(x), compose::compose_right(f, g)(x), compose::compose_all(fns)(x)")

brick("constant", 0, ["L0.constant"],
      lambda rng: ["constant", num(rng), num(rng)],
      lambda form, w: py(0, "constant").constant(int(w[0]))(int(w[1])),
      lambda form, w: lcall(lu(0, "constant", "constant")(int(w[0])), int(w[1])),
      "constant(c)(x)", "constant.Constant(c)(x)", "constant::constant(c)(x)")

brick("converge", 0, ["L0.converge"],
      lambda rng: ["converge", r_binary(rng), r_unary(rng), r_unary(rng), num(rng)],
      lambda form, w: py(0, "converge").converge(binary(w[0]), unary(w[1]), unary(w[2]))(int(w[3])),
      lambda form, w: lcall(lu(0, "converge", "converge")(l_binary(w[0]), l_unary(w[1]), l_unary(w[2])), int(w[3])),
      "converge(combine, f, g)(x)", "converge.Converge(combine, f, g)(x)", "converge::converge(combine, f, g)(x)")

brick("apply", 0, ["L0.apply", "L0.applyTo", "L0.applyLater"],
      lambda rng: pick(rng, {"apply": lambda r: [r_unary(r), num(r)], "to": lambda r: [num(r), r_unary(r)],
                             "later": lambda r: [r_unary(r), num(r)]}),
      by_form({"apply": lambda w: py(0, "apply").apply(unary(w[0]), int(w[1])),
               "to": lambda w: py(0, "apply").apply_to(int(w[0]))(unary(w[1])),
               "later": lambda w: py(0, "apply").apply_later(unary(w[0]), int(w[1]))()}),
      by_form({"apply": lambda w: lu(0, "apply", "apply")(l_unary(w[0]), int(w[1])),
               "to": lambda w: lcall(lu(0, "apply", "apply_to")(int(w[0])), l_unary(w[1])),
               "later": lambda w: lcall(lu(0, "apply", "apply_later")(l_unary(w[0]), int(w[1])))}),
      "apply(f, x), applyTo(x)(f), applyLater(f, x)()",
      "apply.Apply(f, x), apply.ApplyTo(x)(f), apply.ApplyLater(f, x)()",
      "apply::apply(f, x), apply::apply_to(x)(f), apply::apply_later(f, x)()")

brick("flip", 0, ["L0.flip"],
      lambda rng: ["flip", r_binary(rng), num(rng), num(rng)],
      lambda form, w: py(0, "flip").flip(binary(w[0]))(int(w[1]), int(w[2])),
      lambda form, w: lcall(lu(0, "flip", "flip")(l_binary(w[0])), int(w[1]), int(w[2])),
      "flip(f)(a, b)", "flip.Flip(f)(a, b)", "flip::flip(f)(a, b)")

# Lean's curry takes a function of one pair; the languages take a function of two arguments. The
# driver hands Lean `fun p => f p.1 p.2`, which is the same function.
brick("curry", 0, ["L0.curry"],
      lambda rng: ["curry", r_binary(rng), num(rng), num(rng)],
      lambda form, w: py(0, "curry").curry(binary(w[0]))(int(w[1]))(int(w[2])),
      lambda form, w: lcall(lcall(lu(0, "curry", "curry")(l_binary(w[0])), int(w[1])), int(w[2])),
      "curry(f)(a)(b)", "curry.Curry2(f)(a)(b)", "curry::curry(f)(a)(b)")

brick("partial", 0, ["L0.partial"],
      lambda rng: ["partial", r_binary(rng), num(rng), num(rng)],
      lambda form, w: py(0, "partial").partial(binary(w[0]), int(w[1]))(int(w[2])),
      lambda form, w: lcall(lu(0, "partial", "partial")(l_binary(w[0]), int(w[1])), int(w[2])),
      "partial(f, a)(b)", "partial.Partial2(f, a)(b)", "partial::partial(f, a)(b)")

brick("not", 0, ["Bool.not", "L0.notFn"],
      lambda rng: pick(rng, {"not": lambda r: [r_bool(r)], "fn": lambda r: [r_test(r), num(r)]}),
      by_form({"not": lambda w: py(0, "not").not_(w[0] == "true"),
               "fn": lambda w: py(0, "not").not_fn(test(w[0]))(int(w[1]))}),
      by_form({"not": lambda w: lu(0, "not", "not")(w[0] == "true"),
               "fn": lambda w: lcall(lu(0, "not", "not_fn")(l_test(w[0])), int(w[1]))}),
      "not(b), notFn(p)(x)", "not.Not(b), not.NotFn(p)(x)", "not::not(b), not::not_fn(p)(x)")

# and, or: the two-value form is run in Lean as andLazy / orLazy with a second argument that is
# ready. That the second is not run when the first decides is not compared here (Lean cannot see
# it); each language's own tests hold it. Python has no and_fn: its form `fn` is
# combine_predicates(p, q), which is andAll [p, q] (proved equal in Lean: andFn_is_andAll).
brick("and", 0, ["L0.andLazy", "L0.andFn", "L0.andAll"],
      lambda rng: pick(rng, {"and": lambda r: [r_bool(r), r_bool(r)], "fn": lambda r: [r_test(r), r_test(r), num(r)],
                             "all": lambda r: r_list(r, r_test, 0, 4) + [num(r)]}),
      by_form({"and": lambda w: py(0, "and").and_(w[0] == "true", w[1] == "true"),
               "fn": lambda w: py(0, "and").combine_predicates(test(w[0]), test(w[1]))(int(w[2])),
               "all": lambda w: py(0, "and").combine_predicates(*[test(p) for p in take_list(w)[0]])(int(w[-1]))}),
      by_form({"and": lambda w: lu(0, "and", "and")(w[0] == "true", w[1] == "true"),
               "fn": lambda w: lcall(lu(0, "and", "and_fn")(l_test(w[0]), l_test(w[1])), int(w[2])),
               "all": lambda w: lcall(lu(0, "and", "and_all")(tuple(l_test(p) for p in take_list(w)[0])), int(w[-1]))}),
      "and(a, b), andFn(p, q)(x), andAll(...ps)(x)", "and.And(a, b), and.AndFn(p, q)(x), and.AndAll(ps...)(x)",
      "and::and(a, b), and::and_fn(p, q)(&x), and::and_all(ps)(&x)")

brick("or", 0, ["L0.orLazy", "L0.orFn", "L0.orAll"],
      lambda rng: pick(rng, {"or": lambda r: [r_bool(r), r_bool(r)], "fn": lambda r: [r_test(r), r_test(r), num(r)],
                             "all": lambda r: r_list(r, r_test, 0, 4) + [num(r)]}),
      by_form({"or": lambda w: py(0, "or").or_(w[0] == "true", w[1] == "true"),
               "fn": lambda w: py(0, "or").or_fn(test(w[0]), test(w[1]))(int(w[2])),
               "all": lambda w: py(0, "or").or_all(*[test(p) for p in take_list(w)[0]])(int(w[-1]))}),
      by_form({"or": lambda w: lu(0, "or", "or")(w[0] == "true", w[1] == "true"),
               "fn": lambda w: lcall(lu(0, "or", "or_fn")(l_test(w[0]), l_test(w[1])), int(w[2])),
               "all": lambda w: lcall(lu(0, "or", "or_all")(tuple(l_test(p) for p in take_list(w)[0])), int(w[-1]))}),
      "or(a, b), orFn(p, q)(x), orAll(...ps)(x)", "or.Or(a, b), or.OrFn(p, q)(x), or.OrAll(ps...)(x)",
      "or::or(a, b), or::or_fn(p, q)(&x), or::or_all(ps)(&x)")

brick("pair", 0, ["L0.pair", "L0.mapPair"],
      lambda rng: pick(rng, {"pair": lambda r: [num(r), num(r)], "map": lambda r: [r_unary(r), r_unary(r), num(r), num(r)]}),
      by_form({"pair": lambda w: (lambda m, p: [m.first(p), m.second(p)])(py(0, "pair"), py(0, "pair").pair(int(w[0]), int(w[1]))),
               "map": lambda w: (lambda m, p: [m.first(p), m.second(p)])(
                   py(0, "pair"), py(0, "pair").map_pair(unary(w[0]), unary(w[1]), py(0, "pair").pair(int(w[2]), int(w[3]))))}),
      by_form({"pair": lambda w: (lambda p: [p.a, p.b])(lunna.Pair(int(w[0]), int(w[1]))),
               "map": lambda w: (lambda p: [p.a, p.b])(
                   lu(0, "pair", "map_pair")(l_unary(w[0]), l_unary(w[1]), lunna.Pair(int(w[2]), int(w[3]))))}),
      "first and second of pair(a, b), of mapPair(f, g, pair(a, b))",
      "pair.First and pair.Second of pair.NewPair(a, b), of pair.MapPair(f, g, p)",
      "pair::first and pair::second of pair::pair(a, b), of pair::map_pair(f, g, p)")

# nothing: Lean's model is Option. Each language's own nothing stands for `none`: None in Python,
# the symbol `nothing` in TypeScript, nothing.Nothing in Go, None of an Option in Rust, nothing in lunna.
brick("nothing", 0, ["L0.isNothing", "L0.withDefault"],
      lambda rng: pick(rng, {"is": lambda r: [r.choice(["none", "none", 0, num(r)])],
                             "default": lambda r: [r.choice(["none", "none", 0, num(r)]), num(r)]}),
      by_form({"is": lambda w: py(0, "nothing").is_nothing(to_opt(w[0])),
               "default": lambda w: py(0, "nothing").with_default(to_opt(w[0]), int(w[1]))}),
      by_form({"is": lambda w: lu(0, "nothing", "is_nothing")(to_opt(w[0])),
               "default": lambda w: lu(0, "nothing", "with_default")(to_opt(w[0]), int(w[1]))}),
      "isNothing(v), withDefault(v, d)", "nothing.IsNothing(v), nothing.WithDefault(v, d)",
      "nothing::is_nothing(&v), nothing::with_default(v, d)")

# noop: the answer is `unit` when the call gives back what the language gives for "no value"
# (None, undefined, no result in Go, () in Rust, nothing in lunna), the number it was given otherwise.
brick("noop", 0, ["L0.noop"],
      lambda rng: ["noop", num(rng)],
      lambda form, w: (lambda r: "unit" if r is None else r)(py(0, "noop").noop(int(w[0]))),
      lambda form, w: (lambda r: "unit" if r is None else r)(lu(0, "noop", "noop")(int(w[0]))),
      "noop(x)", "noop.Noop(x)", "noop::noop(x)")

# clone: on a list of numbers the copy equals the original. That the copy shares no memory is not
# in the Lean model; the runners of Python, TypeScript and Go change the original after the copy is
# made and answer with the copy, so a clone that hands back the same list is seen.
brick("clone", 0, ["L0.clone"],
      lambda rng: ["clone"] + r_list(rng),
      lambda form, w: (lambda xs: (lambda c: (xs.append(99), c)[1])(py(0, "clone").clone(xs)))([int(x) for x in take_list(w)[0]]),
      lambda form, w: lu(0, "clone", "clone")(tuple(int(x) for x in take_list(w)[0])),
      "clone(xs), then xs.push(99)", "clone.Clone(xs), then xs[0] changed", "clone::clone(&xs)")

# is-type: the Lean model has whole numbers only and an object without fields. Cases: every one of
# the eight kinds, nested up to 3 deep.
brick("is-type", 0, ["L0.isType", "L0.isNumber", "L0.isNothingType"],
      lambda rng: [rng.choice(["type", "type", "number", "nothing"])] + r_value(rng, 3, "NisTFfPLO"),
      by_form({"type": lambda w: py(0, "is_type").is_type(read_value(w, PY_VALUE)[0]),
               "number": lambda w: py(0, "is_type").is_number(read_value(w, PY_VALUE)[0]),
               "nothing": lambda w: py(0, "is_type").is_nothing_type(read_value(w, PY_VALUE)[0])}),
      by_form({"type": lambda w: lu(0, "is_type", "is_type")(read_value(w, LU_VALUE)[0]),
               "number": lambda w: lu(0, "is_type", "is_number")(read_value(w, LU_VALUE)[0]),
               "nothing": lambda w: lu(0, "is_type", "is_nothing_type")(read_value(w, LU_VALUE)[0])}),
      "isType(v), isNumber(v), isNothingType(v)", "istype.IsType(v), istype.IsNumber(v), istype.IsNothingType(v)",
      "is_type::is_type(&v), is_type::is_number(&v), is_type::is_nothing_type(&v)")

# equals: `equals` on two numbers, NaN among them (Lean: specEq), and `deep` on nested data
# (Lean: deepEq). Common ground: whole numbers and NaN (no -0, no fractions, no numbers past
# 2^53); no `undefined` (only TypeScript has it); object keys are written in rising order, which
# is the fixed key order the Lean model compares in; no pairs and no functions inside data.
brick("equals", 0, ["L0.specEq", "L0.deepEq"],
      lambda rng: pick(rng, {"equals": lambda r: (lambda a: [a, a if r.random() < .4 else r_num_or_nan(r)])(r_num_or_nan(r)),
                             "deep": lambda r: r_two_values(r, "NinsTFLO")}),
      by_form({"equals": lambda w: py(0, "equals").equals(to_num(w[0]), to_num(w[1])),
               "deep": lambda w: (lambda a: py(0, "equals").deep_equals(a[0], read_value(a[1], PY_VALUE)[0]))(read_value(w, PY_VALUE))}),
      by_form({"equals": lambda w: lu(0, "equals", "equals")(to_num(w[0]), to_num(w[1])),
               "deep": lambda w: (lambda a: lu(0, "equals", "deep_equals")(a[0], read_value(a[1], LU_VALUE)[0]))(read_value(w, LU_VALUE))}),
      "equals(a, b), deepEquals(a, b)", "equals.Equals(a, b), equals.DeepEquals(a, b)",
      "equals::equals(&a, &b) on f64, equals::deep_equals(&a, &b) on is_type::Value")

# compare: numbers with NaN among them (Lean: compare, which is compareNaNLast), compareBy with a
# key from the vocabulary, reverseCompare. Common ground: whole numbers and NaN.
brick("compare", 0, ["L0.compare", "L0.compareBy", "L0.reverseCompare"],
      lambda rng: pick(rng, {"compare": lambda r: [r_num_or_nan(r), r_num_or_nan(r)],
                             "by": lambda r: [r_unary(r), num(r), num(r)],
                             "reverse": lambda r: [r_num_or_nan(r), r_num_or_nan(r)]}),
      by_form({"compare": lambda w: py(0, "compare").compare(to_num(w[0]), to_num(w[1])),
               "by": lambda w: py(0, "compare").compare_by(unary(w[0]))(int(w[1]), int(w[2])),
               "reverse": lambda w: py(0, "compare").reverse_compare(py(0, "compare").compare)(to_num(w[0]), to_num(w[1]))}),
      by_form({"compare": lambda w: lunna.cmp(to_num(w[0]), to_num(w[1])),
               "by": lambda w: lcall(lu(0, "compare", "compare_by")(l_unary(w[0])), int(w[1]), int(w[2])),
               "reverse": lambda w: lcall(lu(0, "compare", "reverse_compare")(lunna.BUILTINS["compare"]), to_num(w[0]), to_num(w[1]))}),
      "compare(a, b), compareBy(key)(a, b), reverseCompare(compare)(a, b)",
      "compare.Compare(a, b), compare.CompareBy(key)(a, b), compare.ReverseCompare(compare.Compare)(a, b)",
      "compare::compare(&a, &b) on f64, compare::compare_by(key)(&a, &b), compare::reverse_compare(compare)(&a, &b)")


# ================================================================ level 1

def outcome(thunk):
    """`ok:<answer>` or, when a function of the vocabulary failed, `err:<its text>`."""
    try:
        return "ok:" + show(thunk())
    except (Failed, lunna.LunnaError) as err:
        return "err:" + str(err)


def show_data(v):
    """A record as `[key:value ...]`, keys rising; a list as `[a b]`; a number as it is."""
    if isinstance(v, dict):
        return "[" + " ".join("%s:%s" % (k, show_data(v[k])) for k in sorted(v)) + "]"
    if isinstance(v, (list, tuple)):
        return "[" + " ".join(show_data(x) for x in v) + "]"
    return show(v)


def r_failing(rng):
    return rng.choice(["ok:" + r_unary(rng), "ok:" + r_unary(rng), "failon:%d" % num(rng), "fail:%d" % rng.randint(0, 20)])


def r_pairs(rng, a, b, high=4):
    """A count, then that many pairs of words."""
    n = rng.randint(0, high)
    return [n] + [w for i in range(n) for w in (a(rng, i), b(rng, i))]


def take_pairs(words):
    n = int(words[0])
    return [(words[1 + 2 * i], words[2 + 2 * i]) for i in range(n)], words[1 + 2 * n:]


def r_record(rng, deep):
    """A record with keys among 0 to 5; its values numbers or, when deep, flat records too."""
    keys = sorted(rng.sample("012345", rng.randint(0, 4)))
    out = ["O%d" % len(keys)]
    for k in keys:
        out += [k] + (r_record(rng, False) if deep and rng.random() < .45 else ["i%d" % num(rng)])
    return out


def two_values(words, make):
    a, rest = read_value(words, make)
    return a, read_value(rest, make)[0]


def first_time():
    """A test that keeps notes: true the first time it sees a value."""
    seen = []

    def ask(x):
        new = x not in seen
        seen.append(x)
        return new
    return ask


def l_record(v):
    """A dict as a record of the lunna merge brick."""
    if isinstance(v, dict):
        return lu(1, "merge", "record")(tuple(lunna.Pair(k, l_record(x)) for k, x in v.items()))
    return v


def l_plain(v):
    """A record of the lunna merge brick as a dict."""
    if isinstance(v, dict) and "fields" in v:
        return {p.a: l_plain(p.b) for p in v["fields"]}
    return v


def py_handler(s):
    name, _, k = s.partition(":")

    def wrap(err, x):
        raise Failed("w" + str(err))
    return {"recover": lambda err, x: int(k), "len": lambda err, x: len(str(err)), "wrap": wrap}[name]


def lu_handler(s):
    name, _, k = s.partition(":")

    def wrap(err, x):
        raise lunna.LunnaError("w" + err)
    return lf({"recover": lambda err, x: int(k), "len": lambda err, x: len(err), "wrap": wrap}[name], 2)


JOINERS = {"sum": lambda xs: sum(xs), "count": lambda xs: len(xs), "last": lambda xs: xs[-1] if xs else 0}


def counted(f):
    """f, and a list that grows by one each time f is called."""
    calls = []

    def g(x):
        calls.append(x)
        return f(x)
    return g, calls


def py_memo(w):
    f, calls = counted(unary(w[0]))
    m = py(1, "memo").memo(f)
    return "%s %d" % (show([m(int(x)) for x in take_list(w[1:])[0]]), len(calls))


def lu_memo(w):
    cache, answers = (), []
    for x in take_list(w[1:])[0]:
        r = lu(1, "memo", "call")(l_unary(w[0]), cache, int(x))
        answers.append(r["answer"])
        cache = r["cache"]
    return "%s %d" % (show(answers), len(cache))


def py_tap(w):
    log = []
    r = py(1, "tap").tap(lambda v: (log.append("s%d" % v), 99)[1])(int(w[0]))
    return "%s %s" % (show(r), show(log))


brick("map", 1, ["List.map (the theorems map_* are about it)"],
      lambda rng: ["map", r_unary(rng)] + r_list(rng),
      lambda form, w: py(1, "map").map(unary(w[0]))([int(x) for x in take_list(w[1:])[0]]),
      lambda form, w: lcall(lu(1, "map", "mapper")(l_unary(w[0])), tuple(int(x) for x in take_list(w[1:])[0])),
      "map(f)(xs)", "mapfn.MapSimple(f)(xs)", "map::map(f)(&xs)")

# filter: `noting` is a test that keeps notes between calls (true the first time it sees a value),
# which is right only when the test is called once per element, in order (Lean: filterNoting).
brick("filter", 1, ["List.filter (the theorems filter_* are about it)", "L1.filterNoting"],
      lambda rng: pick(rng, {"filter": lambda r: [r_test(r)] + r_list(r),
                             "noting": lambda r: r_list(r, lambda q: q.randint(0, 3), 0, 7)}),
      by_form({"filter": lambda w: py(1, "filter").filter(test(w[0]))([int(x) for x in take_list(w[1:])[0]]),
               "noting": lambda w: py(1, "filter").filter(first_time())([int(x) for x in take_list(w)[0]])}),
      by_form({"filter": lambda w: lcall(lu(1, "filter", "keeper")(l_test(w[0])), tuple(int(x) for x in take_list(w[1:])[0])),
               "noting": lambda w: lu(1, "filter", "filter_noting")(lu(1, "filter", "first_time").f, (),
                                                                    tuple(int(x) for x in take_list(w)[0]))["kept"]}),
      "filter(p)(xs)", "filter.FilterSimple(p)(xs)", "filter::filter(p)(&xs); noting: filter::filter_noting(test, notes, &xs).0")

# reduce: `nostart` on an empty list is `none` in Lean (reduceNoInit). Each language refuses in its
# own way, and that is read as `none`: TypeError in Python and TypeScript, an error in Go, None in
# Rust, a failure in lunna.
brick("reduce", 1, ["List.foldl (the theorems reduce_* are about it)", "L1.reduceNoInit"],
      lambda rng: pick(rng, {"reduce": lambda r: [r_binary(r), num(r)] + r_list(r),
                             "nostart": lambda r: [r_binary(r)] + r_list(r, num, 0, 5)}),
      by_form({"reduce": lambda w: py(1, "reduce").reduce(binary(w[0]), int(w[1]))([int(x) for x in take_list(w[2:])[0]]),
               "nostart": lambda w: _none_on(TypeError, lambda: py(1, "reduce").reduce(binary(w[0]))([int(x) for x in take_list(w[1:])[0]]))}),
      by_form({"reduce": lambda w: lcall(lu(1, "reduce", "reducer")(l_binary(w[0]), int(w[1])), tuple(int(x) for x in take_list(w[2:])[0])),
               "nostart": lambda w: _none_on(lunna.LunnaError, lambda: lcall(lu(1, "reduce", "reducer_no_start")(l_binary(w[0])),
                                                                             tuple(int(x) for x in take_list(w[1:])[0])))}),
      "reduce(f, start)(xs), reduce(f)(xs)", "reduce.Reduce(f, start)(xs), reduce.ReduceNoInit(f)(xs)",
      "reduce::reduce(f, start)(&xs), reduce::reduce_no_start(f)(&xs)")

# pipe: `failing` is a pipe of steps that can fail (Lean: pipeE). A step of the vocabulary fails by
# raising or throwing in Python, TypeScript and lunna, by an error value in Go and Rust.
brick("pipe", 1, ["L1.pipe", "L1.pipeE"],
      lambda rng: pick(rng, {"pipe": lambda r: r_list(r, r_unary, 0, 4) + [num(r)],
                             "failing": lambda r: r_list(r, r_failing, 0, 4) + [num(r)]}),
      by_form({"pipe": lambda w: py(1, "pipe").pipe(*[unary(f) for f in take_list(w)[0]])(int(w[-1])),
               "failing": lambda w: outcome(lambda: py(1, "pipe").pipe(*[failing(f) for f in take_list(w)[0]])(int(w[-1])))}),
      by_form({"pipe": lambda w: lcall(lu(1, "pipe", "pipe")(tuple(l_unary(f) for f in take_list(w)[0])), int(w[-1])),
               "failing": lambda w: outcome(lambda: lcall(lu(1, "pipe", "pipe")(tuple(l_failing(f) for f in take_list(w)[0])), int(w[-1])))}),
      "pipe(...fns)(x)", "pipe.PipeTyped(fns...)(x), pipe.TryPipe(steps...)(x)",
      "pipe::pipe(steps)(x), pipe::try_pipe(steps)(x)")

brick("if-then", 1, ["L1.ifThen", "L1.ifThenOnly"],
      lambda rng: pick(rng, {"ifThen": lambda r: [r_test(r), r_unary(r), r_unary(r), num(r)],
                             "only": lambda r: [r_test(r), r_unary(r), num(r)]}),
      by_form({"ifThen": lambda w: py(1, "if-then").if_then(test(w[0]), unary(w[1]), unary(w[2]))(int(w[3])),
               "only": lambda w: py(1, "if-then").if_then(test(w[0]), unary(w[1]))(int(w[2]))}),
      by_form({"ifThen": lambda w: lcall(lu(1, "if_then", "if_then")(l_test(w[0]), l_unary(w[1]), l_unary(w[2])), int(w[3])),
               "only": lambda w: lcall(lu(1, "if_then", "if_then_only")(l_test(w[0]), l_unary(w[1])), int(w[2]))}),
      "ifThen(p, f, g)(x), ifThen(p, f)(x)", "ifthen.IfThen(p, f, g)(x), ifthen.IfThen(p, f)(x)",
      "if_then::if_then(p, f, g)(&x), if_then::if_then_only(p, f)(&x)")

# guard: conditions are a test of the vocabulary and a message m0, m1... No test fails by raising:
# what a guard does with a check that raises is not in the Lean model.
brick("guard", 1, ["L1.guard", "L1.guardErrors"],
      lambda rng: ["guard"] + r_pairs(rng, lambda r, i: r_test(r), lambda r, i: "m%d" % i) + [num(rng)],
      lambda form, w: (lambda r: "ok:" + show(r.value) if r.ok else "err:" + show(r.errors))(
          py(1, "guard").guard([py(1, "guard").GuardCondition(test(p), m) for p, m in take_pairs(w)[0]])(int(w[-1]))),
      lambda form, w: (lambda r: "ok:" + show(r["value"]) if r["ok"] else "err:" + show(r["errors"]))(
          lcall(lu(1, "guard", "guard")(tuple(lu(1, "guard", "cond")(l_test(p), m) for p, m in take_pairs(w)[0])), int(w[-1]))),
      "guard(conditions)(x)", "guard.GuardTyped(conditions)(x)", "guard::guard(&conditions, &x)")

brick("select", 1, ["L1.select"],
      lambda rng: ["select"] + r_pairs(rng, lambda r, i: r_test(r), lambda r, i: r_unary(r))
      + [rng.choice(["none", r_unary(rng)]), num(rng)],
      lambda form, w: (lambda cases, rest: py(1, "select").select(
          [py(1, "select").SelectCase(test(p), unary(f)) for p, f in cases],
          None if rest[0] == "none" else unary(rest[0]))(int(rest[1])))(*take_pairs(w)),
      lambda form, w: (lambda cases, rest: (lambda cs: lcall(
          lu(1, "select", "select")(cs) if rest[0] == "none" else lu(1, "select", "select_or")(cs, l_unary(rest[0])), int(rest[1])))(
              tuple(lu(1, "select", "when_then")(l_test(p), l_unary(f)) for p, f in cases)))(*take_pairs(w)),
      "select(cases)(x), select(cases, default)(x)", "selectpkg.Select(cases)(x), selectpkg.Select(cases, default)(x)",
      "select::select(cases)(&x), select::select_or(cases, default)(&x)")

brick("split", 1, ["L1.split", "L1.splitE"],
      lambda rng: pick(rng, {"split": lambda r: r_list(r, r_unary, 0, 4) + [num(r)],
                             "failing": lambda r: r_list(r, r_failing, 0, 4) + [num(r)]}),
      by_form({"split": lambda w: py(1, "split").split(*[unary(f) for f in take_list(w)[0]])(int(w[-1])),
               "failing": lambda w: outcome(lambda: py(1, "split").split(*[failing(f) for f in take_list(w)[0]])(int(w[-1])))}),
      by_form({"split": lambda w: lcall(lu(1, "split", "split")(tuple(l_unary(f) for f in take_list(w)[0])), int(w[-1])),
               "failing": lambda w: outcome(lambda: lcall(lu(1, "split", "split")(tuple(l_failing(f) for f in take_list(w)[0])), int(w[-1])))}),
      "split(...fns)(x)", "split.SplitAll(fns...)(x), split.SplitErr(fns...)(x)", "split::split(fns)(&x), split::try_split(fns)(&x)")

# merge: the Lean model is a record from keys to values (mergeFlat), a record two levels deep
# (mergeDeep: a value is a number or a flat record) and lists (append). Cases stay there: keys 0
# to 5, numbers, at most one record inside a record; no nothing, no list inside a record.
brick("merge", 1, ["L1.mergeFlat", "L1.mergeDeep", "List.append"],
      lambda rng: pick(rng, {"flat": lambda r: r_record(r, False) + r_record(r, False),
                             "deep": lambda r: r_record(r, True) + r_record(r, True),
                             "lists": lambda r: (lambda a, b: ["L%d" % a[0]] + ["i%d" % x for x in a[1:]] + ["L%d" % b[0]] + ["i%d" % x for x in b[1:]])(
                                 r_list(r, num, 0, 4), r_list(r, num, 0, 4))}),
      lambda form, w: show_data(py(1, "merge").merge(*two_values(w, PY_VALUE))),
      lambda form, w: show_data(l_plain(lu(1, "merge", "merge")(*[l_record(v) for v in two_values(w, LU_VALUE)]))),
      "merge(a, b)", "merge.Merge(a, b), merge.MergeArrays(a, b)", "merge::merge(&a, &b)")

# join: the joiner is `sum`, `count` or `last` (0 when there is none). Python and TypeScript hand
# the joiner the values as separate arguments, the others as one list: the same joiner either way.
brick("join", 1, ["L1.join"],
      lambda rng: ["join", rng.choice(sorted(JOINERS))] + r_list(rng, num, 0, 5),
      lambda form, w: py(1, "join").join(lambda *xs: JOINERS[w[0]](xs))([int(x) for x in take_list(w[1:])[0]]),
      lambda form, w: lcall(lu(1, "join", "join")(lf(JOINERS[w[0]])), tuple(int(x) for x in take_list(w[1:])[0])),
      "join(joiner)(values)", "join.JoinTyped(joiner)(values)", "join::join(joiner)(&values)")

# loop: iterate with a limit from 0 to 8. The answer: the state, whether the condition held, the steps.
# By design (specs/level-1/loop/SPEC.md: "A limit of zero or less takes no step. (Go, where 0 means
# "not set", uses the default.)") Go is left out of the cases with limit 0.
brick("loop", 1, ["L1.iterate"],
      lambda rng: ["iterate", r_unary(rng), r_test(rng), rng.randint(0, 8), num(rng)],
      lambda form, w: (lambda r: "%s %s %s" % (show(r["state"]), show(r["done"]), show(r["steps"])))(
          py(1, "loop").iterate_until_report(unary(w[0]), test(w[1]), int(w[2]))(int(w[3]))),
      lambda form, w: (lambda r: "%s %s %s" % (show(r["state"]), show(r["done"]), show(r["steps"])))(
          lcall(lu(1, "loop", "iterate_report")(l_unary(w[0]), l_test(w[1]), int(w[2])), int(w[3]))),
      "iterateUntilReport(step, done, limit)(x)", "loop.IterateUntilReport(step, done, limit)(x)",
      "r#loop::iterate_until_report(step, done, limit)(x)",
      apart={"go": lambda form, w: w[2] == "0"})

# fallback: one to four functions that can fail. Lean (fallbackFrom) is given each function's
# outcome for the input; the answer compared is the outcome, not the number of functions run.
brick("fallback", 1, ["L1.fallbackFrom"],
      lambda rng: ["fallback"] + r_list(rng, r_failing, 1, 4) + [num(rng)],
      lambda form, w: outcome(lambda: py(1, "fallback").fallback(*[failing(f) for f in take_list(w)[0]])(int(w[-1]))),
      lambda form, w: outcome(lambda: lcall(lu(1, "fallback", "fallback")(tuple(l_failing(f) for f in take_list(w)[0])), int(w[-1]))),
      "fallback(...fns)(x)", "fallback.Fallback(fns...)(x)", "fallback::fallback(fns)(&x)")

# try-catch: the handler is `recover:<k>`, `len` (the length of the error's text) or `wrap` (fails
# with `w` and the text). The handler is given the error; the input it also gets is not used.
brick("try-catch", 1, ["L1.tryCatch"],
      lambda rng: ["tryCatch", r_failing(rng), rng.choice(["recover:%d" % num(rng), "len", "wrap"]), num(rng)],
      lambda form, w: outcome(lambda: py(1, "try-catch").try_catch(failing(w[0]), py_handler(w[1]))(int(w[2]))),
      lambda form, w: outcome(lambda: lcall(lu(1, "try_catch", "try_catch")(l_failing(w[0]), lu_handler(w[1])), int(w[2]))),
      "tryCatch(f, handler)(x)", "trycatch.TryCatchErr(f, handler)(x)", "try_catch::try_catch_err(f, handler)(&x)")

# tap: the effect writes `s<x>` to a log and gives back 99, which must not come out. The answer:
# what tap gave back, then the log. lunna's tap is the Lean model itself: the value and the effect's log.
brick("tap", 1, ["L1.tap"],
      lambda rng: ["tap", num(rng)],
      lambda form, w: py_tap(w),
      lambda form, w: (lambda p: "%s %s" % (show(p.a), show(p.b)))(lu(1, "tap", "tap")(lf(lambda a: ("s%d" % a,)), int(w[0]))),
      "tap(effect)(x)", "tap.Tap(effect)(x)", "tap::tap(effect)(x)")

# memo: a function of the vocabulary called on 0 to 8 inputs between 0 and 3, through the memo.
# The answer: what each call gave, then how often the function itself ran (Lean: the size of the
# cache after folding memoCall over the inputs, from an empty cache). No size limit, no key function.
brick("memo", 1, ["L1.memoCall"],
      lambda rng: ["memo", r_unary(rng)] + r_list(rng, lambda r: r.randint(0, 3), 0, 8),
      lambda form, w: py_memo(w),
      lambda form, w: lu_memo(w),
      "memo(f) called on each input", "memo.Memo(f).Call on each input", "memo::Memo::new(f).call on each input")


# ================================================================ level 2

def r_res(rng):
    return "ok:%d" % num(rng) if rng.random() < .6 else "err:e%d" % rng.randint(0, 12)


def r_opt(rng):
    return "none" if rng.random() < .35 else num(rng)


def r_handler(rng):
    return rng.choice(["recover:%d" % num(rng), "len", "wrap"])


def py_res(w):
    kind, _, v = w.partition(":")
    return py(2, "result").ok(int(v)) if kind == "ok" else py(2, "result").err(v)


def show_py_res(r, shown=show):
    return "ok:" + shown(r.value) if py(2, "result").is_ok(r) else "err:" + str(r.error)


def py_res_of(thunk):
    """What a function of the vocabulary gave, as a Python result."""
    try:
        return py(2, "result").ok(thunk())
    except Failed as err:
        return py(2, "result").err(str(err))


def lu_res(w):
    kind, _, v = w.partition(":")
    return lu(2, "result", "ok")(int(v)) if kind == "ok" else lu(2, "result", "err")(v)


def show_lu_res(r):
    return "ok:" + show(r["value"]) if r["ok"] else "err:" + (show(r["error"]) if isinstance(r["error"], tuple) else str(r["error"]))


def lu_res_of(thunk):
    try:
        return lu(2, "result", "ok")(thunk())
    except Failed as err:
        return lu(2, "result", "err")(str(err))


def py_opt(w):
    return py(2, "option").nothing() if w == "none" else py(2, "option").some(int(w))


def show_py_opt(o):
    return show(py(2, "option").to_nullable(o))


def lu_opt(w):
    return lunna.lookup(lu(2, "option", "some") and _LUNNA_ENV[(2, "option")], "none", 0) if w == "none" else lu(2, "option", "some")(int(w))


def show_lu_opt(o):
    return show(o["value"]) if o["some"] else "none"


def ints_of(words):
    return [int(x) for x in words]


def two_lists(w):
    a, rest = take_list(w)
    return ints_of(a), ints_of(take_list(rest)[0])


# result: results of a number or an error text. mapErr puts `x` before the text; flatMap's function
# is one that can fail (its failure is the error of the result it gives); flatMapErr's is a handler
# of try-catch (recover:k, len, wrap); fold gives the length of the error's text or f of the value.
brick("result", 2, ["L2.Res.isOk", "L2.Res.map", "L2.Res.mapErr", "L2.Res.flatMap", "L2.Res.flatMapErr", "L2.Res.fold",
                    "L2.Res.unwrapOr", "L2.Res.all"],
      lambda rng: pick(rng, {"isOk": lambda r: [r_res(r)], "map": lambda r: [r_res(r), r_unary(r)], "mapErr": lambda r: [r_res(r)],
                             "flatMap": lambda r: [r_res(r), r_failing(r)], "flatMapErr": lambda r: [r_res(r), r_handler(r)],
                             "fold": lambda r: [r_res(r), r_unary(r)], "unwrapOr": lambda r: [r_res(r), num(r)],
                             "all": lambda r: r_list(r, r_res, 0, 4)}),
      by_form({"isOk": lambda w: py(2, "result").is_ok(py_res(w[0])),
               "map": lambda w: show_py_res(py(2, "result").map(py_res(w[0]), unary(w[1]))),
               "mapErr": lambda w: show_py_res(py(2, "result").map_err(py_res(w[0]), lambda e: "x" + e)),
               "flatMap": lambda w: show_py_res(py(2, "result").flat_map(py_res(w[0]), lambda a: py_res_of(lambda: failing(w[1])(a)))),
               "flatMapErr": lambda w: show_py_res(py(2, "result").flat_map_err(py_res(w[0]), lambda e: py_res_of(lambda: py_handler(w[1])(e, 0)))),
               "fold": lambda w: py(2, "result").fold(py_res(w[0]), len, unary(w[1])),
               "unwrapOr": lambda w: py(2, "result").unwrap_or(py_res(w[0]), int(w[1])),
               "all": lambda w: show_py_res(py(2, "result").all_ok([py_res(x) for x in take_list(w)[0]]))}),
      by_form({"isOk": lambda w: lu(2, "result", "is_ok")(lu_res(w[0])),
               "map": lambda w: show_lu_res(lu(2, "result", "rmap")(lu_res(w[0]), l_unary(w[1]))),
               "mapErr": lambda w: show_lu_res(lu(2, "result", "map_err")(lu_res(w[0]), lf(lambda e: "x" + e))),
               "flatMap": lambda w: show_lu_res(lu(2, "result", "flat_map")(lu_res(w[0]), lf(lambda a: lu_res_of(lambda: failing(w[1])(a))))),
               "flatMapErr": lambda w: show_lu_res(lu(2, "result", "or_else")(lu_res(w[0]), lf(lambda e: lu_res_of(lambda: py_handler(w[1])(e, 0))))),
               "fold": lambda w: lu(2, "result", "rfold")(lu_res(w[0]), lf(len), l_unary(w[1])),
               "unwrapOr": lambda w: lu(2, "result", "unwrap_or")(lu_res(w[0]), int(w[1])),
               "all": lambda w: show_lu_res(lu(2, "result", "all_ok")(tuple(lu_res(x) for x in take_list(w)[0])))}),
      "isOk, map, mapErr, flatMap, flatMapErr, fold, unwrapOr, all of the result brick",
      "result.IsOk, Map, MapErr, FlatMap, FlatMapErr, Fold, UnwrapOr, All",
      "result::is_ok, map, map_err, flat_map, flat_map_err, fold, unwrap_or, all")

# option: an option of a number. flatMap's function gives some(f x) when the test holds, none
# otherwise. `nullable` is from_nullable then is_some and to_nullable (in Go the value that may
# be null is a pointer). lunna answers with equals and with equals_by given the sameness of numbers.
brick("option", 2, ["Option.map", "Option.bind", "Option.filter", "Option.getD", "Option.elim", "L2.optEq", "L2.fromNullable",
                    "L2.toNullable"],
      lambda rng: pick(rng, {"map": lambda r: [r_opt(r), r_unary(r)], "flatMap": lambda r: [r_opt(r), r_test(r), r_unary(r)],
                             "filter": lambda r: [r_opt(r), r_test(r)], "unwrapOr": lambda r: [r_opt(r), num(r)],
                             "fold": lambda r: [r_opt(r), num(r), r_unary(r)],
                             "equals": lambda r: (lambda a: [a, a if r.random() < .4 else r_opt(r)])(r_opt(r)),
                             "nullable": lambda r: [r_opt(r)]}),
      by_form({"map": lambda w: show_py_opt(py(2, "option").map(py_opt(w[0]), unary(w[1]))),
               "flatMap": lambda w: show_py_opt(py(2, "option").flat_map(
                   py_opt(w[0]), lambda x: py(2, "option").some(unary(w[2])(x)) if test(w[1])(x) else py(2, "option").nothing())),
               "filter": lambda w: show_py_opt(py(2, "option").filter(py_opt(w[0]), test(w[1]))),
               "unwrapOr": lambda w: py(2, "option").unwrap_or(py_opt(w[0]), int(w[1])),
               "fold": lambda w: py(2, "option").fold(py_opt(w[0]), lambda: int(w[1]), unary(w[2])),
               "equals": lambda w: py(2, "option").equals(py_opt(w[0]), py_opt(w[1])),
               "nullable": lambda w: (lambda o: "%s %s" % (show(py(2, "option").is_some(o)), show(py(2, "option").to_nullable(o))))(
                   py(2, "option").from_nullable(to_opt(w[0])))}),
      by_form({"map": lambda w: show_lu_opt(lu(2, "option", "omap")(lu_opt(w[0]), l_unary(w[1]))),
               "flatMap": lambda w: show_lu_opt(lu(2, "option", "flat_map")(
                   lu_opt(w[0]), lf(lambda x: lu(2, "option", "some")(unary(w[2])(x)) if test(w[1])(x) else lu_opt("none")))),
               "filter": lambda w: show_lu_opt(lu(2, "option", "ofilter")(lu_opt(w[0]), l_test(w[1]))),
               "unwrapOr": lambda w: lu(2, "option", "unwrap_or")(lu_opt(w[0]), int(w[1])),
               "fold": lambda w: lu(2, "option", "ofold")(lu_opt(w[0]), int(w[1]), l_unary(w[2])),
               "equals": lambda w: (lambda a, b: a if a == b else "equals: %s, equals_by: %s" % (a, b))(
                   lu(2, "option", "equals")(lu_opt(w[0]), lu_opt(w[1])),
                   lu(2, "option", "equals_by")(lf(lambda a, b: a == b, 2), lu_opt(w[0]), lu_opt(w[1]))),
               "nullable": lambda w: (lambda o: "%s %s" % (show(lu(2, "option", "is_some")(o)), show(lu(2, "option", "to_nullable")(o))))(
                   lu(2, "option", "from_nullable")(to_opt(w[0])))}),
      "map, flatMap, filter, unwrapOr, fold, equals, fromNullable and toNullable of the option brick",
      "option.Map, FlatMap, Filter, UnwrapOr, Fold, Equals, FromNullable and ToNullable",
      "option::map, flat_map, filter, unwrap_or, fold, equals, from_nullable and to_nullable")

# list: the persistent list, made from and read back as a plain list of numbers. The lunna file
# gives the spec's names to lunna's own lists (lmap, lfilter, lfold, length beside append, reverse, list_eq).
brick("list", 2, ["List.append", "List.reverse", "List.map", "List.filter", "List.foldl", "List.length", "L2.listEq"],
      lambda rng: pick(rng, {"append": lambda r: r_list(r, num, 0, 4) + r_list(r, num, 0, 4), "reverse": lambda r: r_list(r),
                             "map": lambda r: [r_unary(r)] + r_list(r), "filter": lambda r: [r_test(r)] + r_list(r),
                             "fold": lambda r: [r_binary(r), num(r)] + r_list(r), "length": lambda r: r_list(r),
                             "equals": lambda r: (lambda a: a + (a if r.random() < .4 else r_list(r, num, 0, 4)))(r_list(r, num, 0, 4))}),
      by_form({"append": lambda w: (lambda m, ab: m.to_python(m.append(m.from_python(ab[0]), m.from_python(ab[1]))))(py(2, "list"), two_lists(w)),
               "reverse": lambda w: (lambda m: m.to_python(m.reverse(m.from_python(ints_of(take_list(w)[0])))))(py(2, "list")),
               "map": lambda w: (lambda m: m.to_python(m.map(m.from_python(ints_of(take_list(w[1:])[0])), unary(w[0]))))(py(2, "list")),
               "filter": lambda w: (lambda m: m.to_python(m.filter(m.from_python(ints_of(take_list(w[1:])[0])), test(w[0]))))(py(2, "list")),
               "fold": lambda w: (lambda m: m.fold(m.from_python(ints_of(take_list(w[2:])[0])), int(w[1]), binary(w[0])))(py(2, "list")),
               "length": lambda w: (lambda m: m.length(m.from_python(ints_of(take_list(w)[0]))))(py(2, "list")),
               "equals": lambda w: (lambda m, ab: m.equals(m.from_python(ab[0]), m.from_python(ab[1])))(py(2, "list"), two_lists(w))}),
      by_form({"append": lambda w: (lambda ab: lu(2, "list", "append")(tuple(ab[0]), tuple(ab[1])))(two_lists(w)),
               "reverse": lambda w: lu(2, "list", "reverse")(tuple(ints_of(take_list(w)[0]))),
               "map": lambda w: lu(2, "list", "lmap")(tuple(ints_of(take_list(w[1:])[0])), l_unary(w[0])),
               "filter": lambda w: lu(2, "list", "lfilter")(tuple(ints_of(take_list(w[1:])[0])), l_test(w[0])),
               "fold": lambda w: lu(2, "list", "lfold")(tuple(ints_of(take_list(w[2:])[0])), int(w[1]), l_binary(w[0])),
               "length": lambda w: lu(2, "list", "length")(tuple(ints_of(take_list(w)[0]))),
               "equals": lambda w: (lambda ab: lu(2, "list", "list_eq")(lf(lambda a, b: a == b, 2), tuple(ab[0]), tuple(ab[1])))(two_lists(w))}),
      "toArray of append, reverse, map, filter; fold, length, equals, on fromArray(xs)",
      "list.ToSlice of Append, Reverse, Map, Filter; Fold, Length, EqualsCmp, on list.FromSlice(xs)",
      "List::from_vec(xs) .append, .reverse, .map, .filter, .fold, .length, .equals_by")


def py_walk(w):
    xs, asks = take_list(w)
    m = py(2, "iterator")
    it, out = m.iterator(ints_of(xs)), []
    for a in asks:
        if a == "h":
            out.append(show(m.has_next(it)))
        elif a == "n":
            out.append(show(_none_on(m.IteratorExhausted, lambda: m.next_item(it))))
        elif a == "r":
            m.reset(it)
            out.append("r")
        else:
            out.append(show(m.to_list(it)))
    return " ".join(out)


def lu_walk(w):
    xs, asks = take_list(w)
    it, out = lu(2, "iterator", "iter")(tuple(ints_of(xs))), []
    for a in asks:
        if a == "h":
            out.append(show(lu(2, "iterator", "has_next")(it)))
        elif a == "n":
            r = lu(2, "iterator", "next")(it)
            out.append("none" if r is None else show(r["value"]))
            it = it if r is None else r["it"]
        elif a == "r":
            it = lu(2, "iterator", "reset")(it)
            out.append("r")
        else:
            out.append(show(lu(2, "iterator", "rest")(it)))
            it = lu(2, "iterator", "drain")(it)
    return " ".join(out)


# iterator: an iterator over 0 to 4 numbers is walked through 1 to 8 asks: `h` has it a next
# one, `n` the next one (`none` when there is none: the languages refuse there, each in its own
# way, and that is read as `none`), `r` back to the start (answer `r`), `d` everything that is left.
brick("iterator", 2, ["L2.Iter.hasNext", "L2.Iter.next", "L2.Iter.reset", "L2.Iter.drain"],
      lambda rng: ["walk"] + r_list(rng, num, 0, 4) + [rng.choice("hnnnrd") for _ in range(rng.randint(1, 8))],
      lambda form, w: py_walk(w),
      lambda form, w: lu_walk(w),
      "iterator(xs): hasNext(), next(), reset(), toArray(it)", "iterator.From(xs): HasNext(), Next(), Reset(), ToArray()",
      "Iter::new(xs): has_next(), next(), reset(), to_list()")


def py_pair_lens(which):
    i = 0 if which == "fst" else 1
    return py(2, "lens").lens(lambda s: s[i], lambda s, a: (a, s[1]) if i == 0 else (s[0], a))


def py_outer():
    return py(2, "lens").lens(lambda s: s[0], lambda s, a: (a, s[1]))


def lu_pair(a, b):
    return {"a": a, "b": b}


def lu_pair_lens(which):
    return lu(2, "lens", "first" if which == "fst" else "second")()


# lens: a lens to the first or the second of a pair of numbers, made with the brick's `lens` from
# a getter and a setter (get, set, modify); the same lens after the lens from ((a, b), c) to (a, b)
# (compGet, compSet); the lens to one place of a list (atGet, atSet), the place from 0 to two past
# the end. Outside the list the Lean model gets nothing and sets nothing.
# By design (specs/level-2/lens/SPEC.md: "Outside a list: Python refuses with an IndexError")
# Python is left out of the cases outside the list.
brick("lens", 2, ["L2.Lens.get", "L2.Lens.set", "L2.Lens.modify", "L2.Lens.comp", "L2.Lens.at"],
      lambda rng: pick(rng, {"get": lambda r: [r.choice(["fst", "snd"]), num(r), num(r)],
                             "set": lambda r: [r.choice(["fst", "snd"]), num(r), num(r), num(r)],
                             "modify": lambda r: [r.choice(["fst", "snd"]), r_unary(r), num(r), num(r)],
                             "compGet": lambda r: [r.choice(["fst", "snd"]), num(r), num(r), num(r)],
                             "compSet": lambda r: [r.choice(["fst", "snd"]), num(r), num(r), num(r), num(r)],
                             "atGet": lambda r: (lambda xs: [r.randint(0, xs[0] + 1)] + xs)(r_list(r, num, 0, 4)),
                             "atSet": lambda r: (lambda xs: [r.randint(0, xs[0] + 1), num(r)] + xs)(r_list(r, num, 0, 4))}),
      by_form({"get": lambda w: py(2, "lens").get(py_pair_lens(w[0]), (int(w[1]), int(w[2]))),
               "set": lambda w: py(2, "lens").set(py_pair_lens(w[0]), (int(w[2]), int(w[3])), int(w[1])),
               "modify": lambda w: py(2, "lens").modify(py_pair_lens(w[0]), (int(w[2]), int(w[3])), unary(w[1])),
               "compGet": lambda w: py(2, "lens").get(py(2, "lens").compose(py_outer(), py_pair_lens(w[0])), ((int(w[1]), int(w[2])), int(w[3]))),
               "compSet": lambda w: (lambda r: [r[0][0], r[0][1], r[1]])(py(2, "lens").set(
                   py(2, "lens").compose(py_outer(), py_pair_lens(w[0])), ((int(w[2]), int(w[3])), int(w[4])), int(w[1]))),
               "atGet": lambda w: py(2, "lens").get(py(2, "lens").index_lens(int(w[0])), ints_of(take_list(w[1:])[0])),
               "atSet": lambda w: py(2, "lens").set(py(2, "lens").index_lens(int(w[0])), ints_of(take_list(w[2:])[0]), int(w[1]))}),
      by_form({"get": lambda w: lu(2, "lens", "get")(lu_pair_lens(w[0]), lu_pair(int(w[1]), int(w[2]))),
               "set": lambda w: (lambda r: [r["a"], r["b"]])(lu(2, "lens", "set")(lu_pair_lens(w[0]), lu_pair(int(w[2]), int(w[3])), int(w[1]))),
               "modify": lambda w: (lambda r: [r["a"], r["b"]])(
                   lu(2, "lens", "modify")(lu_pair_lens(w[0]), lu_pair(int(w[2]), int(w[3])), l_unary(w[1]))),
               "compGet": lambda w: lu(2, "lens", "get")(lu(2, "lens", "compose")(lu_pair_lens("fst"), lu_pair_lens(w[0])),
                                                         lu_pair(lu_pair(int(w[1]), int(w[2])), int(w[3]))),
               "compSet": lambda w: (lambda r: [r["a"]["a"], r["a"]["b"], r["b"]])(lu(2, "lens", "set")(
                   lu(2, "lens", "compose")(lu_pair_lens("fst"), lu_pair_lens(w[0])), lu_pair(lu_pair(int(w[2]), int(w[3])), int(w[4])), int(w[1]))),
               "atGet": lambda w: lu(2, "lens", "get")(lu(2, "lens", "at")(int(w[0])), tuple(ints_of(take_list(w[1:])[0]))),
               "atSet": lambda w: lu(2, "lens", "set")(lu(2, "lens", "at")(int(w[0])), tuple(ints_of(take_list(w[2:])[0])), int(w[1]))}),
      "get, set, modify of lens(getter, setter); composeLens(outer, inner); index(i)",
      "lens.Get, Set, Modify of lens.NewLens(getter, setter); lens.Compose(outer, inner); lens.Index(i)",
      "Lens::new(get, set) .get, .set, .modify, .compose(&inner); lens::at(i)",
      apart={"python": lambda form, w: (form == "atGet" and int(w[0]) >= int(w[1])) or (form == "atSet" and int(w[0]) >= int(w[2]))})


def py_match(w):
    cases, rest = take_pairs(w)
    m = py(2, "matcher").match(int(rest[1]))
    for p, f in cases:
        m = m.case_value(int(p[2:]), unary(f)) if p.startswith("v:") else m.case_when(test(p), unary(f))
    return m.execute() if rest[0] == "none" else m.default(unary(rest[0]))


def lu_match(w):
    cases, rest = take_pairs(w)
    on = lu(2, "matcher", "on")
    cs = tuple(on(lu(2, "matcher", "value")(int(p[2:])) if p.startswith("v:") else lu(2, "matcher", "test_of")(l_test(p)), l_unary(f))
               for p, f in cases)
    r = lu(2, "matcher", "run")(cs, None if rest[0] == "none" else l_unary(rest[0]), int(rest[1]))
    return r["out"] if r["found"] else None


def r_pattern(rng):
    return "v:%d" % num(rng) if rng.random() < .5 else r_test(rng)


# matcher: 0 to 4 cases, each a pattern (`v:<k>` that very number, or a test) and what to give;
# then the default (`none` when there is none) and the number. Without a default and without a
# case that fits the Lean model gives nothing; the languages give None, throw, give an error or
# None, which is read as `none`.
brick("matcher", 2, ["L2.matchRun"],
      lambda rng: ["match"] + r_pairs(rng, lambda r, i: r_pattern(r), lambda r, i: r_unary(r)) + [rng.choice(["none", r_unary(rng)]), num(rng)],
      lambda form, w: py_match(w),
      lambda form, w: lu_match(w),
      "matcher().when(pattern, give)... .otherwise(default).build()(x)",
      "matcher.Matcher().When(pattern, give)... .Otherwise(default).Build()(x)",
      "Matcher::new().when(Pat, give)... .build()(&x) or .otherwise(default)(&x)")


def r_step(rng):
    return rng.choice(["m:" + r_unary(rng), "f:" + r_test(rng), "t"])


def py_steps(w, seen=None):
    steps, rest = take_list(w)
    t = py(2, "transformer").chainable(ints_of(take_list(rest)[0]))
    for s in steps:
        t = t.map(unary(s[2:])) if s[0] == "m" else t.filter(test(s[2:])) if s[0] == "f" else t.tap(seen.append)
    return t.to_list()


def py_tapped(w):
    seen = []
    return "%s %s" % (show(py_steps(w, seen)), show(seen))


def lu_steps(w):
    steps, rest = take_list(w)
    made = tuple(lu(2, "transformer", "step_map")(l_unary(s[2:])) if s[0] == "m" else
                 lu(2, "transformer", "step_filter")(l_test(s[2:])) if s[0] == "f" else lu(2, "transformer", "step_tap")() for s in steps)
    return made, tuple(ints_of(take_list(rest)[0]))


# transformer: 0 to 4 steps (`m:<f>` map, `f:<test>` filter, `t` look) over 0 to 5 numbers.
# `run` has no `t` and answers what comes out; `tapped` also answers what each `t` saw.
brick("transformer", 2, ["L2.tRun", "L2.tSeen"],
      lambda rng: pick(rng, {"run": lambda r: r_list(r, lambda q: q.choice(["m:" + r_unary(q), "f:" + r_test(q)]), 0, 4) + r_list(r, num, 0, 5),
                             "tapped": lambda r: r_list(r, r_step, 0, 4) + r_list(r, num, 0, 5)}),
      by_form({"run": py_steps, "tapped": py_tapped}),
      by_form({"run": lambda w: lu(2, "transformer", "run")(*lu_steps(w)),
               "tapped": lambda w: "%s %s" % (show(lu(2, "transformer", "run")(*lu_steps(w))), show(lu(2, "transformer", "seen")(*lu_steps(w))))}),
      "transformer().map(f).filter(p).tap(look).build()(xs)", "transformer.New().Map(f).Filter(p).Tap(look).Build()(xs)",
      "Transformer::new().map(f).filter(p).tap(look).run(&xs)")


def show_py_checked(r):
    if r.is_ok():
        return "ok:" + show(r.unwrap())
    e = r.unwrap_err()
    return "err:" + show(e if isinstance(e, list) else [e])


def py_rules(pairs):
    return [py(2, "validator").validator(test(p), m) for p, m in pairs]


def lu_rule(p, m):
    return lu(2, "validator", "rule")(l_test(p), lf(lambda x: m))


def lu_rules(pairs):
    return tuple(lu_rule(p, m) for p, m in pairs)


def both_fail(form, w):
    return form == "or" and not test(w[0])(int(w[4])) and not test(w[2])(int(w[4]))


# validator: rules are a test and a message m0, m1... `validate` stops at the first rule that
# fails; `all` runs every rule and collects every message; `or` of two rules; `map` of one rule.
# The answer: `ok:<value>` or `err:[messages]`. Python gives one message where one rule failed;
# it is shown as a list of one.
# By design (specs/level-2/validator/SPEC.md: Python's "`or` joins both sides' messages into one
# text") Python is left out of the cases where both sides of `or` fail.
brick("validator", 2, ["L2.validate", "L2.ofRule", "L2.validateAll", "L2.vOr", "L2.vMap"],
      lambda rng: pick(rng, {"validate": lambda r: r_pairs(r, lambda q, i: r_test(q), lambda q, i: "m%d" % i) + [num(r)],
                             "all": lambda r: r_pairs(r, lambda q, i: r_test(q), lambda q, i: "m%d" % i) + [num(r)],
                             "or": lambda r: [r_test(r), "m0", r_test(r), "m1", num(r)],
                             "map": lambda r: [r_test(r), "m0", r_unary(r), num(r)]}),
      by_form({"validate": lambda w: show_py_checked(py(2, "validator").validate(int(w[-1]), *py_rules(take_pairs(w)[0]))),
               "all": lambda w: show_py_checked(py(2, "validator").validate_all(int(w[-1]), *py_rules(take_pairs(w)[0]))),
               "or": lambda w: show_py_checked(py(2, "validator").or_validators(*py_rules([(w[0], w[1]), (w[2], w[3])]))(int(w[4]))),
               "map": lambda w: show_py_checked(py(2, "validator").map_validator(py_rules([(w[0], w[1])])[0], unary(w[2]))(int(w[3])))}),
      by_form({"validate": lambda w: show_lu_res(lcall(lu(2, "validator", "validate")(
                   tuple(lu(2, "validator", "of_rule")(r) for r in lu_rules(take_pairs(w)[0]))), int(w[-1]))),
               "all": lambda w: show_lu_res(lcall(lu(2, "validator", "validate_all")(lu_rules(take_pairs(w)[0])), int(w[-1]))),
               "or": lambda w: show_lu_res(lcall(lu(2, "validator", "v_or")(
                   lu(2, "validator", "of_rule")(lu_rule(w[0], w[1])), lu(2, "validator", "of_rule")(lu_rule(w[2], w[3]))), int(w[4]))),
               "map": lambda w: show_lu_res(lcall(lu(2, "validator", "v_map")(lu(2, "validator", "of_rule")(lu_rule(w[0], w[1])), l_unary(w[2])), int(w[3])))}),
      "validate(x, ...validators), validator(...rules)(x), or(v1, v2)(x), map(v, f)(x)",
      "validator.Validate(x, vs...), validator.New(rules...).Validate(x), v1.Or(v2).Validate(x), v.Map(f).Validate(x)",
      "validator::validate_first(&rules, x), validate_all(&rules, x), or(v1, v2)(x), map(v, f)(x)",
      apart={"python": both_fail})


def py_batch_run(w):
    calls = []

    def work(c):
        calls.append(c)
        if int(w[1]) in c:
            raise Failed("boom")
        return sum(c)
    r = outcome(lambda: py(2, "batch").batch_by_sync(ints_of(take_list(w[2:])[0]), int(w[0]), work))
    return "%d %s" % (len(calls), r)


def lu_batch_run(w):
    def work(c):
        return lu(2, "batch", "err")("boom") if int(w[1]) in c else lu(2, "batch", "ok")(sum(c))
    r = lu(2, "batch", "batch_run")(lf(work), lu(2, "batch", "chunk")(int(w[0]), tuple(ints_of(take_list(w[2:])[0]))))
    return "%d %s" % (len(r["called"]), show_lu_res(r["out"]))


# batch: `chunk` cuts 0 to 9 numbers into chunks of a size from 1 to 4. `run` then works on each
# chunk in order (its sum; the failure `boom` when the chunk holds the number `bad`) and stops at
# the first failure; the answer: how many chunks were worked on, then the sums or the failure.
# Common ground: the size is 1 or more (for size 0 the Lean model has no chunks; Python and
# TypeScript refuse, Go and Rust take 1). TypeScript's batchBy gives a promise, as the SPEC says;
# its runner waits for it before the next case.
brick("batch", 2, ["L2.chunk", "L2.batchRun"],
      lambda rng: pick(rng, {"chunk": lambda r: [r.randint(1, 4)] + r_list(r, num, 0, 9),
                             "run": lambda r: [r.randint(1, 4), num(r)] + r_list(r, num, 0, 9)}),
      by_form({"chunk": lambda w: py(2, "batch").batch(ints_of(take_list(w[1:])[0]), int(w[0])), "run": py_batch_run}),
      by_form({"chunk": lambda w: lu(2, "batch", "chunk")(int(w[0]), tuple(ints_of(take_list(w[1:])[0]))), "run": lu_batch_run}),
      "batch(xs, size), await batchBy(xs, size, work)", "batch.Batch(xs, size), batch.BatchBy(xs, size, work)",
      "batch::batch(&xs, size), batch::batch_by(&xs, size, work)")


# The bricks of levels 0 to 2 that this driver does not compare, and why.
NOT_COMPARED = {
    "timeout": "the model is an outcome on a timeline; the code takes its time from a real clock and timers",
    "race": "the model is a list of runs with finish times; the code races real promises, threads or goroutines",
    "debounce": "the model is a list of timed events; the code is driven by real timers",
    "throttle": "the model is a list of timed events; the code is driven by real timers",
    "defer": "the model is a delay, an outcome and cancel times; the code is driven by real timers",
    "retry": "not reached: the model is the outcome of each attempt, which the code could be given (the TypeScript "
             "brick is async; since 7 Dec 2026 its runner waits for an answer that is a promise)",
    "fetcher": "not reached: as retry",
    "circuit-breaker": "not reached: state kept between calls and a clock",
    "scheduler": "not reached: a clock and tasks that run later",
    "pool": "not reached: work that runs at the same time",
    "stream": "not reached: values over time",
    "emitter": "not reached: listeners and state kept between calls",
    "chain": "not reached: not in the list this driver was written for",
}

# ================================================================ running

LANGS = ["lean", "python", "typescript", "go", "rust", "lunna"]


def in_process(row, lang, cases):
    out = []
    for case in cases:
        words = [str(w) for w in case]
        lunna.STEPS[0] = 0
        try:
            out.append(show(row[lang](words[0], words[1:])))
        except Exception as err:  # an answer of its own kind, so that it shows as a difference
            out.append("raised %s: %s" % (type(err).__name__, err))
    return out


def piped(cmd, cwd, lines, what):
    out = subprocess.run(cmd, cwd=cwd, input="".join(l + "\n" for l in lines), capture_output=True, text=True, timeout=1800)
    rows = out.stdout.splitlines()
    if out.returncode != 0 or len(rows) != len(lines):
        sys.exit("%s did not answer every case:\n%s" % (what, (out.stdout[-600:] + out.stderr)[-2000:]))
    return rows


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    only = None
    if "--only" in sys.argv:
        only = sys.argv[sys.argv.index("--only") + 1].split(",")
        args.remove(sys.argv[sys.argv.index("--only") + 1])
        unknown = [b for b in only if b not in [r["name"] for r in TABLE]]
        if unknown:
            sys.exit("not in the table: " + ", ".join(unknown))
    want = LANGS
    if "--langs" in sys.argv:  # for looking into one language: lean is always run
        want = sys.argv[sys.argv.index("--langs") + 1].split(",")
        args.remove(sys.argv[sys.argv.index("--langs") + 1])
    n = int(args[0]) if args else 300
    seed = int(args[1]) if len(args) > 1 else 20261207
    rows = [r for r in TABLE if only is None or r["name"] in only]
    started = time.time()

    cases, lines, span = {}, [], {}
    for r in rows:
        rng = random.Random("%d %s" % (seed, r["name"]))  # a brick's cases do not depend on which others run
        cases[r["name"]] = [r["gen"](rng) for _ in range(n)]
        span[r["name"]] = (len(lines), len(lines) + n)
        lines += [" ".join([r["name"]] + [str(w) for w in c]) for c in cases[r["name"]]]

    answers = {"lean": lean_rows("PureDiff", lines)}
    for lang in [l for l in ("python", "lunna") if l in want]:
        answers[lang] = [a for r in rows for a in in_process(r, lang, cases[r["name"]])]
    if "typescript" in want and shutil.which("node"):
        answers["typescript"] = piped(["npx", "tsx", os.path.join(HERE, "pure_diff_ts.ts")], ROOT, lines, "the TypeScript runner")
    if "go" in want and shutil.which("go"):
        answers["go"] = piped(["go", "run", "."], os.path.join(HERE, "go"), lines, "the Go runner")
    if "rust" in want and shutil.which("cargo"):
        rust = [None] * len(lines)
        for level in sorted({r["level"] for r in rows}):
            at = [i for r in rows if r["level"] == level for i in range(*span[r["name"]])]
            got = rust_example("uncode-level%d" % level, "pure_diff", "".join(lines[i] + "\n" for i in at)).splitlines()
            if len(got) != len(at):
                sys.exit("the Rust runner of level %d did not answer every case" % level)
            for i, a in zip(at, got):
                rust[i] = a
        answers["rust"] = rust

    langs = [l for l in LANGS if l in answers]
    bad = 0
    for r in rows:
        lo, hi = span[r["name"]]
        differ = []
        for i in range(lo, hi):
            words = lines[i].split(" ")
            form = words[1]
            said = {l: answers[l][i] for l in langs if form not in r["missing"].get(l, [])
                    and not (l in r["apart"] and r["apart"][l](form, words[2:]))}
            if len(set(said.values())) > 1 or "-" in said.values():
                differ.append((i, said))
        print("%s: %d of %d cases agree in %s" % (r["name"], n - len(differ), n, ", ".join(langs)))
        for i, said in differ[:3]:
            print("   case: " + lines[i])
            for l in said:
                print("   %-10s %s" % (l, said[l]))
        bad += len(differ)
    print("%d bricks, %d cases each, %.0f seconds" % (len(rows), n, time.time() - started))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
