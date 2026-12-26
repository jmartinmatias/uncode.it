"""Tests for the `chain` Level-1 primitive."""

import importlib.util
import math
import os

import pytest

_spec = importlib.util.spec_from_file_location(
    "chain_module", os.path.join(os.path.dirname(__file__), "__init__.py"))
c = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(c)

LISTS = [[], [1], [3, 1, 2], [math.nan, 1.0], [[1, 2], []], ["a", "\U0001F600"], [0, -0.0],
         [{"who": "agent", "did": "refund"}, None, True]]


def tamper(chain, i, entry):
    return tuple({**l, "entry": entry} if k == i else l for k, l in enumerate(chain))


def test_empty_chain():
    assert c.verify(c.empty()) and c.head(c.empty()) == c.GENESIS and len(c.GENESIS) == 64


@pytest.mark.parametrize("items,expected", [
    (["a"], "3352a73659d1372837b988390ded252fb31954a696aba8c549089d9886c49300"),
    ([1, "a", None], "483eb17c65f7d8c4f77c73c1cc9cde32b670a0cb49be980182b8ad8922c8fdc2"),
    ([{"who": "agent", "did": "refund", "amount": 12.5}, {"who": "ana", "did": "approve"}], "dce5a30d7df8649e2012f0c7fe5d6d6e392980bf80caecde2dee9ca26b19d599"),
])
def test_shared_vectors(items, expected):
    assert c.head(c.build(items)) == expected


@pytest.mark.parametrize("items", LISTS)
def test_built_chains_verify_and_entries_come_back(items):
    chain = c.build(items)
    assert c.verify(chain) and c.first_broken(chain) == -1
    assert len(c.entries(chain)) == len(items)
    assert c.head(c.build(c.entries(chain))) == c.head(chain)


def test_append_does_not_change_the_chain_it_was_given():
    a = c.build([1, 2])
    b = c.append(a, 3)
    assert len(a) == 2 and len(b) == 3 and c.entries(b) == [1, 2, 3] and c.verify(a) and c.verify(b)


@pytest.mark.parametrize("items", LISTS)
def test_tampering_is_detected(items):
    chain = c.build(items)
    for i in range(len(chain)):
        bad = tamper(chain, i, "changed")
        assert not c.verify(bad) and c.first_broken(bad) == i


def test_same_content_written_differently_is_not_tampering():
    chain = c.build([1, {"a": 1, "b": 2}])
    assert c.verify(tamper(tamper(chain, 0, 1.0), 1, {"b": 2, "a": 1}))


def test_removed_or_swapped_links_are_detected():
    chain = c.build(["a", "b", "c"])
    assert c.first_broken(chain[:1] + chain[2:]) == 1
    assert c.first_broken((chain[1], chain[0], chain[2])) == 0
    assert not c.verify(chain[1:])


def test_a_cut_tail_verifies_and_only_the_head_shows_it():
    chain = c.build(["a", "b", "c"])
    assert c.verify(chain[:2]) and c.head(chain[:2]) != c.head(chain)


def test_a_forged_seal_is_detected():
    chain = c.build(["a", "b"])
    forged = ({**chain[0], "entry": "A", "seal": c._seal(c.GENESIS, "A")}, chain[1])
    assert c.first_broken(forged) == 1


def test_malformed_links_do_not_verify():
    assert not c.verify([1]) and not c.verify([{"entry": 1}]) and not c.verify([{"entry": 1, "prev": c.GENESIS, "seal": 5}])


def test_order_matters_and_heads_differ():
    heads = {c.head(c.build(x)) for x in (["a", "b"], ["b", "a"], ["a"], ["a", "b", "b"], [])}
    assert len(heads) == 5


def test_a_function_cannot_be_logged():
    with pytest.raises(Exception):
        c.append(c.empty(), lambda x: x)


def test_what_is_not_a_list_does_not_verify():
    # Found on 7 Dec 2026 when the catalog's register was put on a chain: None and a number raised
    # TypeError here, where TypeScript answers false and position 0.
    for not_a_chain in (None, 5, 1.5, True, "x", {"a": 1}):
        assert c.verify(not_a_chain) is False
        assert c.first_broken(not_a_chain) == 0


def test_links_the_caller_has_checked_are_not_hashed_again():
    # 25 Dec 2026: the keeper works out the first record of a file itself, and it can be megabytes
    chain = c.build(["a", "b", "c", "d"])
    for known in range(5):
        assert c.first_broken(chain, known) == -1
        for at in range(4):
            changed = chain[:at] + ({**chain[at], "entry": "x"},) + chain[at + 1:]
            assert c.first_broken(changed, known) == (at if at >= known else -1), (known, at)
    assert c.first_broken(chain[:2] + chain[3:], 2) == 2  # the link after them must still follow them
