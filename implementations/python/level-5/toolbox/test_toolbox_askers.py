"""Tests for a toolbox that signs its requests (specs/level-3/gate/SPEC.md, "Signed requests (13 Dec 2026)")."""
import importlib.util
import os

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("toolbox_askers_module", os.path.join(HERE, "__init__.py"))
t = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(t)
k = t.keeper
sig = k.gate._signature

SA, SB, SC = "11" * 32, "22" * 32, "33" * 32  # test keys, used nowhere else
PA, PB = sig.public_key(SA), sig.public_key(SB)
BOT, ANA, BO = "agent:a", "person:ana", "person:bo"
RULES = {"free": {"approval": False, "askers": {BOT: PA}},
         "money": {"approval": True, "approvers": [ANA, BO], "keys": {ANA: PB, BO: PA}, "askers": {BOT: PA}}}


def box(path, ran, secret=SA, fail_times=0, **extra):
    def note(args):
        ran.append(args)
        if len(ran) <= fail_times:
            raise RuntimeError("not yet")
        return {"did": args}

    return t.toolbox(path, RULES, BOT, {"note": {"fn": note, "rule": "free", **extra}, "pay": {"fn": note, "rule": "money"}}, secret)


@pytest.fixture
def path(tmp_path):
    p = str(tmp_path / "log.json")
    k.init(p)
    return p


def test_with_its_key_the_toolbox_asks_and_runs(path):
    ran = []
    b = box(path, ran)
    assert b.call("note", {"n": 1}, key="a")["status"] == "done" and ran == [{"n": 1}]
    story = b.call("pay", {"n": 2}, key="b")
    assert story["status"] == "waiting"
    with pytest.raises(k.KeeperError) as e:
        k.answer(path, RULES, "approve", story["id"], BO, secret=SA)  # the toolbox's own key under another name
    assert str(e.value) == "gate: self approval"
    k.answer(path, RULES, "approve", story["id"], ANA, secret=SB)
    assert b.call("pay", {"n": 2}, key="b")["status"] == "done" and ran == [{"n": 1}, {"n": 2}]
    assert k.audit(path, RULES)["ok"] and all(link["entry"]["detail"].get("sig") for link in k.load(path) if link["entry"]["detail"]["kind"] == "request")


def test_without_a_key_or_with_another_key_nothing_is_asked_or_run(path):
    for secret in (None, SC):
        ran = []
        with pytest.raises(t.ToolboxError) as e:
            box(path, ran, secret=secret).call("note", {"n": 1}, key="a")
        assert "bad signature" in str(e.value) and ran == []
    assert len(k.load(path)) == 0


def test_a_secret_that_is_not_a_key_is_refused_when_the_toolbox_is_made(path):
    with pytest.raises(t.ToolboxError) as e:
        box(path, [], secret="not a key")
    assert str(e.value) == "toolbox: that is not a signing key"


def test_the_same_key_twice_is_one_signed_request(path):
    ran = []
    b = box(path, ran)
    first = b.call("note", {"n": 1}, key="a")
    assert b.call("note", {"n": 1}, key="a")["id"] == first["id"] and ran == [{"n": 1}] and len(k.requests(path, RULES)) == 1


def test_a_retry_after_a_failure_is_a_new_signed_request(path):
    ran = []
    b = box(path, ran, fail_times=1, repeatable=True)
    assert b.call("note", {"n": 1}, key="a")["status"] == "failed"
    again = b.retry("a")
    assert again["status"] == "allowed" and b.run(again["id"])["ok"] and len(ran) == 2
    asks = [link["entry"]["detail"]["sig"] for link in k.load(path) if link["entry"]["detail"]["kind"] == "request"]
    assert len(asks) == 2 and asks[0] != asks[1] and k.audit(path, RULES)["ok"]


def test_it_goes_on_signing_in_a_new_file(tmp_path):
    p = str(tmp_path / "log.json")
    k.init(p, limit=4)
    ran = []
    b = box(p, ran)
    for n in range(8):
        assert b.call("note", {"n": n}, key="k%d" % n)["status"] == "done"
    assert len(k.parts(p)) >= 3 and k.audit(p, RULES)["ok"] and len(ran) == 8
    assert box(p, ran).call("note", {"n": 0}, key="k0")["status"] == "done" and len(ran) == 8  # found again, not run again
