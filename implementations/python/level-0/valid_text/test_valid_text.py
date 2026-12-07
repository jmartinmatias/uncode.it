"""Tests for the `valid-text` Level-0 primitive: the scenarios of specs/level-0/valid-text/SCENARIOS.md
and the rules proved in proofs/lean/Uncode/Level0.lean (valid_text_*), on many generated texts."""

import importlib.util
import os
import random

_spec = importlib.util.spec_from_file_location(
    "valid_text_module",
    os.path.join(os.path.dirname(__file__), "__init__.py"),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

valid = _mod.valid
repaired = _mod.repaired
valid_value = _mod.valid_value
too_deep = _mod.too_deep
MAX_DEPTH = _mod.MAX_DEPTH

HI, LO = "\ud83d", "\ude00"  # the two halves of U+1F600
POOL = [0x41, 0x7A, 0, 0x7F, 0x80, 0x7FF, 0x800, 0xE9, 0x4E2D, 0xD7FF, 0xD800, 0xD83D, 0xDBFF, 0xDC00, 0xDE00, 0xDFFF,
        0xE000, 0xFFFD, 0xFFFF, 0x10000, 0x1F600, 0x10FFFF]


def texts(n=4000, seed=20261207):
    rng = random.Random(seed)
    return ["".join(chr(rng.choice(POOL)) for _ in range(rng.randint(0, 8))) for _ in range(n)]


def model_repaired(points):
    """The Lean definition vtRepaired, on a list of code points."""
    out, i = [], 0
    while i < len(points):
        c = points[i]
        if 0xD800 <= c <= 0xDBFF and i + 1 < len(points) and 0xDC00 <= points[i + 1] <= 0xDFFF:
            out.append(0x10000 + (c - 0xD800) * 0x400 + (points[i + 1] - 0xDC00))
            i += 2
        else:
            out.append(0xFFFD if 0xD800 <= c <= 0xDFFF else c)
            i += 1
    return out


# ---- S1: valid ----
def test_text_without_a_surrogate_is_valid():
    for t in ["", "a", "pay 😀", "\ufffd", "\ud7ff\ue000", "\U00010000\U0010ffff", "\x00"]:
        assert valid(t)


def test_text_with_a_surrogate_is_not_valid():
    for t in ["\ud800", "\udfff", "a\udc00b", HI, LO, LO + HI]:
        assert not valid(t)


def test_a_pair_held_as_two_code_points_is_not_valid_in_python():
    assert not valid(HI + LO) and valid("\U0001F600") and HI + LO != "\U0001F600"


# ---- S2: repaired ----
def test_a_lone_surrogate_is_read_as_fffd():
    assert repaired("a\ud800") == "a\ufffd" and repaired("\udc00") == "\ufffd"
    assert repaired("\ud800a\udc00") == "\ufffda\ufffd" and repaired(LO + HI) == "\ufffd\ufffd"


def test_a_pair_is_joined_into_its_character():
    assert repaired(HI + LO) == "\U0001F600" and repaired("\ud800\udc00") == "\U00010000"
    assert repaired("\udbff\udfff") == "\U0010ffff"
    assert repaired("\ud800" + HI + LO) == "\ufffd\U0001F600" and repaired(HI + LO + LO) == "\U0001F600\ufffd"


def test_valid_text_comes_back_as_it_is():
    for t in ["", "a", "pay 😀 \ufffd"]:
        assert repaired(t) is t


# ---- S3: the rules, on generated texts ----
def test_repaired_agrees_with_the_lean_definition():
    for t in texts():
        assert [ord(c) for c in repaired(t)] == model_repaired([ord(c) for c in t])


def test_repaired_is_valid():  # valid_text_repaired_is_valid
    assert all(valid(repaired(t)) for t in texts())


def test_valid_exactly_when_repair_changes_nothing():  # valid_text_valid_iff_unchanged, _repaired_of_valid
    for t in texts():
        assert valid(t) == (repaired(t) == t)


def test_repaired_twice_is_repaired_once():  # valid_text_repaired_twice
    for t in texts():
        assert repaired(repaired(t)) == repaired(t)


def test_repaired_is_never_longer():  # valid_text_repaired_not_longer
    assert all(len(repaired(t)) <= len(t) for t in texts())


def test_two_valid_texts_side_by_side_are_valid():  # valid_text_valid_append
    ts = texts(1500)
    for a, b in zip(ts, ts[1:]):
        assert valid(a + b) == (valid(a) and valid(b))


def test_repair_is_of_the_whole_text():  # valid_text_repair_is_not_piecewise
    assert repaired(HI + LO) != repaired(HI) + repaired(LO)


def test_two_texts_can_repair_alike():  # valid_text_repair_collides, valid_text_invalid_has_a_twin
    assert "\ud800" != "\udc00" and repaired("\ud800") == repaired("\udc00") == "\ufffd"
    for t in texts():
        if not valid(t):
            assert repaired(t) != t and repaired(repaired(t)) == repaired(t)


def test_valid_texts_with_the_same_bytes_are_the_same_text():  # valid_text_same_bytes_same_text
    seen = {}
    for t in texts():
        if valid(t):
            raw = repaired(t).encode("utf-8")
            assert seen.setdefault(raw, t) == t


# ---- S4: a value ----
def test_a_value_is_valid_when_every_text_in_it_is():
    assert valid_value(None) and valid_value(1.5) and valid_value(True) and valid_value("a") and valid_value([])
    assert valid_value({"k": ["a", ("b", {"c": "😀"})], "n": 1})
    assert not valid_value("\ud800") and not valid_value(["a", ["\ud800"]]) and not valid_value(("\udc00",))
    assert not valid_value({"k": {"x\ud800": 1}}) and not valid_value({"k": {"x": "\ud800"}})
    assert not valid_value({("\ud800",): 1})  # a key that is a tuple is looked into as well
    assert valid_value({1: "a", None: "b"}) and valid_value(lambda: "\ud800") and valid_value(b"\xff")


def test_a_value_that_holds_itself_is_too_deep():
    # until 7 Dec 2026 such a value was looked into once and was valid when its other items were;
    # it never ends, so hash cannot take it: now it is too deep, and so not valid
    loop = ["a"]
    loop.append(loop)
    assert too_deep(loop) and not valid_value(loop)
    d = {"a": 1}
    d["self"] = d
    assert too_deep(d) and not valid_value(d)
    key = {("k", ("k2",)): 1}
    assert not too_deep(key) and too_deep(key, 2) and not too_deep(key, 3)  # a key that is a tuple counts


def test_a_value_used_twice_is_valid_or_not_as_a_whole():
    shared = ["\ud800"]
    assert not valid_value([shared, shared]) and not valid_value({"a": shared, "b": shared})
    good = ["a"]
    assert valid_value([good, good])


def test_a_deep_value_is_looked_into_all_the_way():
    v = "\ud800"
    for _ in range(200):
        v = [v]
    assert not valid_value(v)


# ---- S7: how deep ----
def nested(depth, leaf="a", obj=False):
    v = leaf
    for _ in range(depth):
        v = {"k": v} if obj else [v]
    return v


def test_within_the_limit_the_check_is_exact():
    # valid_text_value_checked_exact_within
    for obj in (False, True):
        for depth in (0, 1, MAX_DEPTH - 1, MAX_DEPTH):
            assert not too_deep(nested(depth, obj=obj))
            assert valid_value(nested(depth, obj=obj)) and valid_value(nested(depth, 1, obj))
            assert not valid_value(nested(depth, "\ud800", obj))
    assert not valid_value(nested(MAX_DEPTH - 1, {"k\udfff": 1}))  # a key at the very bottom


def test_beyond_the_limit_the_value_is_refused():
    # valid_text_value_too_deep_refused, valid_text_value_checked_cannot_miss
    for obj in (False, True):
        for depth in (MAX_DEPTH + 1, MAX_DEPTH + 2, 1001, 100_000):
            for leaf in ("a", "\ud800", 1, None):
                assert too_deep(nested(depth, leaf, obj)) and not valid_value(nested(depth, leaf, obj))
    assert too_deep(nested(MAX_DEPTH, [])) and not too_deep(nested(MAX_DEPTH - 1, []))  # an empty list counts
    assert too_deep(["\ud800", nested(MAX_DEPTH + 1)]) and too_deep([nested(MAX_DEPTH + 1), "\ud800"])


def test_the_limit_can_be_given():
    assert not too_deep("a", 0) and too_deep([], 0) and not too_deep([[]], 2) and too_deep([[[]]], 2)
    assert not too_deep([1, [2, [3]], {"k": [4]}], 3) and too_deep([1, [2, [3]], {"k": [[4]]}], 3)


def test_a_value_that_is_wide_or_shared_does_not_take_long():
    # a list used twice at every level: 2 ** 60 paths to the bottom, and 61 lists
    v = ["a"]
    for _ in range(60):
        v = [v, v]
    assert not too_deep(v) and valid_value(v)
    v = ["\ud800"]
    for _ in range(60):
        v = [v, v]
    assert not valid_value(v)
    v = "a"
    for _ in range(MAX_DEPTH + 1):
        v = [v, v]
    assert too_deep(v) and not valid_value(v)
    # a list reached first near the top and then again deeper down is counted at its deepest
    shared = nested(MAX_DEPTH - 3)
    assert not too_deep([shared, [[shared]]]) and too_deep([shared, [[[[shared]]]]]) and too_deep([[[[[shared]]]], shared])
    assert valid_value(list(range(200_000))) and not valid_value(["a"] * 200_000 + ["\udc00"])


def from_deep(call, frames=None):
    """call() made from a call stack `frames` deep in all (default: 100 short of the interpreter's limit)."""
    import sys
    want = sys.getrecursionlimit() - 100 if frames is None else frames
    depth, f = 0, sys._getframe()
    while f is not None:
        depth, f = depth + 1, f.f_back

    def down(n):
        return call() if n <= 0 else down(n - 1)
    return down(want - depth - 1)


def test_the_answer_does_not_depend_on_how_deep_the_caller_is():
    # 7 Dec 2026: checked after the same fault was found in Python hash. These walks keep their own
    # list, so a caller close to the interpreter's limit gets the same answers as one at the top
    for obj in (False, True):
        ok, deep, bad = nested(MAX_DEPTH, obj=obj), nested(MAX_DEPTH + 1, obj=obj), nested(MAX_DEPTH, "\ud800", obj)
        assert from_deep(lambda: (too_deep(ok), valid_value(ok))) == (False, True)
        assert from_deep(lambda: (too_deep(deep), valid_value(deep))) == (True, False)
        assert from_deep(lambda: (too_deep(bad), valid_value(bad))) == (False, False)
        huge = nested(100_000, obj=obj)
        assert from_deep(lambda: (too_deep(huge), valid_value(huge))) == (True, False)
