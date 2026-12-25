"""Tests for the name of the log in a rule, on keeper logs (specs/level-3/gate/SPEC.md, "A rule names its log (25 Dec 2026)")."""
import importlib.util
import json
import os
import shutil

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("keeper_log_module", os.path.join(HERE, "__init__.py"))
k = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(k)
g, sig = k.gate, k.gate._signature

SA, SB = "11" * 32, "22" * 32  # test keys, used nowhere else
PA, PB = sig.public_key(SA), sig.public_key(SB)
BOT, ANA = "agent:a", "person:ana"


def named(name):
    return {"money": {"approval": True, "approvers": [ANA], "keys": {ANA: PB}, "askers": {BOT: PA}, "stamped": True, "log": name},
            "free": {"approval": False}}


OURS, THEIRS = named("payments-2026"), named("payments-2027")  # the rules of two logs


def test_an_approved_request_copied_into_a_log_of_another_name_runs_once_not_twice(tmp_path):
    ours, theirs = str(tmp_path / "2026.json"), str(tmp_path / "2027.json")
    k.init(ours)
    k.init(theirs)
    rid = k.request(ours, OURS, BOT, "pay", "money", {"n": 1}, secret=SA)
    k.answer(ours, OURS, "approve", rid, ANA, secret=SB)
    assert k.load(ours)[0]["entry"]["detail"]["stamp"] == g.rule_stamp(OURS["money"])
    k.save(theirs, k.load(ours))  # whoever can write the other file puts the two records there, every seal right
    ran = []
    pay = lambda q: ran.append(q["id"]) or "paid"
    assert k.act(ours, OURS, rid, pay) == {"ok": True, "result": "paid"} and k.audit(ours, OURS)["ok"]
    before = k.load(theirs)
    with pytest.raises(k.KeeperError) as e:
        k.act(theirs, THEIRS, rid, pay)
    assert str(e.value) == "gate: the log does not check out"
    assert ran == [rid] and k.load(theirs) == before
    assert k.audit(theirs, THEIRS) == {"ok": False, "at": 0, "reason": "rule does not match its stamp"}


def test_rules_that_name_two_logs_write_nothing(tmp_path):
    path = str(tmp_path / "log.json")
    k.init(path)
    with pytest.raises(k.KeeperError) as e:
        k.request(path, {**OURS, "other": THEIRS["money"]}, BOT, "pay", "money", {"n": 1}, secret=SA)
    assert str(e.value) == "gate: rules name more than one log" and k.load(path) == ()


def test_a_log_in_several_files_put_in_the_place_of_another_is_refused_by_the_keepers_audit(tmp_path):
    ours, theirs = str(tmp_path / "2026.json"), str(tmp_path / "2027.json")
    k.init(ours, limit=3)
    rid = k.request(ours, OURS, BOT, "pay", "money", {"n": 1}, secret=SA)
    k.answer(ours, OURS, "approve", rid, ANA, secret=SB)
    for n in range(2):
        k.request(ours, OURS, BOT, "look", "free", {"n": n})
    assert len(k.parts(ours)) == 2 and k.find(ours, OURS, rid)["status"] == "allowed" and k.audit(ours, OURS)["ok"]
    shutil.copy(ours, theirs)
    shutil.copy(ours + ".1", theirs + ".1")
    assert k.audit(theirs, THEIRS) == {"ok": False, "at": 0, "reason": f"rule does not match its stamp (in {k._real(theirs)}.1)"}
    # act does not read the older files: the carry record of the newest holds the stamp of the open request
    assert g.audit(THEIRS, k.load(theirs, rolled=True)) == {"ok": False, "at": 0, "reason": "rule does not match its stamp"}
    ran = []
    with pytest.raises(k.KeeperError, match="gate: the log does not check out"):
        k.act(theirs, THEIRS, rid, lambda q: ran.append(q["id"]) or "paid")
    assert ran == []


def test_the_known_limit_a_carry_record_written_by_hand_is_believed_until_the_keepers_audit(tmp_path):
    # The SPEC, "What this leaves open": a stamp is no secret, so whoever can write the file can write a
    # carry record with the other log's stamp in it. The keeper's audit looks for the older file and refuses.
    ours, theirs = str(tmp_path / "2026.json"), str(tmp_path / "2027.json")
    k.init(ours)
    rid = k.request(ours, OURS, BOT, "pay", "money", {"n": 1}, secret=SA)
    k.answer(ours, OURS, "approve", rid, ANA, secret=SB)
    row = {**g.requests(OURS, k.load(ours))[0], "stamp": g.stamp_for(THEIRS, "money")}
    entry = {"who": "keeper", "what": "carry", "rule": "carry", "when": row["when"], "detail": {
        "kind": "carry", "file": 1, "from": k.load(ours)[-1]["seal"], "records": 2, "open": [row], "finished": {}, "slips": [], "keys": {}, "machines": {}}}
    links = g._chain.build([entry])
    with open(theirs, "w") as fh:
        json.dump({"rolled": list(links), "head": g._chain.head(links)}, fh)
    ran = []
    assert "is missing" in k.audit(theirs, THEIRS)["reason"]
    assert k.act(theirs, THEIRS, rid, lambda q: ran.append(q["id"]) or "paid")["ok"] and ran == [rid]
