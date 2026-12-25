"""Tests for the `hash` Level-0 primitive."""

import importlib.util
import os

import pytest

_spec = importlib.util.spec_from_file_location(
    "hash_module",
    os.path.join(os.path.dirname(__file__), "__init__.py"),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

hash_value = _mod.hash_value
canonical = _mod.canonical

VECTORS = [
    ("nothing", None, "1b16b1df538ba12dc3f97edbb85caa7050d46c148134290feba80f8236c83db9"),
    ("true", True, "e3b98a4da31a127d4bde6e43033f66ba274cab0eb7eb1c70ec41402bf6273dd8"),
    ("false", False, "252f10c83610ebca1a059c0bae8255eba2f95be4d1d7bcfa89d7248a82d9f111"),
    ("0", 0, "594cdd4d44336a3b3af1162fc497a9212f155694ba57f07e9ea518277c54e6c9"),
    ("1", 1, "612223e1497fdc9a85bfb92bfc9fb26c02cd58c3598d956d207386ea77ca1027"),
    ("-1", -1, "7eadebe40c38c0aa8e4932b8a83b2dbcc47dfc30ec4e8a3e50e5eeed4e149921"),
    ("1.0", 1.0, "612223e1497fdc9a85bfb92bfc9fb26c02cd58c3598d956d207386ea77ca1027"),
    ("-0.0", -0.0, "594cdd4d44336a3b3af1162fc497a9212f155694ba57f07e9ea518277c54e6c9"),
    ("0.5", 0.5, "41c49501208f08286c5ccc26f6446c38ac83002cf6e984dfb13d97008ba9761f"),
    ("-2.5", -2.5, "9b8d474243120232ea589f07c8a547e81c843a3d46ff30c404511c1d9e126119"),
    ("nan", float('nan'), "bbec6ee580df2035986c9efb13e0bb1cd3dd46781ba11dd2f86af29abf88ec38"),
    ("inf", float('inf'), "c5b0c71bd7997d9698ae1436cba567e54c7fd1a2be449fed468c7c83576589a8"),
    ("-inf", float('-inf'), "3a6f3154f0c7261706bf44ea4b21886822961425cdbb23e1f601492cc34f3be6"),
    ("2^53", 9007199254740992, "9178a7eb4d6185b311ac02e50d0f5c9bb0df22a319cede0a7223b1496b0a9a82"),
    ("1e300", 1e300, "d893d209719d8cb003b8c679220b12d30f000b9844ec3087d4e819a949684031"),
    ("empty text", "", "fb912574cecad54c6a0bc75b46172350b6374929d602d5fbcb4ca0ec831fd532"),
    ("a", "a", "e34d1fb77f49bbb61fc021a215de81cfc20d1bc08b902d51638e62ddd44e50eb"),
    ("e acute", "\u00e9", "0566c2f70ee0c7b722fdbd0dae5e0e79e0e84ab169d7956b688da7823e471650"),
    ("emoji", "\U0001F600", "81509bcc027debace3d85bf16263e065852bf1b58825c19c0a06e04a88d63a24"),
    ("empty list", [], "0db2e8105005bd716261bab87ab0dafb638c42e4ff9c41bec5c39a735053dfc8"),
    ("mixed list", [1, "a", None], "1f5592de1caf1a767db39d3cd59ac007c377f86abd5671fc62aed1485a870e41"),
    ("empty object", {}, "6ca6486412ffd97e14bd93d83faa44cc5b39ddf8a945875c3dc9192193db2bad"),
    ("object", {"b": 1, "a": [True]}, "b723bf4f504f78728c9554c8de65acfd4a207e1245f04cde0f5ae5efa11dfec2"),
    ("nested", {"k": [{"x": 0.5}, []], "\U0001F600": "\uff61"}, "ae58d9582bfd88f9e0ebe68460b55a9db4a4511a39534f25986e6b627dae4d66"),
]


@pytest.mark.parametrize("name, value, expected", VECTORS)
def test_s6_shared_vectors(name, value, expected):
    assert hash_value(value) == expected


def test_s1_deterministic():
    for _, value, _ in VECTORS:
        assert hash_value(value) == hash_value(value)


def test_s2_respects_equals():
    assert hash_value(1) == hash_value(1.0)
    assert hash_value(0) == hash_value(-0.0)
    assert hash_value(float("nan")) == hash_value(float("nan"))
    assert hash_value({"a": 1, "b": 2}) == hash_value({"b": 2, "a": 1})
    assert hash_value(2**60) == hash_value(float(2**60))


def test_s3_shape():
    for _, value, _ in VECTORS:
        h = hash_value(value)
        assert len(h) == 64 and set(h) <= set("0123456789abcdef")


def test_s4_a_function_has_no_hash():
    with pytest.raises(TypeError):
        hash_value(lambda x: x)


def test_different_values_differ():
    seen = {}
    for name, value, _ in VECTORS:
        seen.setdefault(hash_value(value), []).append(name)
    equal_groups = sorted(sorted(g) for g in seen.values() if len(g) > 1)
    assert equal_groups == [["-0.0", "0"], ["1", "1.0"]]


def test_true_is_not_one_and_text_is_not_number():
    assert hash_value(True) != hash_value(1)
    assert hash_value("1") != hash_value(1)
    assert hash_value([]) != hash_value({})
    assert hash_value(["ab"]) != hash_value(["a", "b"])


def test_a_member_of_a_number_or_text_enum_is_its_value():
    # 24 Dec 2026: Level.HIGH == 3, and it was hashed by its name, "Level.HIGH"
    import enum
    import json

    class Level(int, enum.Enum):
        HIGH = 3

    class Rate(float, enum.Enum):
        HALF = 0.5

    class Color(str, enum.Enum):
        RED = "red"

    value = {"level": Level.HIGH, "rate": [Rate.HALF], Color.RED: Color.RED}
    assert canonical(Level.HIGH) == b"di3"
    assert hash_value(value) == hash_value(json.loads(json.dumps(value))) == hash_value({"level": 3, "rate": [0.5], "red": "red"})


def test_a_lone_surrogate_is_the_replacement_character():
    # found by scripts/hash_diff.py (29 Nov 2026): Python refused text with a lone surrogate (a JSON
    # escape such as "\ud800" gives one), while TypeScript and Go hashed it as U+FFFD
    assert hash_value("A1\ud800") == hash_value("A1\ufffd")
    assert hash_value("\ud83d\ude00") == hash_value("\U0001f600")  # a pair is the one character
    # keys are ordered by their bytes, as in TypeScript: U+FFFD sorts after U+E000
    assert _mod.canonical({"\ud800": 1, "\ue000": 2}) == _mod.canonical({"\ue000": 2, "\ufffd": 1})
    # the same in TypeScript and Go (shared vector)
    assert hash_value({"\ud800": 1, "\ue000": 2}) == "ede0e06060ad27d2dddd736a6e168896af9b6211769a4d6b3d8ee0583cae3a85"


def test_two_keys_that_become_the_same_text_are_refused():
    # 30 Nov 2026: they would be written as the same bytes twice, so the encoding named no one object
    with pytest.raises(TypeError, match="two keys"):
        hash_value(dict([("\ud800", 1), ("\udfff", 2)]))  # built from pairs: a checker reads the two keys as one
    with pytest.raises(TypeError, match="two keys"):
        hash_value(dict([("a\ud800", 1), ("a\ufffd", 2)]))


def nested(depth, leaf="a", obj=False):
    v = leaf
    for _ in range(depth):
        v = {"k": v} if obj else [v]
    return v


def test_a_value_nested_up_to_the_limit_has_a_hash():
    # shared vectors: the same in TypeScript and Go
    assert hash_value(nested(200)) == "b2ed7a62a3d47f48570ff6dc5c5d731f1f9dbd31aa0956ba53b8da680e167e1b"
    assert hash_value(nested(200, obj=True)) == "ee41e890d3f3595955b6183ae04b06d5c96dfb43a0174de07b6d7e3c086da22d"
    assert hash_value(nested(199, [])) == "691dcd5da5ba0394ba9cd31027d61e7d1d78ff280457c6b10a87b1233ceae73e"


@pytest.mark.parametrize("depth", [201, 202, 480, 600, 1001, 100_000])
def test_a_value_nested_deeper_than_the_limit_is_refused(depth):
    # 7 Dec 2026: there was no limit. About 490 levels down Python stopped with a RecursionError;
    # Go's process died of a stack overflow on a value that holds itself
    for v in (nested(depth), nested(depth, obj=True), nested(depth, None), nested(depth - 1, [])):
        with pytest.raises(TypeError, match="hash: a value nested deeper than 200 lists and objects"):
            hash_value(v)


def test_a_value_that_holds_itself_is_refused():
    loop = ["a"]
    loop.append(loop)
    d = {"a": 1}
    d["self"] = d
    for v in (loop, d):
        with pytest.raises(TypeError, match="nested deeper than 200"):
            hash_value(v)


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
    # 7 Dec 2026: the walk called itself once per list or object, so a caller about 580 calls deep
    # got a bare RecursionError for a value 200 deep, where a caller at the top got its hash
    import sys
    assert sys.getrecursionlimit() >= 1000
    for obj in (False, True):
        v = nested(200, obj=obj)
        assert from_deep(lambda: hash_value(v)) == hash_value(v)
        assert from_deep(lambda: canonical(v)) == canonical(v)
        for too in (nested(201, obj=obj), nested(200, [], obj), nested(100_000, obj=obj)):
            with pytest.raises(TypeError, match="hash: a value nested deeper than 200 lists and objects"):
                from_deep(lambda: hash_value(too))
    wide = [{"b": [1, 2.5, "x"], "a": None}, (True, [False]), "y"]
    assert from_deep(lambda: canonical(wide)) == canonical(wide) == b'l3:o2:s1:ans1:bl3:di1dx4004000000000000s1:xl2:tl1:fs1:y'
    with pytest.raises(TypeError, match="hash: a set has no canonical encoding"):
        from_deep(lambda: hash_value(nested(199, {1})))
