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


def test_a_value_that_holds_itself_is_looked_into_once():
    loop = ["a"]
    loop.append(loop)
    assert valid_value(loop)
    loop.append("\ud800")
    assert not valid_value(loop)
    d = {"a": 1}
    d["self"] = d
    assert valid_value(d)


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
