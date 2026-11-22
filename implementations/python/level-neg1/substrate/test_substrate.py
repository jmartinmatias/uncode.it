"""Level −1 substrate probe: what uncode needs from Python, and the facts where it differs.

See specs/level-neg1/SUBSTRATE.md.
"""

import asyncio
import sys

import pytest


# What uncode relies on

def test_1_function_values():
    def twice(f):
        return lambda x: f(f(x))

    fs = [twice(lambda x: x + 1)]
    assert fs[0](1) == 3


def test_2_closures_keep_their_variables():
    def make(v):
        return lambda: v

    a, b = make(1), make(2)
    assert (a(), b()) == (1, 2)


def test_3_recursion_at_least_500_deep():
    def depth(n):
        return 0 if n == 0 else 1 + depth(n - 1)

    assert depth(500) == 500


def test_4_short_circuit():
    ran = []

    def second():
        ran.append(True)
        return True

    assert (False and second()) is False
    assert (True or second()) is True
    assert ran == []


def test_5_exceptions_propagate():
    def deep(n):
        if n == 0:
            raise ValueError("deep")
        return deep(n - 1)

    with pytest.raises(ValueError, match="deep"):
        deep(50)


def test_6_concurrency():
    order = []

    async def task(name, delay):
        await asyncio.sleep(delay)
        order.append(name)

    async def main():
        await asyncio.gather(task("slow", 0.02), task("fast", 0.0))

    asyncio.run(main())
    assert order == ["fast", "slow"]


def test_7_ordered_lists():
    xs = []
    xs.append(3)
    xs.append(1)
    xs.append(2)
    assert xs == [3, 1, 2]


# Facts that differ between languages (a change here means the spec table needs updating)

def test_8_key_order_is_insertion_order():
    assert "".join({"b": 1, "a": 2}) == "ba"


def test_9a_integers_are_unbounded():
    assert 2**64 + 1 == 18446744073709551617
    assert (2**53 + 1) != 2**53


def test_9b_nan_is_not_equal_to_itself():
    nan = float("nan")
    assert not (nan == nan)


def test_9c_negative_zero_equals_zero():
    assert 0.0 == -0.0


def test_9d_float_rounding():
    a, b = 0.1, 0.2
    assert a + b != 0.3


def test_9e_true_equals_1_and_1_equals_1_0_under_python_eq():
    # Python's own == says both; level 0's equals says True is not 1 (22 Nov 2026).
    assert True == 1  # noqa: E712
    assert 1 == 1.0


def test_10a_text_compares_code_points():
    assert "｡" < "\U0001F600"


def test_10b_text_length_counts_code_points():
    assert len("\U0001F600") == 1


def test_recursion_limit_is_about_1000():
    limit = sys.getrecursionlimit()
    assert 500 <= limit <= 10_000


# Contracts 11 and 12, added 22 Nov 2026 for the governance column

def test_11a_monotonic_clock_never_goes_backwards():
    import time
    a = time.monotonic()
    b = a
    for _ in range(1000):
        b = time.monotonic()
    assert b >= a


def test_11b_wall_time_in_utc():
    import datetime
    now = datetime.datetime.now(datetime.timezone.utc)
    assert now > datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc)
    assert datetime.datetime.fromtimestamp(0, datetime.timezone.utc).isoformat() == "1970-01-01T00:00:00+00:00"


def test_12a_sha256_in_the_standard_library():
    import hashlib
    assert hashlib.sha256(b"abc").hexdigest() == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_12b_hmac_sha256_in_the_standard_library():
    import hashlib
    import hmac
    got = hmac.new(b"Jefe", b"what do ya want for nothing?", hashlib.sha256).hexdigest()
    assert got == "5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843"
