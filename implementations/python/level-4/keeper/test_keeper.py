"""Tests for the `keeper` Level-4 primitive."""

import importlib.util
import json
import os
import subprocess
import sys
import threading

import pytest



def _read(path):
    """The text of a file, closed at once (until 29 Nov 2026 the tests left it to the collector)."""
    with open(path) as fh:
        return fh.read()


def _write(path, text):
    """Write a file and close it at once."""
    with open(path, "w") as fh:
        fh.write(text)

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
        assert json.load(fh) == json.loads(_read(path))
    with open(os.path.join(FIXTURE, "fixture-rules.json")) as fh:
        assert json.load(fh) == RULES


def test_shared_vector_after_acting_on_the_fixture(path):
    _, wire = story(path)
    assert k.act(path, RULES, wire, lambda q: {"sent": q["data"]["amount"]}, at=T[4])["ok"]
    assert chain.head(k.load(path)) == _read(os.path.join(FIXTURE, "fixture-head-after-act.txt")).strip()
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
    before = _read(path)
    with pytest.raises(k.KeeperError, match="unknown rule"):
        k.request(path, RULES, "agent:a", "x", "made-up", at=T[0])
    assert _read(path) == before and not os.path.exists(path + ".lock")


def test_the_clock_never_goes_backwards(path):
    k.request(path, RULES, "agent:a", "one", "notes", at="2026-11-22T10:00:09Z")
    k.request(path, RULES, "agent:a", "two", "notes", at="2026-11-22T09:00:00Z")
    whens = [l["entry"]["when"] for l in k.load(path)]
    assert whens == ["2026-11-22T10:00:09Z", "2026-11-22T10:00:09Z"]
    assert k.now(()) [-1] == "Z" and len(k.now(())) == 20


def test_tampering_with_the_file_is_found(path):
    story(path)
    good = _read(path)
    for bad, word in ((good.replace("wire 9000", "wire 90"), "broken link"), (good.replace('"amount": 9000', '"amount": 90'), "broken link")):
        _write(path, bad)
        assert word in k.audit(path, RULES)["reason"]
    data = json.loads(good)
    data["log"] = data["log"][:-1]
    _write(path, json.dumps(data))
    assert "cut" in k.audit(path, RULES)["reason"]
    with pytest.raises(k.KeeperError, match="cut"):
        k.request(path, RULES, "agent:a", "x", "notes", at=T[9])
    _write(path, "not json")
    assert not k.audit(path, RULES)["ok"]
    _write(path, '{"log": [1], "head": "x"}')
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
    _write(path + ".lock", "")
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
    secret = _read(keyfile).strip()
    assert code == 0 and secret not in out
    public = out.split("public key: ")[1].strip()
    _write(rules, json.dumps({"notes": {"approval": False}, "wires": {"approval": True, "approvers": ["person:ana"], "keys": {"person:ana": public}}}))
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
    _write(log, _read(log).replace("wire 9000", "wire 9"))
    assert run(log, rules, "audit")[0] == 1


# ---- checks
CHECK_RULES = json.loads(_read(os.path.join(FIXTURE, "fixture-check-rules.json")))
CHECK_HEAD = _read(os.path.join(FIXTURE, "fixture-check-head.txt")).strip()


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
    _write(rules, json.dumps({"closes": {"approval": True, "approvers": ["person:ana"], "check": True, "checkers": ["person:ana"], "keys": {"person:ana": public}}}))
    run(log, rules, "init")
    rid = run(log, rules, "request", "--as", "agent:a", "--what", "close a task", "--rule", "closes")[1].split()[0]
    assert "not checked" in run(log, rules, "approve", rid, "--as", "person:ana", "--key", keyfile)[1]
    assert "check FAILED, waiting" in run(log, rules, "check", rid, "--as", "person:ana", "--command", "exit 1", "--key", keyfile)[1]
    assert "check passed, waiting" in run(log, rules, "check", rid, "--as", "person:ana", "--command", "exit 0", "--key", keyfile)[1]
    assert run(log, rules, "approve", rid, "--as", "person:ana", "--key", keyfile)[1].split()[1] == "allowed"
    assert run(log, rules, "audit")[0] == 0


# ---- slips: asking from a machine that does not hold the log
SLIP_HEAD = _read(os.path.join(FIXTURE, "fixture-slips-head.txt")).strip() if os.path.exists(os.path.join(FIXTURE, "fixture-slips-head.txt")) else ""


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
    slip = json.loads(_read(os.path.join(inbox, edited[:16] + ".json")))
    slip["data"]["amount"] = 1000000
    _write(os.path.join(inbox, edited[:16] + ".json"), json.dumps(slip))
    _write(os.path.join(inbox, "junk.json"), "not json")
    _write(os.path.join(inbox, "notes.txt"), "left alone")
    report = k.ingest(path, RULES, inbox, accept=lambda s: "we take no notes today" if s["rule"] == "notes" else None, at=T[5])
    reasons = sorted(r["reason"] for r in report["refused"])
    assert len(report["taken"]) == 1 and len(reasons) == 4
    assert any("unknown rule" in r for r in reasons) and any("edited" in r for r in reasons) and "not a slip" in reasons and "we take no notes today" in reasons
    left = sorted(os.listdir(inbox))
    assert "notes.txt" in left and sum(n.endswith(".refused.json") for n in left) == 4 and len(left) == 5
    assert json.loads(_read(os.path.join(inbox, unknown[:16] + ".refused.json")))["reason"].endswith("unknown rule")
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
    _write(bad, '{"log": [], "head": "x"}')
    with pytest.raises(k.KeeperError):
        k.ingest(bad, RULES, inbox, at=T[5])
    assert len(os.listdir(inbox)) == 2


def test_the_slip_commands(tmp_path):
    log, rules, inbox = str(tmp_path / "log.json"), str(tmp_path / "rules.json"), str(tmp_path / "inbox")

    def run(*args):
        r = subprocess.run([sys.executable, os.path.join(HERE, "__init__.py")] + list(args), capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    _write(rules, json.dumps({"notes": {"approval": False}}))
    run(log, rules, "init")
    assert "slip " in run(log, rules, "submit", inbox, "--as", "agent:a", "--what", "write a note", "--rule", "notes", "--data", '{"text": "hi"}')[1]
    assert _read(log).count('"entry"') == 0
    assert "1 taken, 0 refused, 0 already in the log" in run(log, rules, "ingest", inbox)[1]
    assert "1 request(s)" in run(log, rules, "pending")[1] and run(log, rules, "audit")[0] == 0


def test_a_slip_that_comes_round_again_is_dropped_before_it_is_judged(path, tmp_path):
    inbox = str(tmp_path / "inbox")
    k.submit(inbox, "agent:a", "write a note", "notes", {"text": "hi"}, at=T[0])
    k.ingest(path, RULES, inbox, at=T[5])
    k.submit(inbox, "agent:a", "write a note", "notes", {"text": "hi"}, at=T[0])
    report = k.ingest(path, RULES, inbox, accept=lambda s: "we would refuse it now", at=T[6])
    assert report == {"taken": [], "refused": [], "known": 1} and os.listdir(inbox) == []


# ---- Rules proved in Lean (proofs/lean/Uncode/Level4.lean, keeper) ----
# The rules are proved on small models; these tests check this code against them.

def _whens(p):
    return [link["entry"]["when"] for link in k.load(p)]


def _slip_ids(p):
    return [link["entry"]["detail"]["data"]["slip"] for link in k.load(p)
            if link["entry"]["detail"].get("kind") == "request" and isinstance(link["entry"]["detail"].get("data"), dict)
            and "slip" in link["entry"]["detail"]["data"]]


def test_rule_times_never_go_back_whatever_the_clock_says(path):
    # keeper_now_never_before_the_last_record, keeper_times_never_go_back,
    # keeper_now_is_the_clock_when_it_runs_forward
    clocks = [T[3], T[1], T[5], T[0], T[5], T[2], T[9]]
    for i, at in enumerate(clocks):
        k.request(path, RULES, "agent:a", "note %d" % i, "notes", at=at)
    whens = _whens(path)
    assert whens == sorted(whens)
    assert whens == [T[3], T[3], T[5], T[5], T[5], T[5], T[9]]
    assert k.audit(path, RULES)["ok"]


def test_rule_ingest_takes_every_slip_once_and_only_appends(path, tmp_path):
    # keeper_ingest_only_appends, keeper_ingest_takes_every_slip, keeper_ingest_adds_nothing_else,
    # keeper_ingest_takes_no_slip_twice, keeper_ingest_again_changes_nothing
    inbox = str(tmp_path / "inbox")
    k.request(path, RULES, "agent:a", "first", "notes", at=T[0])
    before = k.load(path)
    ids = [k.submit(inbox, "agent:b", "ask %d" % i, "notes", {"n": i}, at=T[1]) for i in range(5)]
    k.submit(inbox, "agent:b", "ask 2", "notes", {"n": 2}, at=T[1])  # the same slip again: one file
    report = k.ingest(path, RULES, inbox, at=T[2])
    after = k.load(path)
    assert after[:len(before)] == before
    assert sorted(_slip_ids(path)) == sorted(ids) and len(report["taken"]) == 5
    # the same slips come round again, as after a merge
    for i in range(5):
        k.submit(inbox, "agent:b", "ask %d" % i, "notes", {"n": i}, at=T[1])
    again = k.ingest(path, RULES, inbox, at=T[3])
    assert k.load(path) == after and again["known"] == 5 and again["taken"] == [] and again["refused"] == []


def test_rule_slips_can_arrive_in_pieces(tmp_path):
    # keeper_ingest_in_pieces: two inboxes one after the other, or both together.
    runs = []

    def run(pieces):
        runs.append(1)
        p = str(tmp_path / ("log-%d.json" % len(runs)))
        k.init(p)
        for n, piece in enumerate(pieces):
            inbox = str(tmp_path / ("inbox-%d-%d" % (len(runs), n)))
            for i in piece:
                k.submit(inbox, "agent:b", "ask %d" % i, "notes", {"n": i}, at=T[1])
            k.ingest(p, RULES, inbox, at=T[2])
        return sorted(_slip_ids(p))

    assert run([[0, 1, 2, 3]]) == run([[0, 1], [2, 3]]) == run([[0, 1, 2], [1, 2, 3]])


def test_two_keepers_on_one_inbox_do_not_trip_over_each_other(path, tmp_path):
    # Found by reading: a second ingest that finds a slip already taken, and its file already
    # removed by the first, crashed. Here the second keeper runs in the middle of the first.
    inbox = str(tmp_path / "inbox")
    for i in range(3):
        k.submit(inbox, "agent:b", "ask %d" % i, "notes", {"n": i}, at=T[1])
    ran = []

    def accept(slip):
        if not ran:
            ran.append(k.ingest(path, RULES, inbox, at=T[2]))
        return None

    outer = k.ingest(path, RULES, inbox, accept, at=T[3])
    assert len(ran[0]["taken"]) == 3
    assert outer["taken"] == [] and outer["refused"] == [] and outer["known"] == 3
    assert len(_slip_ids(path)) == 3 and k.audit(path, RULES)["ok"]


def test_rule_the_effect_runs_at_most_once(path):
    # keeper_effect_runs_at_most_once, keeper_started_is_not_run_again,
    # keeper_a_death_leaves_it_started, keeper_done_means_the_effect_ran
    runs = []
    rid = k.request(path, RULES, "agent:a", "note", "notes", at=T[0])

    def dies(q):
        runs.append(1)
        raise KeyboardInterrupt  # the process is stopped while the effect runs

    with pytest.raises(KeyboardInterrupt):
        k.act(path, RULES, rid, dies, at=T[1])
    assert k.find(path, RULES, rid)["status"] == "started"
    for _ in range(3):
        with pytest.raises(k.KeeperError, match="will not be run again"):
            k.act(path, RULES, rid, lambda q: runs.append(1), at=T[2])
    assert runs == [1] and k.find(path, RULES, rid)["status"] == "started"
    assert k.resolve(path, RULES, rid, "person:ana", done="it was sent", at=T[3])["status"] == "done"
    with pytest.raises(k.KeeperError):
        k.act(path, RULES, rid, lambda q: runs.append(1), at=T[4])
    assert runs == [1]


# keeper_only_a_death_leaves_it_started
def test_a_result_that_cannot_be_recorded_does_not_leave_the_request_started(path):
    # Found by reading: the effect ran and succeeded, its result could not be written to the
    # log, and the request stayed "started" as if the process had died.
    rid = k.request(path, RULES, "agent:a", "note", "notes", at=T[0])
    out = k.act(path, RULES, rid, lambda q: {1, 2, 3}, at=T[1])
    assert out["ok"] is True
    assert k.find(path, RULES, rid)["status"] == "done"
    assert k.audit(path, RULES)["ok"]


def test_an_effect_that_hands_back_a_coroutine_is_a_failure_not_a_done(path):
    # Found by reading: act is not async. A coroutine handed back has not run.
    ran = []

    async def effect(q):
        ran.append(1)

    rid = k.request(path, RULES, "agent:a", "note", "notes", at=T[0])
    out = k.act(path, RULES, rid, effect, at=T[1])
    assert out["ok"] is False and "async" in out["reason"]
    assert ran == [] and k.find(path, RULES, rid)["status"] == "failed"


def test_a_log_that_cannot_be_locked_says_why(tmp_path):
    # Found by reading: a folder that does not exist was reported as "locked by another writer"
    # (after the full wait) or as a bare OSError.
    missing = str(tmp_path / "no-such-folder" / "log.json")
    with pytest.raises(k.KeeperError) as err:
        k.update(missing, lambda log: log, wait=0.2)
    assert "locked by another writer" not in str(err.value)


def test_rule_writers_at_once_lose_no_update(path):
    # keeper_lock_loses_no_update: every writer who finished has its record in the file.
    done = []

    def writer(n):
        for i in range(5):
            k.request(path, RULES, "agent:%d" % n, "note %d %d" % (n, i), "notes")
            done.append(1)

    threads = [threading.Thread(target=writer, args=(n,)) for n in range(4)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert len(done) == 20 and len(k.load(path)) == 20 and k.audit(path, RULES)["ok"]
    assert not os.path.exists(path + ".lock")


# ---- acting with several tries (keeper_tries_stay_within_the_limit and the three rules beside it) ----
def _flaky(fail_times, calls):
    def effect(q):
        calls.append(1)
        if len(calls) <= fail_times:
            raise RuntimeError("try %d failed" % len(calls))
        return {"sent": len(calls)}
    return effect


def test_rule_tries_stay_within_the_limit_and_the_first_success_ends_them(path):
    # keeper_tries_stay_within_the_limit, keeper_first_success_ends_the_tries
    for fail_times, attempts, want_calls, want_ok in ((0, 3, 1, True), (2, 3, 3, True), (5, 3, 3, False), (5, 1, 1, False)):
        calls = []
        rid = k.request(path, RULES, "agent:a", "note %d %d" % (fail_times, attempts), "notes")
        out = k.act(path, RULES, rid, _flaky(fail_times, calls), attempts=attempts)
        assert (len(calls), out["ok"]) == (want_calls, want_ok)
        assert k.find(path, RULES, rid)["status"] == ("done" if want_ok else "failed")
        # whatever is asked afterwards, the effect is not attempted again
        with pytest.raises(k.KeeperError):
            k.act(path, RULES, rid, _flaky(0, calls), attempts=9)
        assert len(calls) == want_calls
    assert k.audit(path, RULES)["ok"]


def test_rule_failed_means_every_try_failed_and_the_log_says_how_many(path):
    # keeper_failed_means_every_try_failed
    calls = []
    rid = k.request(path, RULES, "agent:a", "note", "notes", at=T[0])
    out = k.act(path, RULES, rid, _flaky(9, calls), at=T[1], attempts=4)
    assert out == {"ok": False, "reason": "try 4 failed (after 4 attempts)", "attempts": 4} and len(calls) == 4
    assert k.find(path, RULES, rid)["status"] == "failed"


def test_rule_one_try_is_act_as_it_was(tmp_path):
    # keeper_one_try_is_act: the same log, to the last stamp, with attempts=1 and without it.
    heads = []
    for kwargs in ({}, {"attempts": 1}, {"attempts": 0}, {"attempts": -3}, {"attempts": float("nan")}, {"attempts": None}):
        p = str(tmp_path / ("log-%d.json" % len(heads)))
        k.init(p)
        calls = []
        a = k.request(p, RULES, "agent:a", "works", "notes", at=T[0])
        assert k.act(p, RULES, a, _flaky(0, calls), at=T[1], **kwargs) == {"ok": True, "result": {"sent": 1}}
        b = k.request(p, RULES, "agent:a", "fails", "notes", at=T[2])
        assert k.act(p, RULES, b, _flaky(9, calls), at=T[3], **kwargs) == {"ok": False, "reason": "try 2 failed"}
        assert len(calls) == 2
        heads.append(chain.head(k.load(p)))
    assert len(set(heads)) == 1


def test_a_death_during_the_tries_leaves_it_started_and_it_is_not_tried_again(path):
    # keeper_a_death_leaves_it_started, with tries
    calls = []
    rid = k.request(path, RULES, "agent:a", "note", "notes", at=T[0])

    def effect(q):
        calls.append(1)
        if len(calls) == 2:
            raise KeyboardInterrupt  # the process is stopped during the second try
        raise RuntimeError("no")

    with pytest.raises(KeyboardInterrupt):
        k.act(path, RULES, rid, effect, at=T[1], attempts=5)
    assert k.find(path, RULES, rid)["status"] == "started" and len(calls) == 2
    with pytest.raises(k.KeeperError, match="will not be run again"):
        k.act(path, RULES, rid, effect, at=T[2], attempts=5)
    assert len(calls) == 2


def test_the_wait_between_tries_is_kept(path):
    import time
    calls = []
    rid = k.request(path, RULES, "agent:a", "note", "notes")
    began = time.monotonic()
    out = k.act(path, RULES, rid, _flaky(2, calls), attempts=3, wait_ms=40)
    assert out["ok"] and out["attempts"] == 3 and time.monotonic() - began >= 0.075


# ---- found by the third outside use (25 Nov 2026) ----
_STARTER = """
import importlib.util, sys
spec = importlib.util.spec_from_file_location("keeper_module", sys.argv[1])
k = importlib.util.module_from_spec(spec); spec.loader.exec_module(k)
path, who = sys.argv[2], sys.argv[3]
k.open_log(path)
for i in range(3):
    print(k.request(path, {"notes": {"approval": False}}, who, "note %d" % i, "notes"), flush=True)
"""


def test_programs_starting_together_share_one_log_and_lose_nothing(tmp_path):
    """Until 25 Nov 2026: "create the log if it is missing" from two programs at once crashed one of
    them in every round tried, and once left an acknowledged request out of the log."""
    for round_ in range(6):
        p = str(tmp_path / f"log{round_}.json")
        procs = [subprocess.Popen([sys.executable, "-B", "-c", _STARTER, os.path.join(HERE, "__init__.py"), p, f"agent:{i}"],
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for i in range(6)]
        outs = [pr.communicate(timeout=60) for pr in procs]
        assert [pr.returncode for pr in procs] == [0] * 6, [e for _, e in outs if e]
        acknowledged = sorted(line for out, _ in outs for line in out.split())
        assert len(acknowledged) == 18
        assert sorted(q["id"] for q in k.requests(p, RULES)) == acknowledged
        assert k.audit(p, RULES)["ok"]
        assert sorted(os.listdir(tmp_path)) == sorted(f"log{i}.json" for i in range(round_ + 1))  # nothing left beside the logs


def test_open_log_creates_once_and_never_replaces(path):
    rid = k.request(path, RULES, "agent:a", "note", "notes", at=T[0])
    assert k.open_log(path) is False
    assert [q["id"] for q in k.requests(path, RULES)] == [rid]
    with pytest.raises(k.KeeperError, match="never started over"):
        k.init(path)
    fresh = path + ".fresh"
    assert k.open_log(fresh) is True and k.load(fresh) == ()
    with open(path + ".bad", "w") as fh:
        fh.write("not a log")
    with pytest.raises(k.KeeperError, match="cannot read a log"):
        k.open_log(path + ".bad")
    assert _read(path + ".bad") == "not a log"


def test_resolve_must_be_told_done_or_failed_by_name(path):
    """Until 25 Nov 2026 resolve(path, rules, id, who, "failed") recorded the request as done."""
    rid = k.request(path, RULES, "agent:a", "note", "notes", at=T[0])
    k.update(path, lambda log: k.gate.start(RULES, log, rid, T[1]))
    with pytest.raises(TypeError):
        k.resolve(path, RULES, rid, "person:ops", "failed")
    assert k.find(path, RULES, rid)["status"] == "started"
    assert k.resolve(path, RULES, rid, "person:ops", failed="it never landed")["status"] == "failed"


def _dead_pid():
    child = subprocess.Popen([sys.executable, "-c", "pass"])
    child.wait()
    return child.pid


def test_a_lock_says_who_holds_it(path):
    seen = []
    k.update(path, lambda log: seen.append(k.lock_owner(path)) or log)
    assert seen[0]["pid"] == os.getpid() and seen[0]["alive"] is True and seen[0]["at"].endswith("Z")
    assert k.lock_owner(path) is None and not os.path.exists(path + ".lock")


def test_a_lock_left_by_a_dead_writer_is_reported_at_once_and_can_be_cleared(path):
    import socket
    import time
    with open(path + ".lock", "w") as fh:
        json.dump({"pid": _dead_pid(), "host": socket.gethostname(), "at": T[0]}, fh)
    start = time.monotonic()
    with pytest.raises(k.KeeperError, match="locked by another writer.*no longer running"):
        k.request(path, RULES, "agent:a", "note", "notes")
    assert time.monotonic() - start < 2  # not the five seconds of waiting for a writer that is gone
    assert os.path.exists(path + ".lock")  # reported, not broken by itself
    assert k.clear_dead_lock(path) is True and k.clear_dead_lock(path) is False
    assert k.request(path, RULES, "agent:a", "note", "notes")
    assert sorted(os.listdir(os.path.dirname(path))) == ["log.json"]


def test_a_lock_that_may_be_alive_is_never_cleared(path):
    import socket
    for holder in ("", json.dumps({"pid": os.getpid(), "host": socket.gethostname()}),
                   json.dumps({"pid": _dead_pid(), "host": "another-machine"}), json.dumps({"pid": "7", "host": 3})):
        with open(path + ".lock", "w") as fh:
            fh.write(holder)
        assert k.clear_dead_lock(path) is False and os.path.exists(path + ".lock")
        with pytest.raises(k.KeeperError, match="locked by another writer; if none is running"):
            k.update(path, lambda log: log, wait=0.2)
    os.remove(path + ".lock")


def test_whoever_asked_cannot_resolve_its_own_request(path):
    """Until 25 Nov 2026 a program could call its own stuck request failed, or done, and move on."""
    rid = k.request(path, RULES, "agent:a", "note", "notes", at=T[0])
    k.update(path, lambda log: k.gate.start(RULES, log, rid, T[1]))
    with pytest.raises(k.KeeperError, match="self resolve"):
        k.resolve(path, RULES, rid, "agent:a", failed="it did not land")
    assert k.find(path, RULES, rid)["status"] == "started"
    assert k.resolve(path, RULES, rid, "person:ops", failed="it did not land")["status"] == "failed"


def test_a_lock_left_by_a_writer_killed_but_not_yet_collected_is_dead(path):
    """Until 29 Nov 2026 a killed writer whose parent had not collected it (a zombie) counted as alive:
    its lock was never cleared and every other writer waited for ever."""
    import signal
    import socket
    import time
    if not os.path.exists("/proc/self/stat"):
        pytest.skip("no /proc here")
    child = subprocess.Popen(["sleep", "30"])
    child.send_signal(signal.SIGKILL)
    time.sleep(0.2)  # ended, not collected: a zombie
    try:
        with open(path + ".lock", "w") as fh:
            json.dump({"pid": child.pid, "host": socket.gethostname(), "at": T[0]}, fh)
        assert k.lock_owner(path)["alive"] is False
        assert k.clear_dead_lock(path) is True
    finally:
        child.wait()


def test_a_lock_never_appears_without_its_owner_and_leftovers_of_the_dead_are_swept(path):
    """Until 29 Nov 2026 the lock was made empty and its owner written after: a writer killed in
    between left a lock that said nobody, and nothing could clear it. And a clearer killed in the
    middle left its own file, which stopped every clearing after it."""
    import socket
    dead, me = _dead_pid(), os.getpid()
    folder = os.path.dirname(path)
    strays = [path + ".lock.%d.abcdef12" % dead, path + ".lock.clearing.%d.12abcdef" % dead]
    mine = path + ".lock.%d.0badc0de" % me
    for f in strays + [mine]:
        _write(f, "{}")
    with open(path + ".lock.clearing", "w") as fh:  # a clearer that was killed
        json.dump({"pid": dead, "host": socket.gethostname(), "at": T[0]}, fh)
    with open(path + ".lock", "w") as fh:
        json.dump({"pid": dead, "host": socket.gethostname(), "at": T[0]}, fh)
    assert k.clear_dead_lock(path) is True
    assert sorted(os.listdir(folder)) == sorted(["log.json", os.path.basename(mine)])  # a live writer's own file stays
    os.remove(mine)
    seen = []
    k.update(path, lambda log: seen.append(_read(path + ".lock")) or log)
    assert json.loads(seen[0])["pid"] == me and sorted(os.listdir(folder)) == ["log.json"]


def test_every_copy_of_the_keeper_raises_the_same_error():
    """Until 29 Nov 2026 the toolbox's and the kept machine's copies of the keeper each had their own
    KeeperError, so `except keeper.KeeperError` missed an error raised through another brick."""
    spec = importlib.util.spec_from_file_location("another_keeper_copy", os.path.join(HERE, "__init__.py"))
    other = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(other)
    assert other is not k and other.KeeperError is k.KeeperError
    with pytest.raises(k.KeeperError):
        other.load("/no/such/log.json")


# ---- running: was untested in every language until 29 Nov 2026 ----

def _marker(path, rid):
    return f"{path}.running.{rid[:16]}"


def test_running_is_true_only_while_this_process_carries_the_request_out(path):
    rid = k.request(path, RULES, "agent:a", "write a note", "notes", at=T[0])
    assert k.running(path, rid) is False
    seen = []
    k.act(path, RULES, rid, lambda q: seen.append(k.running(path, rid)) or "ok", at=T[1])
    assert seen == [True]
    assert k.running(path, rid) is False and not os.path.exists(_marker(path, rid))
    assert k.running(path, rid[:8], RULES) is False  # by a prefix, with the rules


def test_running_is_false_for_a_dead_process_and_clears_its_marker(path):
    rid = k.request(path, RULES, "agent:a", "write a note", "notes", at=T[0])
    child = subprocess.Popen([sys.executable, "-c", "pass"])
    child.wait()  # gone, and reaped
    import socket
    _write(_marker(path, rid), json.dumps({"pid": child.pid, "host": socket.gethostname(), "at": T[1]}))
    assert k.running(path, rid) is False
    assert not os.path.exists(_marker(path, rid))


def test_running_cannot_tell_for_another_machine(path):
    rid = k.request(path, RULES, "agent:a", "write a note", "notes", at=T[0])
    _write(_marker(path, rid), json.dumps({"pid": 12345, "host": "another-machine.invalid", "at": T[1]}))
    assert k.running(path, rid) is None
    assert os.path.exists(_marker(path, rid))  # not its to remove


def test_save_writes_what_load_reads(path):
    k.request(path, RULES, "agent:a", "write a note", "notes", at=T[0])
    log = k.load(path)
    other = path + ".copy.json"
    k.save(other, log)
    assert k.load(other) == log


def test_the_running_marker_is_there_before_start_is_saved(path, monkeypatch):
    """Added 29 Nov 2026: act saved "start" and only then made the marker that says which live process
    runs the request, so in between another program saw a started request no live process ran, and
    stuck() called a person (a toolbox test failed once so on a busy machine). Now the marker is made
    first: when it is made, the saved log does not say started yet."""
    rid = k.request(path, RULES, "agent:a", "write a note", "notes", at=T[0])
    seen = []
    real = k._take

    def take(file):
        if ".running." in file:
            seen.append(k.find(path, RULES, rid)["status"])
        return real(file)

    monkeypatch.setattr(k, "_take", take)
    k.act(path, RULES, rid, lambda q: "ok", at=T[1])
    assert seen[-1] == "allowed", seen
    assert k.find(path, RULES, rid)["status"] == "done" and k.running(path, rid) is False


def test_links_in_the_inbox_are_not_written_through_or_read(tmp_path):
    """Added 29 Nov 2026: an inbox writer (an agent) who put a link at the name of a refused note,
    or of a slip about to be written, had the keeper's owner's file it pointed to overwritten."""
    victim = tmp_path / "victim.txt"
    victim.write_text("the owner's file\n")
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    log = str(tmp_path / "log.json")
    k.init(log)
    (inbox / "aaaa.json").write_text("not a slip")
    os.symlink(victim, inbox / "aaaa.refused.json")
    (inbox / "bbbb.json").symlink_to(victim)  # a link where a slip would be: not read
    report = k.ingest(log, RULES, str(inbox))
    assert victim.read_text() == "the owner's file\n"
    assert [r["reason"] for r in report["refused"]] == ["not a slip"]
    assert not os.path.islink(inbox / "aaaa.refused.json")
    # submit: a link already at the slip's name is replaced, not written through
    probe = tmp_path / "probe"
    sid = k.submit(str(probe), "agent:a", "write a note", "notes", {"text": "hi"}, at=T[0])
    os.symlink(victim, inbox / (sid[:16] + ".json"))
    assert k.submit(str(inbox), "agent:a", "write a note", "notes", {"text": "hi"}, at=T[0]) == sid
    assert victim.read_text() == "the owner's file\n"
    assert not os.path.islink(inbox / (sid[:16] + ".json"))


def test_a_save_does_not_write_through_a_link_and_a_dead_writers_file_is_swept(path, tmp_path):
    """Added 29 Nov 2026: the save went through a fixed <log>.tmp, so a link put there by someone
    who could write to the log's folder had the file it pointed to overwritten."""
    victim = tmp_path / "victim.txt"
    victim.write_text("the owner's file\n")
    os.symlink(victim, path + ".tmp")
    k.request(path, RULES, "agent:a", "write a note", "notes", at=T[0])
    assert victim.read_text() == "the owner's file\n" and len(k.requests(path, RULES)) == 1
    dead = subprocess.Popen([sys.executable, "-c", "pass"])
    dead.wait()
    left = f"{path}.tmp.{dead.pid}.abcdef12"
    open(left, "w").close()
    k.clear_dead_lock(path)  # sweeps what dead writers left
    assert not os.path.exists(left)


def test_a_lone_surrogate_is_kept_and_checks_out(path):
    # Found by scripts/hash_diff.py (29 Nov 2026): a request whose text held a lone surrogate (a JSON
    # escape such as backslash-u-d800 gives one) could not be written, so the request failed. It is now
    # written as that escape, and the log checks out in Python as in TypeScript and Go.
    k.request(path, RULES, "agent:a", "note A1\ud800", "notes", at=T[0])
    assert [q["what"] for q in k.requests(path, RULES)] == ["note A1\ud800"]
    assert k.audit(path, RULES)["ok"]
