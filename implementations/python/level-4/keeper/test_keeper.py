"""Tests for the `keeper` Level-4 primitive."""

import importlib.util
import json
import os
import subprocess
import sys
import threading

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("keeper_module", os.path.join(HERE, "__init__.py"))
k = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(k)
chain, hash_value = k._chain, k.gate._record._hash.hash_value
FIXTURE = os.path.join(HERE, "..", "..", "..", "..", "specs", "level-4", "keeper")

# RFC 8032 test key 1: a published test key, not a secret.
SK, PK = "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60", "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
RULES = {"notes": {"approval": False}, "wires": {"approval": True, "approvers": ["person:ana"], "keys": {"person:ana": PK}}}
T = ["2026-11-22T10:00:0%dZ" % i for i in range(10)]


@pytest.fixture
def path(tmp_path):
    p = str(tmp_path / "log.json")
    k.init(p)
    return p


def story(p):
    """The shared story: a free request that is carried out, and a wire that ana approves with her key."""
    note = k.request(p, RULES, "agent:a", "write a note", "notes", {"text": "hi"}, at=T[0])
    assert k.act(p, RULES, note, lambda q: {"written": q["data"]["text"]}, at=T[1]) == {"ok": True, "result": {"written": "hi"}}
    wire = k.request(p, RULES, "agent:a", "wire 9000", "wires", {"amount": 9000}, at=T[2])
    k.answer(p, RULES, "approve", wire, "person:ana", SK, at=T[3])
    return note, wire


def test_shared_fixture_is_what_this_language_writes(path):
    story(path)
    with open(os.path.join(FIXTURE, "fixture-log.json")) as fh:
        assert json.load(fh) == json.load(open(path))
    with open(os.path.join(FIXTURE, "fixture-rules.json")) as fh:
        assert json.load(fh) == RULES


def test_shared_vector_after_acting_on_the_fixture(path):
    _, wire = story(path)
    assert k.act(path, RULES, wire, lambda q: {"sent": q["data"]["amount"]}, at=T[4])["ok"]
    assert chain.head(k.load(path)) == open(os.path.join(FIXTURE, "fixture-head-after-act.txt")).read().strip()
    assert k.audit(path, RULES)["ok"]


def test_init_never_starts_a_log_over(path):
    with pytest.raises(k.KeeperError, match="never started over"):
        k.init(path)


def test_requests_and_pending(path):
    note, wire = story(path)
    assert [(q["status"], q["approvals"]) for q in k.requests(path, RULES)] == [("done", []), ("allowed", ["person:ana"])]
    assert [q["id"] for q in k.pending(path, RULES)] == [wire]
    assert k.find(path, RULES, wire[:8])["what"] == "wire 9000"
    for bad in ("", wire[:5], "zzzzzzzz", None):
        with pytest.raises(k.KeeperError):
            k.find(path, RULES, bad)


def test_act_runs_the_effect_once(path):
    calls = []
    rid = k.request(path, RULES, "agent:a", "write a note", "notes", at=T[0])
    assert k.act(path, RULES, rid, lambda q: calls.append(q["id"]) or "ok", at=T[1]) == {"ok": True, "result": "ok"}
    with pytest.raises(k.KeeperError, match="done, not allowed"):
        k.act(path, RULES, rid, lambda q: calls.append("again"), at=T[2])
    assert calls == [rid]


def test_start_is_on_disk_before_the_effect_runs(path):
    seen = {}
    rid = k.request(path, RULES, "agent:a", "write a note", "notes", at=T[0])
    k.act(path, RULES, rid, lambda q: seen.update(status=k.find(path, RULES, rid)["status"]), at=T[1])
    assert seen == {"status": "started"}


def test_an_effect_that_fails_is_recorded_and_final(path):
    rid = k.request(path, RULES, "agent:a", "write a note", "notes", at=T[0])

    def boom(q):
        raise RuntimeError("disk full")

    assert k.act(path, RULES, rid, boom, at=T[1]) == {"ok": False, "reason": "disk full"}
    assert k.find(path, RULES, rid)["status"] == "failed" and k.audit(path, RULES)["ok"]
    with pytest.raises(k.KeeperError, match="failed, not allowed"):
        k.act(path, RULES, rid, lambda q: 1, at=T[2])


def test_a_crash_between_start_and_outcome_is_never_run_again(path):
    rid = k.request(path, RULES, "agent:a", "write a note", "notes", at=T[0])
    calls = []

    def dies(q):
        calls.append(1)
        raise KeyboardInterrupt  # the process is interrupted: no outcome is written

    with pytest.raises(KeyboardInterrupt):
        k.act(path, RULES, rid, dies, at=T[1])
    assert k.find(path, RULES, rid)["status"] == "started"
    with pytest.raises(k.KeeperError, match="will not be run again"):
        k.act(path, RULES, rid, lambda q: calls.append(2), at=T[2])
    assert calls == [1]
    assert k.resolve(path, RULES, rid, "person:ops", done="the note is there", at=T[3])["status"] == "done"
    with pytest.raises(k.KeeperError, match="only a started one"):
        k.resolve(path, RULES, rid, "person:ops", failed="x", at=T[4])
    assert k.audit(path, RULES)["ok"]


def test_waiting_and_denied_requests_are_not_run(path):
    wire = k.request(path, RULES, "agent:a", "wire 9000", "wires", at=T[0])
    with pytest.raises(k.KeeperError, match="waiting, not allowed"):
        k.act(path, RULES, wire, lambda q: 1, at=T[1])
    with pytest.raises(k.KeeperError, match="bad signature"):
        k.answer(path, RULES, "approve", wire, "person:ana", at=T[1])
    with pytest.raises(k.KeeperError, match="bad signature"):
        k.answer(path, RULES, "approve", wire, "person:ana", "11" * 32, at=T[1])
    with pytest.raises(k.KeeperError, match="not a signing key"):
        k.answer(path, RULES, "approve", wire, "person:ana", "nope", at=T[1])
    assert k.answer(path, RULES, "deny", wire, "person:ana", SK, at=T[1])["status"] == "denied"
    with pytest.raises(k.KeeperError, match="denied, not allowed"):
        k.act(path, RULES, wire, lambda q: 1, at=T[2])


def test_a_refused_change_saves_nothing(path):
    before = open(path).read()
    with pytest.raises(k.KeeperError, match="unknown rule"):
        k.request(path, RULES, "agent:a", "x", "made-up", at=T[0])
    assert open(path).read() == before and not os.path.exists(path + ".lock")


def test_the_clock_never_goes_backwards(path):
    k.request(path, RULES, "agent:a", "one", "notes", at="2026-11-22T10:00:09Z")
    k.request(path, RULES, "agent:a", "two", "notes", at="2026-11-22T09:00:00Z")
    whens = [l["entry"]["when"] for l in k.load(path)]
    assert whens == ["2026-11-22T10:00:09Z", "2026-11-22T10:00:09Z"]
    assert k.now(()) [-1] == "Z" and len(k.now(())) == 20


def test_tampering_with_the_file_is_found(path):
    story(path)
    good = open(path).read()
    for bad, word in ((good.replace("wire 9000", "wire 90"), "broken link"), (good.replace('"amount": 9000', '"amount": 90'), "broken link")):
        open(path, "w").write(bad)
        assert word in k.audit(path, RULES)["reason"]
    data = json.loads(good)
    data["log"] = data["log"][:-1]
    open(path, "w").write(json.dumps(data))
    assert "cut" in k.audit(path, RULES)["reason"]
    with pytest.raises(k.KeeperError, match="cut"):
        k.request(path, RULES, "agent:a", "x", "notes", at=T[9])
    open(path, "w").write("not json")
    assert not k.audit(path, RULES)["ok"]
    open(path, "w").write('{"log": [1], "head": "x"}')
    assert not k.audit(path, RULES)["ok"]


def test_one_writer_at_a_time(path):
    def many(name):
        for i in range(15):
            k.request(path, RULES, name, f"note {i}", "notes")

    threads = [threading.Thread(target=many, args=(f"agent:{n}",)) for n in "abcd"]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert len(k.load(path)) == 60 and k.audit(path, RULES)["ok"]


def test_a_stale_lock_is_reported_not_broken(path):
    open(path + ".lock", "w").close()
    with pytest.raises(k.KeeperError, match="locked by another writer"):
        k.update(path, lambda log: log, wait=0.2)
    os.remove(path + ".lock")


def test_keygen(tmp_path):
    keyfile = str(tmp_path / "ana.key")
    public = k.keygen(keyfile)
    assert len(public) == 64 and oct(os.stat(keyfile).st_mode)[-3:] == "600" and k.gate._signature.public_key(k.read_key(keyfile)) == public
    with pytest.raises(k.KeeperError, match="never overwritten"):
        k.keygen(keyfile)
    with pytest.raises(k.KeeperError):
        k.read_key(str(tmp_path / "missing.key"))


def test_the_command(tmp_path):
    log, rules, keyfile = str(tmp_path / "log.json"), str(tmp_path / "rules.json"), str(tmp_path / "ana.key")

    def run(*args):
        r = subprocess.run([sys.executable, os.path.join(HERE, "__init__.py")] + list(args), capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    code, out = run("keygen", keyfile)
    secret = open(keyfile).read().strip()
    assert code == 0 and secret not in out
    public = out.split("public key: ")[1].strip()
    json.dump({"notes": {"approval": False}, "wires": {"approval": True, "approvers": ["person:ana"], "keys": {"person:ana": public}}}, open(rules, "w"))
    assert run(log, rules, "init")[0] == 0
    code, out = run(log, rules, "request", "--as", "agent:a", "--what", "wire 9000", "--rule", "wires", "--data", '{"amount": 9000}')
    assert code == 0 and out.split()[1] == "waiting"
    rid = out.split()[0]
    assert "refused" in run(log, rules, "start", rid)[1]
    assert "bad signature" in run(log, rules, "approve", rid, "--as", "person:ana")[1]
    assert run(log, rules, "approve", rid, "--as", "person:ana", "--key", keyfile)[1].split()[1] == "allowed"
    assert "1 request(s)" in run(log, rules, "pending")[1]
    assert run(log, rules, "start", rid)[0] == 0 and run(log, rules, "start", rid)[0] == 1
    assert run(log, rules, "done", rid, "--result", '{"sent": true}')[0] == 0
    assert "0 request(s)" in run(log, rules, "pending")[1] and "done" in run(log, rules, "requests")[1]
    assert run(log, rules, "audit") == (0, "ok: 4 record(s)\n")
    open(log, "w").write(open(log).read().replace("wire 9000", "wire 9"))
    assert run(log, rules, "audit")[0] == 1


# ---- checks
CHECK_RULES = json.load(open(os.path.join(FIXTURE, "fixture-check-rules.json")))
CHECK_HEAD = open(os.path.join(FIXTURE, "fixture-check-head.txt")).read().strip()


def test_check_then_approve_gives_the_shared_head(path):
    rid = k.request(path, CHECK_RULES, "agent:a", "close a task", "closes", {"check": "exit 0"}, at=T[0])
    with pytest.raises(k.KeeperError, match="not checked"):
        k.answer(path, CHECK_RULES, "approve", rid, "person:ana", SK, at=T[1])
    q = k.check(path, CHECK_RULES, rid, "person:ana", lambda q: (True, {"command": "exit 0", "exit": 0}), SK, at=T[1])
    assert q["checked"] is True and q["status"] == "waiting"
    assert k.answer(path, CHECK_RULES, "approve", rid, "person:ana", SK, at=T[2])["status"] == "allowed"
    assert chain.head(k.load(path)) == CHECK_HEAD and k.audit(path, CHECK_RULES)["ok"]


def test_a_failed_check_blocks_approval_until_one_passes(path):
    rid = k.request(path, CHECK_RULES, "agent:a", "close a task", "closes", at=T[0])
    assert k.check(path, CHECK_RULES, rid, "person:ana", lambda q: (False, "13 lines"), SK, at=T[1])["checked"] is False
    with pytest.raises(k.KeeperError, match="not checked"):
        k.answer(path, CHECK_RULES, "approve", rid, "person:ana", SK, at=T[2])
    assert k.check(path, CHECK_RULES, rid, "person:ana", lambda q: (True, "0 lines"), SK, at=T[3])["checked"] is True
    assert k.answer(path, CHECK_RULES, "approve", rid, "person:ana", SK, at=T[4])["status"] == "allowed"


def test_who_may_check_and_only_signed(path):
    rid = k.request(path, CHECK_RULES, "agent:a", "close a task", "closes", at=T[0])
    for who, secret, word in (("agent:a", SK, "self check"), ("person:eve", SK, "not a checker"), ("person:ana", None, "bad signature"),
                              ("person:ana", "11" * 32, "bad signature"), ("person:ana", "nope", "not a signing key")):
        with pytest.raises(k.KeeperError, match=word):
            k.check(path, CHECK_RULES, rid, who, lambda q: (True, None), secret, at=T[1])
    assert len(k.load(path)) == 1


def test_run_command_reports_what_it_saw(tmp_path):
    ok, ev = k.run_command("echo hello; exit 0")
    assert ok and ev["exit"] == 0 and ev["output_tail"] == "hello" and len(ev["output_sha256"]) == 64 and ev["command"] == "echo hello; exit 0"
    bad, ev = k.run_command("echo no >&2; exit 3")
    assert not bad and ev["exit"] == 3 and ev["output_tail"] == "no"
    slow, ev = k.run_command("sleep 5", timeout=0.3)
    assert not slow and ev["exit"] == -1 and "no answer" in ev["output_tail"]
    (tmp_path / "marker").write_text("x")
    assert k.run_command("test -f marker", cwd=str(tmp_path))[0] and not k.run_command("test -f marker", cwd="/")[0]


def test_the_check_command(tmp_path):
    log, rules, keyfile = str(tmp_path / "log.json"), str(tmp_path / "rules.json"), str(tmp_path / "ana.key")

    def run(*args):
        r = subprocess.run([sys.executable, os.path.join(HERE, "__init__.py")] + list(args), capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    public = run("keygen", keyfile)[1].split("public key: ")[1].strip()
    json.dump({"closes": {"approval": True, "approvers": ["person:ana"], "check": True, "checkers": ["person:ana"], "keys": {"person:ana": public}}}, open(rules, "w"))
    run(log, rules, "init")
    rid = run(log, rules, "request", "--as", "agent:a", "--what", "close a task", "--rule", "closes")[1].split()[0]
    assert "not checked" in run(log, rules, "approve", rid, "--as", "person:ana", "--key", keyfile)[1]
    assert "check FAILED, waiting" in run(log, rules, "check", rid, "--as", "person:ana", "--command", "exit 1", "--key", keyfile)[1]
    assert "check passed, waiting" in run(log, rules, "check", rid, "--as", "person:ana", "--command", "exit 0", "--key", keyfile)[1]
    assert run(log, rules, "approve", rid, "--as", "person:ana", "--key", keyfile)[1].split()[1] == "allowed"
    assert run(log, rules, "audit")[0] == 0


# ---- slips: asking from a machine that does not hold the log
SLIP_HEAD = open(os.path.join(FIXTURE, "fixture-slips-head.txt")).read().strip() if os.path.exists(os.path.join(FIXTURE, "fixture-slips-head.txt")) else ""


def two_slips(inbox):
    a = k.submit(inbox, "agent:a", "write a note", "notes", {"text": "hi"}, at=T[0])
    b = k.submit(inbox, "agent:b", "wire 9000", "wires", {"amount": 9000}, at=T[1])
    return a, b


def test_slips_are_taken_in_and_give_the_shared_head(path, tmp_path):
    inbox = str(tmp_path / "inbox")
    a, b = two_slips(inbox)
    assert sorted(os.listdir(inbox)) == sorted([a[:16] + ".json", b[:16] + ".json"])
    report = k.ingest(path, RULES, inbox, at=T[5])
    assert [t["slip"] for t in report["taken"]] == sorted([a, b]) and report["refused"] == [] and os.listdir(inbox) == []
    reqs = k.requests(path, RULES)
    assert sorted((q["who"], q["status"], q["data"]["slip"], q["data"]["asked_at"]) for q in reqs) == sorted(
        [("agent:a", "allowed", a, T[0]), ("agent:b", "waiting", b, T[1])])
    assert [q["data"]["payload"] for q in reqs if q["who"] == "agent:a"] == [{"text": "hi"}]
    assert chain.head(k.load(path)) == SLIP_HEAD and k.audit(path, RULES)["ok"]


def test_the_same_slip_twice_is_one_file_and_one_request(path, tmp_path):
    inbox = str(tmp_path / "inbox")
    a1 = k.submit(inbox, "agent:a", "write a note", "notes", {"text": "hi"}, at=T[0])
    a2 = k.submit(inbox, "agent:a", "write a note", "notes", {"text": "hi"}, at=T[0])
    assert a1 == a2 and len(os.listdir(inbox)) == 1
    assert len(k.ingest(path, RULES, inbox, at=T[5])["taken"]) == 1
    k.submit(inbox, "agent:a", "write a note", "notes", {"text": "hi"}, at=T[0])  # it comes back, as after a merge
    report = k.ingest(path, RULES, inbox, at=T[6])
    assert report == {"taken": [], "refused": [], "known": 1} and len(k.load(path)) == 1 and os.listdir(inbox) == []


def test_two_parties_never_write_the_same_file(tmp_path):
    inbox = str(tmp_path / "inbox")
    ids = {k.submit(inbox, f"agent:{n}", "write a note", "notes", {"n": i}, at=T[0]) for n in "abcd" for i in range(5)}
    assert len(ids) == 20 and len(os.listdir(inbox)) == 20


def test_bad_slips_are_refused_with_the_reason_and_the_rest_go_in(path, tmp_path):
    inbox = str(tmp_path / "inbox")
    good, _ = two_slips(inbox)
    unknown = k.submit(inbox, "agent:a", "x", "made-up", at=T[2])
    edited = k.submit(inbox, "agent:a", "wire 1", "wires", {"amount": 1}, at=T[3])
    slip = json.load(open(os.path.join(inbox, edited[:16] + ".json")))
    slip["data"]["amount"] = 1000000
    json.dump(slip, open(os.path.join(inbox, edited[:16] + ".json"), "w"))
    open(os.path.join(inbox, "junk.json"), "w").write("not json")
    open(os.path.join(inbox, "notes.txt"), "w").write("left alone")
    report = k.ingest(path, RULES, inbox, accept=lambda s: "we take no notes today" if s["rule"] == "notes" else None, at=T[5])
    reasons = sorted(r["reason"] for r in report["refused"])
    assert len(report["taken"]) == 1 and len(reasons) == 4
    assert any("unknown rule" in r for r in reasons) and any("edited" in r for r in reasons) and "not a slip" in reasons and "we take no notes today" in reasons
    left = sorted(os.listdir(inbox))
    assert "notes.txt" in left and sum(n.endswith(".refused.json") for n in left) == 4 and len(left) == 5
    assert json.load(open(os.path.join(inbox, unknown[:16] + ".refused.json")))["reason"].endswith("unknown rule")
    assert k.ingest(path, RULES, inbox, at=T[6]) == {"taken": [], "refused": [], "known": 0} and len(k.load(path)) == 1


def test_a_slip_needs_who_what_and_rule(tmp_path):
    inbox = str(tmp_path / "inbox")
    for args in (("", "x", "notes"), ("agent:a", "", "notes"), ("agent:a", "x", ""), ("agent:a", "x", 7)):
        with pytest.raises(k.KeeperError, match="a slip needs"):
            k.submit(inbox, *args)
    with pytest.raises(k.KeeperError, match="plain data"):
        k.submit(inbox, "agent:a", "x", "notes", lambda: 1)
    assert k.slips(str(tmp_path / "nowhere")) == []


def test_ingest_does_not_touch_a_bad_log(tmp_path):
    inbox, bad = str(tmp_path / "inbox"), str(tmp_path / "bad.json")
    two_slips(inbox)
    open(bad, "w").write('{"log": [], "head": "x"}')
    with pytest.raises(k.KeeperError):
        k.ingest(bad, RULES, inbox, at=T[5])
    assert len(os.listdir(inbox)) == 2


def test_the_slip_commands(tmp_path):
    log, rules, inbox = str(tmp_path / "log.json"), str(tmp_path / "rules.json"), str(tmp_path / "inbox")

    def run(*args):
        r = subprocess.run([sys.executable, os.path.join(HERE, "__init__.py")] + list(args), capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    json.dump({"notes": {"approval": False}}, open(rules, "w"))
    run(log, rules, "init")
    assert "slip " in run(log, rules, "submit", inbox, "--as", "agent:a", "--what", "write a note", "--rule", "notes", "--data", '{"text": "hi"}')[1]
    assert open(log).read().count('"entry"') == 0
    assert "1 taken, 0 refused, 0 already in the log" in run(log, rules, "ingest", inbox)[1]
    assert "1 request(s)" in run(log, rules, "pending")[1] and run(log, rules, "audit")[0] == 0


def test_a_slip_that_comes_round_again_is_dropped_before_it_is_judged(path, tmp_path):
    inbox = str(tmp_path / "inbox")
    k.submit(inbox, "agent:a", "write a note", "notes", {"text": "hi"}, at=T[0])
    k.ingest(path, RULES, inbox, at=T[5])
    k.submit(inbox, "agent:a", "write a note", "notes", {"text": "hi"}, at=T[0])
    report = k.ingest(path, RULES, inbox, accept=lambda s: "we would refuse it now", at=T[6])
    assert report == {"taken": [], "refused": [], "known": 1} and os.listdir(inbox) == []
