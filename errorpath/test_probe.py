"""The probe: each way of hiding an error is seen, and honest code is left alone."""
import textwrap

import pytest

from errorpath.probe import check_promise, load_module


@pytest.fixture
def verdict(tmp_path):
    made = iter(range(1000))

    def run(source, function, kind, error="Exception", text="", examples=None):
        path = tmp_path / f"m{next(made)}.py"
        path.write_text(textwrap.dedent(source))
        o = check_promise(load_module(path), function, {"kind": kind, "error": error, "text": text}, examples)
        return o.verdict, o.how

    return run


def test_the_error_comes_out(verdict):
    src = """
    def parse(text: str):
        return int(text)
    """
    assert verdict(src, "parse", "raises", "ValueError", "ValueError: If text is not a number.") == ("agrees", "came_out")


def test_caught_and_replaced_by_a_default(verdict):
    src = """
    def parse(text: str):
        try:
            return int(text)
        except ValueError:
            return 0
    """
    assert verdict(src, "parse", "raises", "ValueError", "ValueError: If text is not a number.") == ("disagrees", "swallowed")


def test_caught_and_another_error_raised(verdict):
    src = """
    def parse(text: str):
        try:
            return int(text)
        except ValueError:
            raise RuntimeError("could not parse")
    """
    assert verdict(src, "parse", "raises", "ValueError", "ValueError: If text is not a number.") == ("disagrees", "swallowed")


def test_a_subclass_of_the_promised_error_agrees(verdict):
    src = """
    def find(table: dict, name: str):
        return table[name]
    """
    assert verdict(src, "find", "raises", "LookupError", "LookupError: If name is not in table.")[0] == "agrees"


def test_an_error_class_of_the_module(verdict):
    src = """
    class Closed(Exception):
        pass

    def push(queue: list, item):
        if len(queue) >= 2:
            raise Closed("full")
        queue.append(item)
    """
    assert verdict(src, "push", "raises", "Closed", "Closed: If the queue is full.")[0] == "agrees"


def test_the_stated_condition_met_and_nothing_raised(verdict):
    src = """
    def pay(amount: float):
        if amount < 0:
            return None
        return amount
    """
    assert verdict(src, "pay", "raises", "ValueError", "ValueError: If amount is negative.")[0] == "disagrees"


def test_a_condition_the_probe_cannot_build_is_not_a_fault(verdict):
    src = """
    import decimal

    def pay(amount: float):
        return decimal.Decimal(amount)
    """
    assert verdict(src, "pay", "raises", "KeyError", "KeyError: If the bank is closed on that day.")[0] == "not_reached"


def test_a_built_in_error_that_nothing_in_the_function_can_raise(verdict):
    quiet = """
    def words(text: str):
        out = []
        for letter in text.strip().lower():
            out.append(letter)
        return out
    """
    unpacks = """
    def total(lines):
        return sum(q * p for q, p in lines)
    """
    assert verdict(quiet, "words", "raises", "KeyError", "KeyError: If a word is banned.") == ("disagrees", "unraisable")
    assert verdict(unpacks, "total", "raises", "ValueError", "ValueError: If a quantity is odd.")[0] != "disagrees"


def test_a_function_that_returns_a_function(verdict):
    src = """
    def reducer(step):
        def run(items):
            if not items:
                raise TypeError("nothing to reduce")
            return items[0]
        return run
    """
    assert verdict(src, "reducer", "raises", "TypeError", "TypeError: If the collection is empty.")[0] == "agrees"


def test_a_generator_is_read(verdict):
    src = """
    def numbers(texts: list):
        for t in texts:
            yield int(t)
    """
    assert verdict(src, "numbers", "raises", "TypeError", "TypeError: If an item is not text.")[0] == "agrees"


def test_planted_error_comes_out(verdict):
    src = """
    def each(fn, items):
        return [fn(i) for i in items]
    """
    assert verdict(src, "each", "passes_on", text="Errors from fn are passed on.") == ("agrees", "came_out")


def test_planted_error_hidden(verdict):
    src = """
    def each(fn, items):
        out = []
        for i in items:
            try:
                out.append(fn(i))
            except Exception:
                pass
        return out
    """
    assert verdict(src, "each", "passes_on", text="Errors from fn are passed on.") == ("disagrees", "planted")


def test_planted_error_wrapped_with_its_cause_counts_as_passed_on(verdict):
    src = """
    def each(fn, items):
        try:
            return [fn(i) for i in items]
        except Exception as exc:
            raise RuntimeError("each failed") from exc
    """
    assert verdict(src, "each", "passes_on", text="Errors from fn are passed on.")[0] == "agrees"


def test_planted_error_replaced_without_a_cause(verdict):
    src = """
    def each(fn, items):
        try:
            return [fn(i) for i in items]
        except Exception:
            raise RuntimeError("each failed") from None
    """
    assert verdict(src, "each", "passes_on", text="Errors from fn are passed on.") == ("disagrees", "planted")


def test_a_handler_may_catch_what_it_is_there_to_catch(verdict):
    src = """
    def recover(fn, handler):
        def run(value):
            try:
                return fn(value)
            except Exception as exc:
                return handler(exc)
        return run
    """
    assert verdict(src, "recover", "passes_on", text="Errors raised by handler are passed on.")[0] == "agrees"


def test_many_functions_the_last_error(verdict):
    src = """
    def first_of(*fns):
        def run(value):
            last = None
            for fn in fns:
                try:
                    return fn(value)
                except Exception as exc:
                    last = exc
            raise last
        return run
    """
    assert verdict(src, "first_of", "passes_on", text="Exception: The last error if all functions fail.")[0] == "agrees"


def test_async_functions(verdict):
    good = """
    async def load(loader, key):
        return await loader(key)
    """
    bad = """
    async def load(loader, key):
        try:
            return await loader(key)
        except Exception:
            return None
    """
    assert verdict(good, "load", "passes_on", text="Errors from loader propagate.")[0] == "agrees"
    assert verdict(bad, "load", "passes_on", text="Errors from loader propagate.") == ("disagrees", "planted")


def test_methods_are_called_on_a_fresh_object(verdict):
    src = """
    class Shelf:
        def __init__(self, size: int = 3):
            self.items = {}

        def take(self, name: str):
            try:
                return self.items.pop(name)
            except KeyError:
                return None
    """
    assert verdict(src, "Shelf.take", "raises", "KeyError", "KeyError: If name is not found.") == ("disagrees", "swallowed")


def test_the_docstrings_own_example_decides(verdict):
    example = [{"source": "half(3)", "error": "ValueError"}]
    good = """
    def half(n):
        if n % 2:
            raise ValueError("odd")
        return n // 2
    """
    bad = """
    def half(n):
        return n // 2
    """
    assert verdict(good, "half", "raises", "ValueError", examples=example) == ("agrees", "example")
    assert verdict(bad, "half", "raises", "ValueError", examples=example) == ("disagrees", "example")


def test_a_call_that_never_ends_is_cut_off(verdict):
    src = """
    import math

    def spin(n: int):
        while True:
            math.sqrt(n)
    """
    import errorpath.probe as probe
    old = probe.CALL_SECONDS, probe.MAX_CALLS
    probe.CALL_SECONDS, probe.MAX_CALLS = 0.05, 3
    try:
        assert verdict(src, "spin", "raises", "KeyError", "KeyError: If n is odd.")[0] == "not_reached"
    finally:
        probe.CALL_SECONDS, probe.MAX_CALLS = old


def test_waiting_is_skipped(verdict):
    src = """
    import time

    def slow(text: str):
        time.sleep(30)
        return int(text)
    """
    assert verdict(src, "slow", "raises", "ValueError", "ValueError: If text is not a number.")[0] == "agrees"


def test_a_missing_function_is_not_a_fault(verdict):
    assert verdict("x = 1\n", "gone", "raises", "ValueError")[0] == "not_reached"


def test_the_modules_own_error_swallowed_beats_an_accidental_one(verdict):
    """A TypeError from a badly shaped call is weak; the module's own raise, hidden, is strong."""
    src = """
    from contextlib import suppress

    def scale(values, factor):
        out = []
        for item in values:
            with suppress(TypeError):
                if not isinstance(item, (int, float)):
                    raise TypeError("not a number")
                out.append(item * factor)
        return out
    """
    assert verdict(src, "scale", "raises", "TypeError", "TypeError: If an item is not a number.") == ("disagrees", "swallowed")


def test_an_error_class_of_the_module_that_nothing_raises(verdict):
    src = """
    class Full(Exception):
        pass

    class Queue:
        def __init__(self, capacity):
            self.capacity, self.jobs = capacity, []

        def push(self, job):
            if len(self.jobs) >= self.capacity:
                return False
            self.jobs.append(job)
            return True
    """
    assert verdict(src, "Queue.push", "raises", "Full", "Full: If the queue is full.") == ("disagrees", "unraisable")


def test_an_error_raised_in_a_helper_or_by_a_callback_is_raisable(verdict):
    helper = """
    class Short(Exception):
        pass

    def _check(balance, amount):
        if amount > balance:
            raise Short("not enough")

    def take(balance, amount, ledger):
        ledger.check(balance, amount)
        return balance - amount

    class Ledger:
        def check(self, balance, amount):
            _check(balance, amount)
    """
    callback = """
    class Short(Exception):
        pass

    def take(balance, check):
        check(balance)
        return balance
    """
    assert verdict(helper, "take", "raises", "Short", "Short: If the bank says no.")[0] == "not_reached"
    assert verdict(callback, "take", "raises", "Short", "Short: If the bank says no.")[0] == "not_reached"


def test_a_method_that_fails_only_on_a_used_object(verdict):
    src = """
    class Once:
        def __init__(self):
            self.done = False

        def fire(self):
            if self.done:
                raise RuntimeError("already fired")
            self.done = True
    """
    assert verdict(src, "Once.fire", "raises", "RuntimeError", "RuntimeError: If it has fired before.")[0] == "agrees"


def test_inputs_are_made_from_what_the_module_writes(verdict):
    src = """
    UNITS = {"s": 1, "m": 60}

    def seconds(text):
        text = text.strip()
        if not text or text[-1] not in UNITS:
            return None
        try:
            return int(text[:-1]) * UNITS[text[-1]]
        except ValueError:
            return None
    """
    assert verdict(src, "seconds", "raises", "ValueError", "Raises ValueError if text is not a duration.") == ("disagrees", "swallowed")


def test_an_async_callback_hidden_by_gather(verdict):
    src = """
    import asyncio

    async def ask_all(names, ask):
        answers = await asyncio.gather(*(ask(n) for n in names), return_exceptions=True)
        return [a for a in answers if not isinstance(a, BaseException)]
    """
    assert verdict(src, "ask_all", "passes_on", text="Errors from ask are passed on.") == ("disagrees", "planted")


def test_a_plain_callback_in_an_async_function_is_not_taken_for_an_async_one(verdict):
    src = """
    async def run(step, value):
        return step(value)
    """
    assert verdict(src, "run", "passes_on", text="Errors from step are passed on.")[0] == "agrees"
