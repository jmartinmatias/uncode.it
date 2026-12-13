"""Tests for signed requests on a keeper log (specs/level-3/gate/SPEC.md, "Signed requests (13 Dec 2026)")."""
import importlib.util
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("keeper_askers_module", os.path.join(HERE, "__init__.py"))
k = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(k)
g, sig = k.gate, k.gate._signature

SA, SB, SC = "11" * 32, "22" * 32, "33" * 32  # test keys, used nowhere else
PA, PB = sig.public_key(SA), sig.public_key(SB)
BOT, ANA, BO = "agent:a", "person:ana", "person:bo"
RULES = {"money": {"approval": True, "approvers": [ANA, BO], "keys": {ANA: PB, BO: PA}, "askers": {BOT: PA}},
         "free": {"approval": False}}


@pytest.fixture
def path(tmp_path):
    p = str(tmp_path / "log.json")
    k.init(p)
    return p


def why(fn):
    with pytest.raises(k.KeeperError) as e:
        fn()
    return str(e.value)


def test_a_request_with_the_askers_key_is_signed_and_taken(path):
    rid = k.request(path, RULES, BOT, "pay", "money", {"n": 1}, secret=SA)
    assert k.find(path, RULES, rid)["status"] == "waiting" and k.audit(path, RULES)["ok"]
    assert k.load(path)[0]["entry"]["detail"]["sig"]


def test_without_a_key_or_with_another_key_it_is_refused_and_nothing_is_written(path):
    assert why(lambda: k.request(path, RULES, BOT, "pay", "money", {"n": 1})) == "gate: bad signature"
    assert why(lambda: k.request(path, RULES, BOT, "pay", "money", {"n": 1}, secret=SC)) == "gate: bad signature"
    assert why(lambda: k.request(path, RULES, "agent:x", "pay", "money", {"n": 1}, secret=SA)) == "gate: no key for asker"
    assert why(lambda: k.request(path, RULES, BOT, "pay", "money", {"n": 1}, secret="not a key")) == "keeper: that is not a signing key"
    assert len(k.load(path)) == 0


def test_each_request_is_signed_for_the_head_it_is_added_to(path):
    k.request(path, RULES, "agent:z", "look", "free")
    a = k.request(path, RULES, BOT, "pay", "money", {"n": 1}, secret=SA)
    b = k.request(path, RULES, BOT, "pay", "money", {"n": 1}, secret=SA)  # the same thing asked again: a new signature
    log = k.load(path)
    assert a != b and log[1]["entry"]["detail"]["sig"] != log[2]["entry"]["detail"]["sig"] and k.audit(path, RULES)["ok"]


def test_the_holder_of_the_askers_key_cannot_approve_under_another_name(path):
    rid = k.request(path, RULES, BOT, "pay", "money", {"n": 1}, secret=SA)
    assert why(lambda: k.answer(path, RULES, "approve", rid, BO, secret=SA)) == "gate: self approval"
    assert k.answer(path, RULES, "approve", rid, ANA, secret=SB)["status"] == "allowed"
    k.act(path, RULES, rid, lambda q: "paid")
    assert k.find(path, RULES, rid)["status"] == "done" and k.audit(path, RULES)["ok"]


def test_a_signed_request_copied_into_the_file_fails_the_audit(path):
    k.request(path, RULES, BOT, "pay", "money", {"n": 1}, secret=SA)
    log = k.load(path)
    k.save(path, g._record.add(log, log[0]["entry"]))
    assert k.audit(path, RULES) == {"ok": False, "at": 1, "reason": "bad signature"}


def test_a_slip_under_a_rule_with_askers_is_refused(path, tmp_path):
    inbox = str(tmp_path / "inbox")
    k.submit(inbox, BOT, "pay", "money", {"n": 1})
    report = k.ingest(path, RULES, inbox)
    assert report["taken"] == [] and [r["reason"] for r in report["refused"]] == ["gate: bad signature"]
    assert len(k.load(path)) == 0


def test_signed_requests_live_through_a_new_file(tmp_path):
    p = str(tmp_path / "log.json")
    k.init(p, limit=4)
    first = k.request(p, RULES, BOT, "pay", "money", {"n": 0}, secret=SA)
    for n in range(1, 7):
        rid = k.request(p, RULES, BOT, "pay", "money", {"n": n}, secret=SA)
        k.answer(p, RULES, "approve", rid, ANA, secret=SB)
        k.act(p, RULES, rid, lambda q: "paid")
        assert k.find(p, RULES, rid)["status"] == "done"
    assert len(k.parts(p)) >= 3 and k.audit(p, RULES)["ok"]
    # the first request is still open, carried into the newest file: the asker's key still decides nothing
    assert why(lambda: k.answer(p, RULES, "approve", first, BO, secret=SA)) == "gate: self approval"
    assert k.answer(p, RULES, "approve", first, ANA, secret=SB)["status"] == "allowed" and k.audit(p, RULES)["ok"]


def test_the_command_line_signs_a_request_with_a_key_file(tmp_path):
    import json
    keyfile, log, rules = str(tmp_path / "bot.key"), str(tmp_path / "log.json"), str(tmp_path / "rules.json")
    public = k.keygen(keyfile)
    with open(rules, "w") as fh:
        json.dump({"money": {"approval": True, "askers": {BOT: public}}}, fh)
    run = lambda *args: subprocess.run([sys.executable, "-B", os.path.join(HERE, "__init__.py"), log, rules, *args], capture_output=True, text=True)
    assert run("init").returncode == 0
    refused = run("request", "--as", BOT, "--what", "pay", "--rule", "money")
    assert refused.returncode != 0 and "bad signature" in (refused.stdout + refused.stderr)
    taken = run("request", "--as", BOT, "--what", "pay", "--rule", "money", "--key", keyfile)
    assert taken.returncode == 0 and "waiting" in taken.stdout
    assert run("audit").returncode == 0
