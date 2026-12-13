"""Tests for a kept machine that signs its events (specs/level-3/gate/SPEC.md, "Signed requests (13 Dec 2026)")."""
import importlib.util
import os

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("kept_machine_askers_module", os.path.join(HERE, "__init__.py"))
km = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(km)
k = km.keeper
sig = k.gate._signature

SA, SC = "11" * 32, "33" * 32  # test keys, used nowhere else
BOT = "agent:a"
RULES = {"steps": {"approval": False, "askers": {BOT: sig.public_key(SA)}}}
STATES = {"planning": {"on": {"PROPOSE": "acting"}}, "acting": {"on": {"NEXT": "planning"}}}


def machine(path, secret=SA):
    return km.kept_machine(path, RULES, BOT, "run", "planning", STATES, context={}, rule="steps", secret=secret)


@pytest.fixture
def path(tmp_path):
    p = str(tmp_path / "log.json")
    k.init(p)
    return p


def test_with_its_key_each_event_is_a_signed_request(path):
    m = machine(path)
    assert m.send("PROPOSE") and m.send("NEXT") and machine(path).state() == "planning"
    asks = [link["entry"]["detail"] for link in k.load(path) if link["entry"]["detail"]["kind"] == "request"]
    assert len(asks) == 2 and all(a.get("sig") for a in asks) and k.audit(path, RULES)["ok"]


def test_without_a_key_or_with_another_key_the_machine_does_not_move(path):
    for secret in (None, SC):
        with pytest.raises(km.KeptMachineError) as e:
            machine(path, secret).send("PROPOSE")
        assert "bad signature" in str(e.value)
    assert len(k.load(path)) == 0 and machine(path).state() == "planning"


def test_a_secret_that_is_not_a_key_is_refused_when_the_machine_is_made(path):
    with pytest.raises(km.KeptMachineError) as e:
        machine(path, "not a key")
    assert str(e.value) == "kept-machine: that is not a signing key"


def test_it_goes_on_signing_in_a_new_file(tmp_path):
    p = str(tmp_path / "log.json")
    k.init(p, limit=6)
    m = machine(p)
    for _ in range(6):
        assert m.send("PROPOSE") and m.send("NEXT")
    assert len(k.parts(p)) >= 3 and k.audit(p, RULES)["ok"] and machine(p).state() == "planning"
