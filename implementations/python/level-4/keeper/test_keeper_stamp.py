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


# ---- across a roll-over: an open request keeps its stamp (24 Dec 2026) ----
def rolled(tmp_path):
    """A log of limit 4 with one waiting request under `money` carried into its second file."""
    p = str(tmp_path / "rolled.json")
    k.init(p, limit=4)
    rid = k.request(p, RULES, BOT, "pay", "money", {"n": 1}, secret=SA)
    for i in range(4):
        k.request(p, RULES, BOT, "look %d" % i, "free")
    row = next(row for row in k.gate.carried(k.load(p, rolled=True))["open"] if row["id"] == rid)
    return p, rid, row


def test_a_carried_request_keeps_the_stamp_of_its_rule(tmp_path):
    p, rid, row = rolled(tmp_path)
    assert row["stamp"] == g.rule_stamp(RULES["money"])
    assert all("stamp" not in r for r in k.gate.carried(k.load(p, rolled=True))["open"] if r["rule"] == "free")
    assert k.audit(p, RULES)["ok"]
    k.answer(p, RULES, "approve", rid, ANA, secret=SB)
    k.act(p, RULES, rid, lambda q: "paid")
    assert k.find(p, RULES, rid)["status"] == "done" and k.audit(p, RULES)["ok"]


def test_the_newest_file_alone_is_refused_under_a_changed_rule(tmp_path):
    p, rid, _ = rolled(tmp_path)
    changed = copy.deepcopy(RULES)
    changed["money"]["approvers"].append("person:eve")
    newest = k.load(p, rolled=True)
    assert g.audit(RULES, newest)["ok"]
    assert g.audit(changed, newest) == {"ok": False, "at": 0, "reason": "rule does not match its stamp"}
    with pytest.raises(k.KeeperError, match="does not check out"):
        k.answer(p, changed, "approve", rid, "person:eve", secret=SA)


def test_a_carried_request_without_its_stamp_is_refused(tmp_path):
    p, rid, row = rolled(tmp_path)
    newest = [copy.deepcopy(link) for link in k.load(p, rolled=True)]
    carry = newest[0]["entry"]
    for r in carry["detail"]["open"]:
        r.pop("stamp", None)
    resealed = g._record.add((), carry)
    assert g.audit(RULES, resealed) == {"ok": False, "at": 0, "reason": "no rule stamp"}
    for bad in (None, 7):
        for r in carry["detail"]["open"]:
            if r["id"] == rid:
                r["stamp"] = bad
        out = g.audit(RULES, g._record.add((), carry))
        assert not out["ok"] and out["at"] == 0
