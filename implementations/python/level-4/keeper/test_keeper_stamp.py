"""Tests for the stamp of a rule on a keeper log (specs/level-3/gate/SPEC.md, "A request names its rule (24 Dec 2026)")."""
import copy
import importlib.util
import os

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("keeper_stamp_module", os.path.join(HERE, "__init__.py"))
k = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(k)
g, sig = k.gate, k.gate._signature

SA, SB = "11" * 32, "22" * 32  # test keys, used nowhere else
PA, PB = sig.public_key(SA), sig.public_key(SB)
BOT, ANA = "agent:a", "person:ana"
RULES = {"money": {"approval": True, "approvers": [ANA], "keys": {ANA: PB}, "askers": {BOT: PA}, "stamped": True},
         "notes": {"approval": False, "stamped": True}, "free": {"approval": False}}


@pytest.fixture
def path(tmp_path):
    p = str(tmp_path / "log.json")
    k.init(p)
    return p


def stamps(path):
    return [link["entry"]["detail"].get("stamp") for link in k.load(path) if link["entry"]["detail"]["kind"] == "request"]


def test_requests_carry_the_stamp_of_their_rule_signed_or_not(path):
    rid = k.request(path, RULES, BOT, "pay", "money", {"n": 1}, secret=SA)
    k.request(path, RULES, BOT, "note", "notes")
    k.request(path, RULES, BOT, "look", "free")
    assert stamps(path) == [g.rule_stamp(RULES["money"]), g.rule_stamp(RULES["notes"]), None]
    k.answer(path, RULES, "approve", rid, ANA, secret=SB)
    k.act(path, RULES, rid, lambda q: "paid")
    assert k.find(path, RULES, rid)["status"] == "done" and k.audit(path, RULES)["ok"]


def test_the_log_is_refused_under_a_changed_rule_and_nothing_more_is_written(path):
    rid = k.request(path, RULES, BOT, "pay", "money", {"n": 1}, secret=SA)
    other = copy.deepcopy(RULES)
    other["money"]["approvers"] = [ANA, "person:eve"]
    other["money"]["keys"]["person:eve"] = PA
    assert k.audit(path, other) == {"ok": False, "at": 0, "reason": "rule does not match its stamp"}
    before = k.load(path)
    with pytest.raises(k.KeeperError):
        k.answer(path, other, "approve", rid, "person:eve", secret=SA)
    assert k.load(path) == before and k.audit(path, RULES)["ok"]


def test_a_slip_under_a_stamped_rule_is_taken_with_the_stamp(path, tmp_path):
    inbox = str(tmp_path / "inbox")
    k.submit(inbox, BOT, "note", "notes", {"n": 1})
    report = k.ingest(path, RULES, inbox)
    assert len(report["taken"]) == 1 and stamps(path) == [g.rule_stamp(RULES["notes"])] and k.audit(path, RULES)["ok"]


def test_stamped_requests_live_through_a_new_file(tmp_path):
    p = str(tmp_path / "log.json")
    k.init(p, limit=4)
    first = k.request(p, RULES, BOT, "pay", "money", {"n": 0}, secret=SA)
    for n in range(1, 7):
        rid = k.request(p, RULES, BOT, "pay", "money", {"n": n}, secret=SA)
        k.answer(p, RULES, "approve", rid, ANA, secret=SB)
        k.act(p, RULES, rid, lambda q: "paid")
    assert len(k.parts(p)) >= 3 and k.audit(p, RULES)["ok"]
    assert k.answer(p, RULES, "approve", first, ANA, secret=SB)["status"] == "allowed" and k.audit(p, RULES)["ok"]
    other = copy.deepcopy(RULES)
    other["money"]["needs"] = 2
    assert not k.audit(p, other)["ok"]
