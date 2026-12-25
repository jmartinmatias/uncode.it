"""An async listener runs in every brick, also in those that keep a list of listeners of their own.

The emitter (level 2) has run them since 25 Dec 2026. Twelve bricks of levels 7 to 10 and the store
called a listener and dropped what an async one gave back, so it never ran.
"""
import asyncio
import glob
import importlib.util
import inspect
import logging
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))


def tells_its_own_listeners(path):
    with open(path, encoding="utf-8") as f:
        return "self._handlers.get(event, [])" in f.read()


OWN_LIST = sorted(os.path.relpath(os.path.dirname(f), HERE)
                  for f in glob.glob(os.path.join(HERE, "level-*", "*", "__init__.py")) if tells_its_own_listeners(f))


def load(brick):
    name = "async_listeners_" + re.sub(r"\W", "_", brick)
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, brick, "__init__.py"))
        sys.modules[name] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules[name])
    return sys.modules[name]


def make(brick):
    """The one class of the brick that tells listeners, as a caller makes it."""
    module = load(brick)
    [cls] = [c for _, c in inspect.getmembers(module, inspect.isclass)
             if c.__module__ == module.__name__ and "_emit" in vars(c)]
    return cls()


def test_the_bricks_with_a_list_of_their_own_are_found():
    assert len(OWN_LIST) >= 12, OWN_LIST


@pytest.mark.parametrize("brick", OWN_LIST)
def test_an_async_listener_runs_and_its_error_is_logged(brick, caplog):
    async def go():
        told = []

        async def slow(data):
            await asyncio.sleep(0)
            told.append(data)

        async def broken(_):
            await asyncio.sleep(0)
            raise RuntimeError("late failure")

        one = make(brick)
        one.on("e", broken)
        one.on("e", slow)
        one.on("e", lambda data: slow(data))  # a plain function that hands back async work
        one._emit("e", {"n": 1})
        assert told == []  # the call that emitted does not wait
        await asyncio.sleep(0.01)
        assert told == [{"n": 1}, {"n": 1}]

    with caplog.at_level(logging.WARNING):
        asyncio.run(go())
    assert [r.getMessage() for r in caplog.records] == ["Error in event listener for 'e': late failure"]


@pytest.mark.parametrize("brick", OWN_LIST)
def test_without_an_event_loop_the_log_says_that_it_did_not_run(brick, caplog):
    async def listener(_):
        raise AssertionError("ran")

    told = []
    one = make(brick)
    one.on("e", listener)
    one.on("e", told.append)
    with caplog.at_level(logging.WARNING):
        one._emit("e", {})
    assert told == [{}]
    assert [r.getMessage() for r in caplog.records] == ["Async listener for 'e' did not run: no event loop is running"]


def test_the_store_runs_async_subscribers_too(caplog):
    async def go():
        store = load("level-3/store").Store({"a": 1})
        told = []

        async def slow(state):
            await asyncio.sleep(0)
            told.append(state)

        async def broken(_):
            raise RuntimeError("late failure")

        store.subscribe(broken)
        store.subscribe(slow)
        store.select(lambda state: state["a"]).subscribe(slow)
        store.set({"a": 2})
        await asyncio.sleep(0.01)
        assert sorted(map(str, told)) == ["2", "{'a': 2}"]

    with caplog.at_level(logging.WARNING):
        asyncio.run(go())
    assert len(caplog.records) == 1 and "late failure" in caplog.records[0].getMessage()
