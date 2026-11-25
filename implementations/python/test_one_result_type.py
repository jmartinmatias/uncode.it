"""A result is a result whichever brick made it. Found by the second outside user, 25 Nov 2026."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def test_every_brick_hands_out_the_same_ok_and_err():
    code = """
import asyncio, os, sys
sys.path.insert(0, os.environ["UNCODE_PY"])
from bricks import brick
result, sm, wk = brick(2, "result"), brick(3, "state-machine"), brick(3, "worker")
assert sm.Err is result.Err and sm.Ok is result.Ok and wk.Ok is result.Ok and wk.Err is result.Err
refused = sm.state_machine("a", {"a": {}}).send("no-such-event")
assert result.is_err(refused) and not result.is_ok(refused)

async def go():
    async def task(x):
        return x * 2
    w = wk.worker(task)
    w.start()
    r = await w.submit(4)
    await w.stop()
    assert result.is_ok(r) and result.unwrap(r) == 8
asyncio.run(go())
print("ok")
"""
    p = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, cwd="/",
                       env={**os.environ, "UNCODE_PY": HERE})
    assert p.stdout.strip() == "ok", p.stderr


def test_an_option_is_an_option_however_the_brick_was_loaded():
    code = """
import importlib.util, os, sys
sys.path.insert(0, os.environ["UNCODE_PY"])
from bricks import brick
option = brick(2, "option")
spec = importlib.util.spec_from_file_location("another_name_for_option", os.path.join(os.environ["UNCODE_PY"], "level-2", "option", "__init__.py"))
again = importlib.util.module_from_spec(spec); sys.modules["another_name_for_option"] = again; spec.loader.exec_module(again)
assert again.Some is option.Some and again.Nothing is option.Nothing
assert option.is_some(again.some(3)) and option.unwrap_or(again.NOTHING, 9) == 9
print("ok")
"""
    p = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, cwd="/",
                       env={**os.environ, "UNCODE_PY": HERE})
    assert p.stdout.strip() == "ok", p.stderr


def test_an_err_is_a_no_and_an_ok_is_a_yes():
    # Until 25 Nov 2026 an Err was truthy like any object, so `if machine.send(event):` read a
    # refusal as a success. Found by the second outside user; changed at the owner's word.
    code = """
import os, sys
sys.path.insert(0, os.environ["UNCODE_PY"])
from bricks import brick
result, sm = brick(2, "result"), brick(3, "state-machine")
assert not result.err("no") and not result.err(None) and not result.err(0)
assert result.ok(1) and result.ok(0) and result.ok(None) and result.ok(False) and result.ok("")
m = sm.state_machine("a", {"a": {"on": {"GO": "b"}}, "b": {}})
taken = []
if m.send("no-such-event"):
    taken.append("refused event read as accepted")
if m.send("GO"):
    taken.append("GO")
assert taken == ["GO"] and m.state() == "b"
print("ok")
"""
    p = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, cwd="/",
                       env={**os.environ, "UNCODE_PY": HERE})
    assert p.stdout.strip() == "ok", p.stderr
