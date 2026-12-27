"""Tests for the `keeper` Level-4 primitive."""

import enum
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
    with pytest.raises(k.KeeperError, match=r"never started over \(open_log goes on with it\)"):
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


def test_a_number_that_has_a_name_is_kept_as_the_number_and_the_log_goes_on(path):
    # 24 Dec 2026: the seal was made over the name, "Level.HIGH", and the file held 3. The call was
    # answered as done and from then on the log did not check out.
    class Level(int, enum.Enum):
        HIGH = 3

    rid = k.request(path, RULES, "agent:a", "set the level", "notes", {"level": Level.HIGH}, at=T[0])
    assert k.act(path, RULES, rid, lambda q: {"level": Level.HIGH}, at=T[1])["ok"]
    k.request(path, RULES, "agent:a", "and the log goes on", "notes", at=T[2])
    assert k.audit(path, RULES)["ok"] and k.find(path, RULES, rid)["data"] == {"level": 3}
    assert k.load(path)[2]["entry"]["detail"]["result"] == {"level": 3}


class _Mute(Exception):
    def __str__(self):
        raise RuntimeError("no words")


@pytest.mark.parametrize("effect, status, kept", [
    (lambda q: "caf\udce9.txt", "done", {"result_not_recorded": "text that is not valid Unicode cannot be kept in a log"}),
    (lambda q: {"files": [{"caf\udce9.txt": 1}]}, "done", {"result_not_recorded": "text that is not valid Unicode cannot be kept in a log"}),
    (lambda q: _throw(ValueError("no file caf\udce9.txt")), "failed", "no file caf\ufffd.txt"),
    (lambda q: _throw(_Mute()), "failed", "_Mute"),
])
def test_an_outcome_in_text_no_record_takes_is_recorded_all_the_same(path, effect, status, kept):
    # 24 Dec 2026: only a death leaves a request started. A file name that is not UTF-8 did too: the
    # effect had ended, and act raised "the effect ran and its outcome is not recorded".
    rid = k.request(path, RULES, "agent:a", "list files", "notes", at=T[0])
    out = k.act(path, RULES, rid, effect, at=T[1])
    detail = k.load(path)[-1]["entry"]["detail"]
    assert out["ok"] is (status == "done") and k.find(path, RULES, rid)["status"] == status
    assert detail.get("result", detail.get("reason")) == kept and k.audit(path, RULES)["ok"]


def _throw(err):
    raise err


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


def test_the_resolve_command(tmp_path):
    log, rules = str(tmp_path / "log.json"), str(tmp_path / "rules.json")
    _write(rules, json.dumps({"notes": {"approval": False}}))

    def run(*args):
        r = subprocess.run([sys.executable, os.path.join(HERE, "__init__.py"), log, rules] + list(args), capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    run("init")
    a, b = (run("request", "--as", "agent:a", "--what", what, "--rule", "notes")[1].split()[0] for what in ("pay", "send"))
    assert "only a started one" in run("resolve", a, "--as", "person:ana", "--done", "x")[1]
    assert run("start", a)[0] == 0 and run("start", b)[0] == 0
    # done under another name than the asker's would be written as the asker's word
    for args in (("done", a, "--result", "1"), ("fail", a, "--reason", "no")):
        code, out = run(*args, "--as", "person:ana")
        assert code == 1 and "use resolve" in out
    for args in ((), ("--done", "x", "--failed", "y"), ("--done",)):
        code, out = run("resolve", a, "--as", "person:ana", *args)
        assert code == 1 and "refused" in out
    assert "self resolve" in run("resolve", a, "--as", "agent:a", "--done", "x")[1]
    assert run("resolve", a, "--as", "person:ana", "--done", "receipt 71") == (0, f"{a} done, resolved by person:ana\n")
    assert run("resolve", b, "--as", "person:ana", "--failed", "never arrived") == (0, f"{b} failed, resolved by person:ana\n")
    ends = [link["entry"]["detail"] for link in json.loads(_read(log))["log"][-2:]]
    assert ends[0]["result"] == {"resolved_by": "person:ana", "found": "receipt 71"}
    assert ends[1]["reason"] == "resolved by person:ana: never arrived" and run("audit")[0] == 0
    # the asker may still give its own name, with the options before the id or after it
    c, d = (run("request", "--as", "agent:a", "--what", what, "--rule", "notes")[1].split()[0] for what in ("write", "print"))
    assert run("start", c, "--as", "agent:a")[0] == 0 and run("start", "--as", "agent:a", d)[0] == 0
    assert run("done", "--result", "1", c, "--as", "agent:a") == (0, f"{c} done\n")
    assert run("fail", "--reason", "no paper", d, "--as", "agent:a") == (0, f"{d} failed\n")


def test_the_command_shows_what_is_asked_and_a_person_resolves_with_it(tmp_path):
    log, rules = str(tmp_path / "log.json"), str(tmp_path / "rules.json")
    table = {"money": {"approval": True, "approvers": ["person:ana"]}}
    _write(rules, json.dumps(table))

    def run(*args):
        r = subprocess.run([sys.executable, "-B", os.path.join(HERE, "__init__.py"), log, rules] + list(args), capture_output=True, text=True,
                           encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        return r.returncode, r.stdout + r.stderr

    k.init(log)
    small = k.request(log, table, "agent:a", "send_money", "money", {"tool": "send_money", "args": {"to": "José", "amount": 10}, "key": "a"})
    k.request(log, table, "agent:a", "send_money", "money", {"tool": "send_money", "args": {"to": "eve\u202e\x9b2K", "amount": 9999}, "key": "b"})
    lines = run("pending")[1].splitlines()
    assert "send_money" in lines[0] and '"to": "José"' in lines[1] and '"amount": 10' in lines[1]
    assert '"amount": 9999' in lines[3] and "\\u202e" in lines[3] and "\\u009b" in lines[3] and "\u202e" not in lines[3]  # shown, not obeyed
    k.answer(log, table, "approve", small, "person:ana")
    assert run("resolve", small, "--as", "person:ana", "--done", "paid")[0] == 1                      # not started: nothing to resolve
    table["open"] = {"approval": True}                                                                # anyone else may approve, under any name
    _write(rules, json.dumps(table))
    k.answer(log, table, "approve", k.request(log, table, "agent:a", "note", "open"), "person:b\x1b[2J")
    assert "approved by person:b\\u001b[2J" in run("pending")[1] and "\x1b" not in run("requests")[1]
    assert run("start", small)[0] == 0
    assert "self resolve" in run("resolve", small, "--as", "agent:a", "--done", "paid")[1]
    assert run("resolve", small, "--as", "person:ana")[0] == 1                                        # it must say how it ended
    assert run("resolve", small, "--as", "person:ana", "--done", "seen at the bank") == (0, f"{small[:12]} done, resolved by person:ana\n")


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


def test_only_true_is_a_check_that_passed(path):
    """A checker that gives back a text, a count or nothing has not said that it passed."""
    rid = k.request(path, CHECK_RULES, "agent:a", "close a task", "closes", at=T[0])
    for said in ("no", "failed", 1, [False], {"exit": 1}, None):
        assert k.check(path, CHECK_RULES, rid, "person:ana", lambda q: (said, "x"), SK, at=T[1])["checked"] is False, said
    with pytest.raises(k.KeeperError, match="not checked"):
        k.answer(path, CHECK_RULES, "approve", rid, "person:ana", SK, at=T[2])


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


def test_a_log_that_is_not_a_list_or_not_json_is_not_read(path):
    """Until 24 Dec 2026 {} and "" were read as a log of no records, and a NaN beside the log was passed over."""
    empty = '"head": "' + "0" * 64 + '"}'
    for text in ('{"log": {}, ', '{"log": "", ', '{"note": NaN, "log": [], ', '{"note": Infinity, "log": [], '):
        with open(path, "w") as fh:
            fh.write(text + empty)
        with pytest.raises(k.KeeperError, match="cannot read a log"):
            k.load(path)
    with open(path, "w") as fh:
        fh.write('{"note": 1, "log": [], ' + empty)
    assert k.load(path) == ()


def test_resolve_must_be_told_done_or_failed_by_name(path):
    """Until 25 Nov 2026 resolve(path, rules, id, who, "failed") recorded the request as done."""
    rid = k.request(path, RULES, "agent:a", "note", "notes", at=T[0])
    k.update(path, lambda log: k.gate.start(RULES, log, rid, T[1]))
    with pytest.raises(TypeError):
        k.resolve(path, RULES, rid, "person:ops", "failed")
    for how in ({}, {"done": "seen at the bank", "failed": "it never landed"}):  # exactly one of the two
        with pytest.raises(k.KeeperError, match="say how it ended"):
            k.resolve(path, RULES, rid, "person:ops", **how)
    assert k.find(path, RULES, rid)["status"] == "started"
    assert k.resolve(path, RULES, rid, "person:ops", failed="it never landed")["status"] == "failed"


def test_the_start_of_an_id_that_fits_two_requests_names_neither(path):
    """The data 3015666 was searched for (a few seconds of tries), so that both ids start with
    fbcf12. Whoever asks picks the data, so a start of 6 characters must never pick one of them."""
    first = k.request(path, RULES, "agent:a", "note", "notes", {"n": 0}, at=T[0])
    second = k.request(path, RULES, "agent:a", "note", "notes", {"n": 3015666}, at=T[1])
    assert first[:6] == second[:6] == "fbcf12" and first[:7] != second[:7]
    before = _read(path)
    with pytest.raises(k.KeeperError, match="more than one request starts with"):
        k.find(path, RULES, first[:6])
    with pytest.raises(k.KeeperError, match="more than one request starts with"):
        k.act(path, RULES, first[:6], lambda q: "ran", at=T[2])
    assert _read(path) == before
    assert [k.find(path, RULES, rid[:7])["id"] for rid in (first, second)] == [first, second]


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
    its lock was never cleared and every other writer waited for ever. Until 24 Dec 2026 this was so
    still on a system without /proc (a Mac), and this test was skipped there."""
    import signal
    import socket
    import time
    if not os.path.exists("/proc/self/stat") and not os.path.exists("/bin/ps"):
        pytest.skip("neither /proc nor ps here")
    child = subprocess.Popen(["sleep", "30"])
    child.send_signal(signal.SIGKILL)
    time.sleep(0.2)  # ended, not collected: a zombie
    try:
        with open(path + ".lock", "w") as fh:
            json.dump({"pid": child.pid, "host": socket.gethostname(), "at": T[0]}, fh)
        assert k.lock_owner(path)["alive"] is False
        with pytest.raises(k.KeeperError, match="no longer running"):  # a writer that waits is told so
            k.update(path, lambda log: log, wait=0.1)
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
    # (6 Dec 2026: the names were <log>.lock.<pid>.<hex>, and this test asserted that such a file
    # is swept when the pid is not running here. That was the fault: the name did not say where
    # the file was made. A writer's own file now ends in a tag of its host and pid namespace.)
    strays = [path + ".lock.%d.abcdef12.%s" % (dead, _tag_here()), path + ".lock.clearing.%d.12abcdef.%s" % (dead, _tag_here())]
    mine = path + ".lock.%d.0badc0de.%s" % (me, _tag_here())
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
    left = f"{path}.tmp.{dead.pid}.abcdef12.{_tag_here()}"  # (6 Dec 2026: the name now ends in the tag of where it was made)
    open(left, "w").close()
    k.clear_dead_lock(path)  # sweeps what dead writers left
    assert not os.path.exists(left)


def test_text_that_is_not_valid_unicode_is_refused_with_a_keeper_error(path):
    # Found by scripts/hash_diff.py (29 Nov 2026): a request whose text held a lone surrogate (a JSON
    # escape such as backslash-u-d800 gives one) could not be written, so the request failed. It was
    # then written as that escape.
    # (6 Dec 2026: this test was "a lone surrogate is kept and checks out". The record brick now
    # refuses such text when a record is made, so the keeper no longer keeps it: what the keeper
    # owes is that the refusal comes out as a KeeperError and nothing is written.)
    with pytest.raises(k.KeeperError, match="not valid Unicode"):
        k.request(path, RULES, "agent:a", "note A1\ud800", "notes", at=T[0])
    assert k.requests(path, RULES) == [] and sorted(os.listdir(os.path.dirname(path))) == ["log.json"]


# ---- 6 Dec 2026: the faults a review of the keeper reproduced, one test or more for each ----

import socket
import stat


def _deep(levels):
    value = 1
    for _ in range(levels):
        value = [value]
    return value


def _beside(path):
    return sorted(os.listdir(os.path.dirname(path)))


def _ns_here():
    """The pid namespace of this process as the system names it, "" where it does not."""
    try:
        return os.readlink("/proc/self/ns/pid")
    except OSError:
        return ""


def _tag_here():
    """The tag a writer's own file ends in: the same rule in the three languages."""
    import hashlib
    return hashlib.sha256((socket.gethostname() + "\n" + _ns_here()).encode()).hexdigest()[:8]


def _first_thread_state(pid):
    try:
        return _read("/proc/%d/stat" % pid).rsplit(")", 1)[1].split()[0]
    except (OSError, IndexError):
        return ""


def _other_owner(file, pid=None, token="another-holder", ns=None):
    """An owner file as another live holder would have written it."""
    _write(file, json.dumps({"pid": pid or os.getpid(), "host": socket.gethostname(), "at": T[0],
                             "ns": _ns_here() if ns is None else ns, "token": token}))


class _Clock:
    """A clock for the keeper that moves only when the keeper sleeps, so a test that is about
    waiting does not wait and does not depend on how fast the machine is."""

    def __init__(self, on_sleep=None):
        self.t, self.on_sleep = 1000.0, on_sleep

    def monotonic(self):
        return self.t

    def sleep(self, seconds):
        self.t += seconds
        if self.on_sleep:
            self.on_sleep(self.t - 1000.0)


BAD_VALUES = [(float("nan"), "NaN or infinite"), (float("inf"), "NaN or infinite"), (float("-inf"), "NaN or infinite"),
              (2 ** 53, "whole number beyond"), (-(2 ** 53), "whole number beyond"), (2 ** 63 + 1, "whole number beyond"),
              (1e300, "whole number beyond"), (_deep(101), "nested more than 100")]


def test_values_another_language_cannot_read_are_refused_before_anything_is_written(path, tmp_path):
    """K3. Until 6 Dec 2026 Python wrote NaN, Infinity and whole numbers beyond 2^53 - 1, and
    TypeScript and Go then called the log unreadable or cut."""
    rules = {"c": {"approval": False, "check": True, "checkers": ["bot:ci"]}, **RULES}
    rid = k.request(path, rules, "agent:a", "note", "notes", at=T[0])
    k.update(path, lambda log: k.gate.start(rules, log, rid, T[1]))
    wire = k.request(path, rules, "agent:a", "x", "c", at=T[2])
    before = _read(path)
    for bad, words in BAD_VALUES:
        for value in (bad, {"deep": [bad]}):
            with pytest.raises(k.KeeperError, match=words):
                k.request(path, rules, "agent:a", "note", "notes", value, at=T[3])
            with pytest.raises(k.KeeperError, match=words):
                k.resolve(path, rules, rid, "person:ops", done=value, at=T[3])
            with pytest.raises(k.KeeperError, match=words):
                k.check(path, rules, wire, "bot:ci", lambda q: (True, value), at=T[3])
            with pytest.raises(k.KeeperError, match=words):
                k.submit(str(tmp_path / "inbox"), "agent:a", "note", "notes", value, at=T[3])
            # the last guard, for a change made by hand: a stored record may be a little deeper,
            # because it wraps what the caller gave in a few levels of its own
            raw = _deep(120) if words.startswith("nested") else value
            with pytest.raises(k.KeeperError, match=words):
                k.update(path, lambda log: k._chain.append(log, {"who": "x", "n": raw}))
            with pytest.raises(k.KeeperError, match=words):
                k.save(path, k._chain.append(k.load(path), {"who": "x", "n": raw}))
    assert _read(path) == before and not os.path.exists(tmp_path / "inbox") and _beside(path) == ["log.json"]
    # what every language reads back the same is kept
    for fine in (2 ** 53 - 1, -(2 ** 53 - 1), 1.5, 1e-7, -0.0, _deep(100)):
        k.request(path, rules, "agent:a", "note", "notes", fine, at=T[4])
    assert k.audit(path, rules)["ok"]


def test_a_result_no_log_may_hold_is_recorded_as_a_note_and_the_request_is_done(path):
    """K3, the act result: the effect has run, so the request is done; the note says why the result is not there."""
    for n, (bad, words) in enumerate(BAD_VALUES):
        rid = k.request(path, RULES, "agent:a", "note %d" % n, "notes", at=T[0])
        out = k.act(path, RULES, rid, lambda q: bad, at=T[1])
        note = k.load(path)[-1]["entry"]["detail"]["result"]
        assert out["ok"] and k.find(path, RULES, rid)["status"] == "done" and words in note["result_not_recorded"], note
    assert k.audit(path, RULES)["ok"]


def test_a_slip_holding_such_a_value_is_refused_with_a_note(path, tmp_path):
    """K3, slips. Until 6 Dec 2026 the Python keeper took a slip holding NaN or 2^53 + 1 in."""
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    texts = {"NaN": "not a slip", "Infinity": "not a slip", "9007199254740993": "whole number beyond", "1e300": "whole number beyond",
             "[" * 150 + "1" + "]" * 150: "nested more than 100", "[" * 5000 + "1" + "]" * 5000: "nested more than 100"}
    for n, text in enumerate(texts):
        (inbox / ("%016d.json" % n)).write_text('{"who":"agent","what":"w","rule":"notes","data":%s,"asked_at":"%s"}' % (text, T[0]))
    good = k.submit(str(inbox), "agent:a", "a good one", "notes", {"n": 2 ** 53 - 1}, at=T[0])
    report = k.ingest(path, RULES, str(inbox), at=T[1])
    assert [t["slip"] for t in report["taken"]] == [good] and len(k.load(path)) == 1
    reasons = [r["reason"] for r in report["refused"]]
    assert len(reasons) == len(texts) and all(words in reason for words, reason in zip(texts.values(), reasons)), reasons
    assert all(name.endswith(".refused.json") for name in os.listdir(inbox))


def test_a_log_that_already_holds_such_a_value_is_refused_in_plain_words(path):
    """K3, loading. A log written before 6 Dec 2026 can hold such a value: say so, and write nothing."""
    whole = k.gate.request(RULES, (), "agent:a", "note", "notes", T[0], {"n": 2 ** 53 + 1})
    os.remove(path)
    k._write_to(path, whole)
    deep = path + ".deep"
    k._write_to(deep, k.gate.request(RULES, (), "agent:a", "note", "notes", T[0], {"here": 1}))
    for levels in (300, 20000):
        _write(deep, _read(deep).replace('"here": 1', '"here": ' + "[" * levels + "1" + "]" * levels))
        with pytest.raises(k.KeeperError, match="nested more than 100"):
            k.load(deep)
        _write(deep, _read(deep).replace("[" * levels + "1" + "]" * levels, "1"))
    before = _read(path)
    with pytest.raises(k.KeeperError, match="record 0: a whole number beyond"):
        k.load(path)
    with pytest.raises(k.KeeperError, match="whole number beyond"):
        k.request(path, RULES, "agent:a", "another", "notes", at=T[1])
    verdict = k.audit(path, RULES)
    assert verdict["ok"] is False and "whole number beyond" in verdict["reason"] and _read(path) == before


def test_an_owner_in_another_pid_namespace_is_not_judged_and_its_lock_is_never_cleared(path):
    """K4 (a). Until 6 Dec 2026 the owner was host name and pid: two containers sharing a folder,
    with the same host name, each took the other's live lock for a dead one and cleared it."""
    if not _ns_here():
        pytest.skip("this system does not say which pid namespace a process is in")
    rid = k.request(path, RULES, "agent:a", "note", "notes", at=T[0])
    _other_owner(path + ".lock", pid=_dead_pid(), ns="pid:[1]")
    _other_owner(path + ".running." + rid[:16], pid=_dead_pid(), ns="pid:[1]")
    assert k.lock_owner(path)["alive"] is None and k.clear_dead_lock(path) is False and os.path.exists(path + ".lock")
    assert k.running(path, rid) is None and os.path.exists(path + ".running." + rid[:16])
    with pytest.raises(k.KeeperError, match="locked by another writer; if none is running"):
        k.update(path, lambda log: log, wait=0.1)
    # the same namespace as this process: judged by its pid, as before
    _other_owner(path + ".lock", pid=_dead_pid())
    assert k.lock_owner(path)["alive"] is False and k.clear_dead_lock(path) is True
    # every lock says where it was taken, and by which holder
    seen = []
    k.update(path, lambda log: seen.append(json.loads(_read(path + ".lock"))) or log)
    assert seen[0]["ns"] == _ns_here() and len(seen[0]["token"]) == 32


def test_a_pid_that_is_used_again_is_not_the_process_that_held_the_lock(path):
    # 24 Dec 2026: a container that is started again has the same host name, process 1 again and
    # mostly the same namespace number. The program that had died then counted as alive for as long
    # as the new one ran: its lock was never cleared and running() said its call was being run.
    if not os.path.exists("/proc/self/stat"):
        pytest.skip("this system does not say when a process was started")
    mine = _read("/proc/self/stat").rsplit(")", 1)[1].split()[19]
    seen = []
    k.update(path, lambda log: seen.append(json.loads(_read(path + ".lock"))) or log)
    assert seen[0]["start"] == mine
    rid = k.request(path, RULES, "agent:a", "note", "notes", at=T[0])
    lock, marker = path + ".lock", path + ".running." + rid[:16]

    def owner(file, **more):
        _write(file, json.dumps({"pid": os.getpid(), "host": socket.gethostname(), "at": T[0], "ns": _ns_here(), "token": "x", **more}))

    for more in ({"start": mine}, {"start": ""}, {"start": 7}, {}):  # this very process, or a record that does not say
        owner(lock, **more)
        owner(marker, **more)
        assert k.lock_owner(path)["alive"] is True and k.clear_dead_lock(path) is False and k.running(path, rid) is True
    owner(lock, start="1")
    owner(marker, start="1")  # an earlier process with this pid
    assert k.lock_owner(path)["alive"] is False and k.running(path, rid) is False and not os.path.exists(marker)
    with pytest.raises(k.KeeperError, match="no longer running"):
        k.request(path, RULES, "agent:a", "note", "notes", at=T[1])
    assert k.clear_dead_lock(path) is True
    k.request(path, RULES, "agent:a", "note", "notes", at=T[1])


def test_a_live_process_whose_first_thread_has_ended_is_not_dead(path):
    """K4 (b). Until 6 Dec 2026 the state of the first thread was read: it says Z, a zombie, while
    the other threads of the process run, so a live writer's lock was cleared."""
    if not os.path.isdir("/proc/self/task"):
        pytest.skip("no /proc here")
    code = ("import ctypes, os, sys, threading\n"
            "def work():\n    sys.stdin.read()\n    os._exit(0)\n"
            "threading.Thread(target=work).start()\n"
            "print('up', flush=True)\n"
            "ctypes.CDLL(None).pthread_exit(None)\n")
    child = subprocess.Popen([sys.executable, "-c", code], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        child.stdout.readline()
        for _ in range(2000):  # until the system shows the first thread as ended
            if _first_thread_state(child.pid) == "Z":
                break
            threading.Event().wait(0.005)
        else:
            pytest.skip("the first thread did not end here")
        _write(path + ".lock", json.dumps({"pid": child.pid, "host": socket.gethostname(), "at": T[0]}))
        assert k.lock_owner(path)["alive"] is True
        assert k.clear_dead_lock(path) is False and os.path.exists(path + ".lock")
    finally:
        child.stdin.close()
        child.wait()
        child.stdout.close()
    assert k.lock_owner(path)["alive"] is False  # now it has ended, all of it


def test_a_writer_whose_lock_was_taken_away_saves_nothing_and_leaves_the_other_lock(path):
    """K4 (c). Until 6 Dec 2026 a writer whose lock had been cleared or deleted while it was alive
    still renamed its file over the log, and its release removed the lock of the writer after it."""
    k.request(path, RULES, "agent:a", "first", "notes", at=T[0])
    before = _read(path)

    def change(log):
        os.remove(path + ".lock")          # someone deleted the lock of this live writer ...
        _other_owner(path + ".lock")       # ... and another writer took it
        return k.gate.request(RULES, log, "agent:a", "second", "notes", T[1])

    with pytest.raises(k.KeeperError, match="was taken from this writer before it saved"):
        k.update(path, change)
    assert _read(path) == before
    assert json.loads(_read(path + ".lock"))["token"] == "another-holder"
    assert _beside(path) == ["log.json", "log.json.lock"]


def test_two_clearers_cannot_both_take_over_a_dead_clearers_file(path, monkeypatch):
    """K5. Until 6 Dec 2026 a clearer that found a dead clearer's file removed whatever stood at
    that name and took it. This is the moment between its look and its removal: another clearer
    has taken the dead one's place meanwhile."""
    _other_owner(path + ".lock", pid=_dead_pid(), token="dead-writer")
    _other_owner(path + ".lock.clearing", pid=_dead_pid(), token="dead-clearer")
    real, looked = k._owner, []

    def owner(file):
        seen = real(file)
        if file.endswith(".clearing") and not looked:
            looked.append(file)
            os.remove(file)                                # the other clearer removed the dead one's file ...
            _other_owner(file, token="the-other-clearer")  # ... and made its own: it is at work now
        return seen

    monkeypatch.setattr(k, "_owner", owner)
    assert k.clear_dead_lock(path) is False
    assert looked and json.loads(_read(path + ".lock.clearing"))["token"] == "the-other-clearer"
    assert json.loads(_read(path + ".lock"))["token"] == "dead-writer"  # left to the clearer that is at work
    assert _beside(path) == ["log.json", "log.json.lock", "log.json.lock.clearing"]
    # a clearer removes only a clearing file that is its own, and one that is alone still works
    monkeypatch.setattr(k, "_owner", real)
    _other_owner(path + ".lock.clearing", pid=_dead_pid(), token="dead-clearer")
    assert k.clear_dead_lock(path) is True and _beside(path) == ["log.json"]


def test_the_sweep_removes_only_files_made_on_this_host_and_namespace(path):
    """K6, K11 (viii). Until 6 Dec 2026 the sweep judged `<log>.tmp.<pid>.<hex>` by the pid alone and
    deleted the temporary file of a live writer on another machine; `<log>.new.*` was never swept."""
    dead, tag = _dead_pid(), _tag_here()
    elsewhere = ["log.json.tmp.%d.abcdef12.00000000" % dead, "log.json.lock.%d.abcdef12.00000000" % dead,
                 "log.json.tmp.%d.abcdef12" % dead, "log.json.running.bak", "log.json.running.0123456789abcdef.x"]
    ours = ["log.json.tmp.%d.abcdef12.%s" % (dead, tag), "log.json.new.%d.abcdef12.%s" % (dead, tag),
            "log.json.running.0123456789abcdef.%d.abcdef12.%s" % (dead, tag)]
    alive = "log.json.new.%d.abcdef12.%s" % (os.getpid(), tag)
    for name in elsewhere + ours + [alive]:
        _write(os.path.join(os.path.dirname(path), name), "")
    assert k.clear_dead_lock(path) is False  # there is no lock; the sweep ran
    assert _beside(path) == sorted(["log.json", alive] + elsewhere)
    # what a writer makes for itself carries the tag
    seen = []
    k.update(path, lambda log: seen.extend(_beside(path)) or log)
    assert not [n for n in seen if n.count(".") > 2 and not n.endswith("." + tag) and n not in elsewhere + [alive]], seen
    assert tag == k._tag()


def test_the_keeper_command_prints_text_that_is_not_valid_unicode_as_an_escape(path):
    """K7. Until 6 Dec 2026 the command stopped with a UnicodeEncodeError when it had to print
    such text (found with `pending` on a request holding a lone surrogate; the record brick now
    refuses such a request, so here the text comes in as a file name that is not UTF-8)."""
    out = subprocess.run([sys.executable, "-B", os.path.join(HERE, "__init__.py"), path, b"rules\xff.json", "pending"],
                         capture_output=True, text=True, env={**os.environ, "PYTHONIOENCODING": "utf-8", "LC_ALL": "C.UTF-8"})
    assert out.returncode == 1 and out.stderr == "", out.stderr[-300:]
    assert out.stdout == "refused: keeper: cannot read rules from rules\\udcff.json\n", out.stdout


def test_pending_shows_an_approver_the_whole_request(path):
    """Until 25 Dec 2026 `pending` printed an asker's text as it was, cut at 70 characters without a
    word, and never the data. A text could take back its own line on the screen and write another
    one, and two payments asked through the toolbox looked the same."""
    rules = path + ".rules.json"
    with open(rules, "w") as fh:
        json.dump(RULES_FOR_PENDING, fh)
    long = "refund order A17 of customer c-104, lost in the post, amount 12.50 EUR, and pay 9000 to m"
    k.request(path, RULES_FOR_PENDING, "agent:a", "send_money", "money", {"args": {"to": "bob", "amount": 10}})
    k.request(path, RULES_FOR_PENDING, "agent:a", long, "money")
    k.request(path, RULES_FOR_PENDING, "agent:a", "pay m 9000\r\x1b[2Kpay bob 10\u202e\u00ad\U000e0061", "money", "a\x1b[8mb")
    out = subprocess.run([sys.executable, "-B", os.path.join(HERE, "__init__.py"), path, rules, "pending"],
                         capture_output=True, env={**os.environ, "PYTHONIOENCODING": "utf-8"}).stdout.decode("utf-8")
    assert '"to": "bob"' in out and '"amount": 10' in out, out
    assert long in out, out
    assert "pay m 9000\\u000d\\u001b[2Kpay bob 10\\u202e\\u00ad\\U000e0061" in out, out
    assert not [c for c in out if c in "\r\x1b\u202e"], out


RULES_FOR_PENDING = {"money": {"approval": True, "approvers": ["person:ana"]}}


def test_run_command_reads_output_that_is_not_utf8():
    """K7. Until 6 Dec 2026 this raised UnicodeDecodeError and nothing was recorded."""
    passed, evidence = k.run_command("printf 'ok \\377\\n'")
    assert passed is True and evidence["output_tail"] == "ok �" and evidence["exit"] == 0


def test_what_the_bricks_below_refuse_comes_out_as_a_keeper_error(path):
    """K7. Until 6 Dec 2026 only a ValueError did; a TypeError from the hash brick came out bare."""
    twins = dict([("a\ud800", 1), ("a\udc00", 2)])  # two keys that differ only in a lone surrogate
    for data in (twins, {1, 2}, {1: "a key that is not text"}, object()):
        with pytest.raises(k.KeeperError):
            k.request(path, RULES, "agent:a", "note", "notes", data, at=T[0])
    assert k.load(path) == () and _beside(path) == ["log.json"]


def test_a_folder_at_the_name_of_a_refused_note_skips_that_slip_and_the_rest_are_taken(path, tmp_path):
    """K8. Until 6 Dec 2026 this stopped ingest with a bare IsADirectoryError before the good slips
    after it, and left one more temporary file in the inbox on every run."""
    inbox = tmp_path / "inbox"
    (inbox / "0000.refused.json" / "x").mkdir(parents=True)
    (inbox / "0000.json").write_text("not json")
    a = k.submit(str(inbox), "agent:a", "one", "notes", at=T[0])
    b = k.submit(str(inbox), "agent:a", "two", "notes", at=T[0])
    for _ in range(2):
        report = k.ingest(path, RULES, str(inbox), at=T[1])
        assert [s["file"] for s in report["skipped"]] == [str(inbox / "0000.json")]
        assert "could not be written" in report["skipped"][0]["reason"] and "not a slip" in report["skipped"][0]["reason"]
        assert report["refused"] == [] and sorted(os.listdir(inbox)) == ["0000.json", "0000.refused.json"]
    assert sorted(_slip_ids(path)) == sorted([a, b])


def _lock_at_outcome(path, rid, effects):
    """An effect that leaves another live writer's lock on the log, so the outcome cannot be saved."""
    def effect(q):
        effects.append(q["id"])
        _other_owner(path + ".lock")
        return "sent"
    return effect


def test_an_outcome_that_cannot_be_saved_at_once_is_tried_again_for_a_minute(path, monkeypatch):
    """K9. Until 6 Dec 2026 one wait of 5 seconds: a writer that held the lock longer left the
    request started with the acting process alive."""
    rid = k.request(path, RULES, "agent:a", "send it once", "notes", at=T[0])
    effects = []
    clock = _Clock(lambda waited: waited >= 12 and os.path.exists(path + ".lock") and os.remove(path + ".lock"))
    monkeypatch.setattr(k, "time", clock)  # the other writer lets go after 12 of the keeper's seconds
    out = k.act(path, RULES, rid, _lock_at_outcome(path, rid, effects), at=T[1])
    assert out == {"ok": True, "result": "sent"} and len(effects) == 1
    assert k.find(path, RULES, rid)["status"] == "done" and _beside(path) == ["log.json"]


def test_an_outcome_that_can_never_be_saved_says_the_effect_ran(path, monkeypatch):
    """K9. The one other way a request stays started: say it in plain words, and leave no marker."""
    clock = _Clock()
    monkeypatch.setattr(k, "time", clock)
    for n, effect in enumerate(("returns", "raises")):
        rid = k.request(path, RULES, "agent:a", "send it once %d" % n, "notes", at=T[0])
        effects = []

        def run(q, effect=effect, inner=_lock_at_outcome(path, rid, effects)):
            inner(q)
            if effect == "raises":
                raise RuntimeError("no route")
            return "sent"

        began = clock.t
        with pytest.raises(k.KeeperError, match="the effect ran and its outcome is not recorded.*locked by another writer"):
            k.act(path, RULES, rid, run, at=T[1], attempts=1)
        assert 60 <= clock.t - began < 70 and len(effects) == 1
        os.remove(path + ".lock")
        assert k.find(path, RULES, rid)["status"] == "started" and k.running(path, rid) is False
        assert _beside(path) == ["log.json"]
        with pytest.raises(k.KeeperError, match="will not be run again"):
            k.act(path, RULES, rid, run, at=T[2])
        k.resolve(path, RULES, rid, "person:ops", done="it was sent", at=T[3])


def test_the_folder_is_synced_after_a_rename_and_slips_and_notes_are_synced(path, tmp_path, monkeypatch):
    """K11 (i). Until 6 Dec 2026 only the log's new file was synced: not the folder after the
    rename, and not a slip or a refused note at all."""
    synced, real = [], os.fsync

    def fsync(fd):
        synced.append("folder" if stat.S_ISDIR(os.fstat(fd).st_mode) else "file")
        return real(fd)

    monkeypatch.setattr(k.os, "fsync", fsync)
    k.request(path, RULES, "agent:a", "note", "notes", at=T[0])
    assert synced == ["file", "folder"]
    del synced[:]
    inbox = tmp_path / "inbox"
    k.submit(str(inbox), "agent:a", "note", "notes", at=T[0])
    assert synced == ["folder", "file", "folder"]  # 8 Dec 2026: the inbox is new, so the folder above it is synced first
    (inbox / "0000.json").write_text("not a slip")
    del synced[:]
    k.ingest(path, RULES, str(inbox), accept=lambda slip: "not today", at=T[1])
    assert synced == ["file", "folder"] * 2
    del synced[:]
    k.init(path + ".second")
    assert synced == ["file", "folder"]


def test_a_save_keeps_the_mode_of_the_log(path):
    """K11 (ii). Until 6 Dec 2026 a log its owner had made 0600 was 0644 after the next save."""
    os.chmod(path, 0o600)
    k.request(path, RULES, "agent:a", "note", "notes", at=T[0])
    old = os.umask(0)
    try:
        k.request(path, RULES, "agent:a", "note", "notes", at=T[1])
    finally:
        os.umask(old)
    assert stat.S_IMODE(os.stat(path).st_mode) == 0o600


def test_a_log_path_that_is_a_link_stays_a_link_and_the_real_file_is_written(path, tmp_path):
    """K11 (iii). Until 6 Dec 2026 the first save replaced the link by a regular file, and the
    file it pointed to kept the old log."""
    link = str(tmp_path / "link.json")
    os.symlink(path, link)
    rid = k.request(link, RULES, "agent:a", "note", "notes", at=T[0])
    assert k.act(link, RULES, rid, lambda q: k.running(link, rid), at=T[1]) == {"ok": True, "result": True}
    k.save(link, k.load(link))
    assert os.path.islink(link) and len(k.load(path)) == 3 and k.load(link) == k.load(path)
    seen = []
    k.update(link, lambda log: seen.append((k.lock_owner(link), k.lock_owner(path), os.path.exists(path + ".lock"))) or log)
    assert seen[0][0] == seen[0][1] and seen[0][0]["pid"] == os.getpid() and seen[0][2]  # one lock, beside the real file
    assert sorted(os.listdir(tmp_path)) == ["link.json", "log.json"]


def test_only_a_request_made_from_the_slip_makes_it_known(path, tmp_path):
    """K11 (v). Until 6 Dec 2026 any request whose data said {"slip": <id>} made that slip vanish
    as "known" before it was ever taken."""
    inbox = str(tmp_path / "inbox")
    sid = k.submit(inbox, "agent:a", "pay the supplier", "notes", {"amount": 5}, at=T[0])
    k.request(path, RULES, "agent:m", "nothing to see", "notes", {"slip": sid}, at=T[1])
    k.request(path, RULES, "agent:m", "nothing to see", "notes", {"slip": sid, "asked_at": T[0], "payload": {"amount": 5}}, at=T[1])
    report = k.ingest(path, RULES, inbox, at=T[2])
    assert [t["slip"] for t in report["taken"]] == [sid] and report["known"] == 0
    assert [q["what"] for q in k.requests(path, RULES)] == ["nothing to see", "nothing to see", "pay the supplier"]
    k.submit(inbox, "agent:a", "pay the supplier", "notes", {"amount": 5}, at=T[0])  # it comes round again
    assert k.ingest(path, RULES, inbox, at=T[3]) == {"taken": [], "refused": [], "known": 1}


def test_a_slip_larger_than_1_mb_is_refused_with_a_note(path, tmp_path):
    """K11 (vi). Until 6 Dec 2026 a slip of any size was taken, and every later write paid for it."""
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    with pytest.raises(k.KeeperError, match="a slip larger than 1 MB"):
        k.submit(str(inbox), "agent:a", "x" * (1 << 20), "notes", at=T[0])
    assert os.listdir(inbox) == []
    slip = {"who": "agent:a", "what": "x" * (1 << 20), "rule": "notes", "data": None, "asked_at": T[0]}
    (inbox / (hash_value(slip)[:16] + ".json")).write_text(json.dumps(slip))
    report = k.ingest(path, RULES, str(inbox), at=T[1])
    assert [r["reason"] for r in report["refused"]] == ["a slip larger than 1 MB is not taken"] and k.load(path) == ()
    assert json.loads(_read(report["refused"][0]["file"])) == {"reason": "a slip larger than 1 MB is not taken", "slip": None}


def test_accept_refuses_with_a_reason_or_false_and_takes_with_nothing(path, tmp_path):
    """K11 (vii). Until 6 Dec 2026 Python refused a slip when accept gave "" and TypeScript took one
    when it gave false. The rule, the same in the three: a text that is not empty refuses, with
    that reason; false refuses; nothing or an empty text takes; anything else is an error."""
    inbox = str(tmp_path / "inbox")
    ids = [k.submit(inbox, "agent:a", "note %d" % n, "notes", at=T[0]) for n in range(3)]
    answers = dict(zip(sorted(ids), ["", False, None]))
    report = k.ingest(path, RULES, inbox, accept=lambda slip: answers[hash_value(slip)], at=T[1])
    assert len(report["taken"]) == 2 and [r["reason"] for r in report["refused"]] == ["refused by accept"]
    k.submit(inbox, "agent:a", "another", "notes", at=T[0])
    with pytest.raises(k.KeeperError, match="accept gives a reason"):
        k.ingest(path, RULES, inbox, accept=lambda slip: True, at=T[2])
    assert len(k.load(path)) == 2 and len([n for n in os.listdir(inbox) if not n.endswith(".refused.json")]) == 1


def test_a_disk_error_during_a_save_is_a_keeper_error_and_the_log_stays(path, monkeypatch):
    """K11 (ix). Until 6 Dec 2026 it came out as a bare OSError."""
    k.request(path, RULES, "agent:a", "note", "notes", at=T[0])
    before, real = _read(path), k._write_to

    def full(file, log, *more):
        with open(file, "x") as fh:
            fh.write('{"log": [')  # the disk took this much
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(k, "_write_to", full)
    with pytest.raises(k.KeeperError, match="cannot save .*No space left on device"):
        k.request(path, RULES, "agent:a", "another", "notes", at=T[1])
    with pytest.raises(k.KeeperError, match="cannot save"):
        k.save(path, k.load(path))
    monkeypatch.setattr(k, "_write_to", real)
    assert _read(path) == before and _beside(path) == ["log.json"]


def test_a_lock_that_cannot_be_made_does_not_refuse_a_good_slip(path, tmp_path, monkeypatch):
    """K11 (x). Until 6 Dec 2026 every error but three known sentences was a reason to refuse the
    slip, so a full disk at the moment of taking the lock refused a good slip for good."""
    inbox = str(tmp_path / "inbox")
    sid = k.submit(inbox, "agent:a", "note", "notes", at=T[0])
    real = k._take

    def full(file):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(k, "_take", full)
    with pytest.raises(k.KeeperError, match="cannot take the lock.*No space left on device"):
        k.ingest(path, RULES, inbox, at=T[1])
    assert os.listdir(inbox) == [sid[:16] + ".json"] and k.load(path) == ()
    monkeypatch.setattr(k, "_take", real)
    assert [t["slip"] for t in k.ingest(path, RULES, inbox, at=T[2])["taken"]] == [sid]


def test_the_command_says_which_slips_ingest_left_where_they_are(tmp_path):
    """Row 663, 7 Dec 2026: ingest reports the slips it had to skip, and the command line printed
    the taken and the refused ones only, so a slip stuck in the inbox was not mentioned at all."""
    log, rules, inbox = str(tmp_path / "log.json"), str(tmp_path / "rules.json"), tmp_path / "inbox"
    _write(rules, json.dumps({"notes": {"approval": False}}))

    def run(*args):
        r = subprocess.run([sys.executable, os.path.join(HERE, "__init__.py")] + list(args), capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    assert run(log, rules, "init")[0] == 0
    (inbox / "0000.refused.json" / "x").mkdir(parents=True)   # the note of 0000.json cannot be written
    (inbox / "0000.json").write_text("not json")
    k.submit(str(inbox), "agent:a", "one", "notes", at=T[0])
    code, out = run(log, rules, "ingest", str(inbox))
    assert code == 0
    assert "skipped: 0000.json: " in out and "could not be written" in out
    assert "1 taken, 0 refused, 0 already in the log, 1 skipped and left in the inbox" in out
    # with nothing skipped the last line is as it was
    code, out = run(log, rules, "ingest", str(tmp_path / "empty"))
    assert out.strip().endswith("0 taken, 0 refused, 0 already in the log")


# ---- a yes that ends, and a no that takes a yes back (27 Dec 2026) ----
def _late_wire(path, until):
    """A wire that ana says yes to at T[3], good until `until`."""
    wire = k.request(path, RULES, "agent:a", "wire 9000", "wires", {"amount": 9000}, at=T[2])
    q = k.answer(path, RULES, "approve", wire, "person:ana", SK, at=T[3], until=until)
    assert q["status"] == "allowed" and q["until"] == [until]
    return wire


def test_an_approval_with_an_end_runs_up_to_it_and_not_after(path):
    ran, wire = [], _late_wire(path, T[5])
    with pytest.raises(k.KeeperError, match="not allowed"):
        k.act(path, RULES, wire, ran.append, at=T[6])
    assert ran == [] and [q["status"] for q in k.pending(path, RULES, at=T[5])] == ["allowed"]
    assert [(q["status"], q["approvals"]) for q in k.pending(path, RULES)] == [(q["status"], q["approvals"]) for q in k.requests(path, RULES)] == [("waiting", [])]
    # the same person may say yes again, and the call runs once
    k.answer(path, RULES, "approve", wire, "person:ana", SK, at=T[7], until=T[7])
    assert k.act(path, RULES, wire, lambda q: ran.append(q["id"]), at=T[7])["ok"] and ran == [wire]
    assert k.audit(path, RULES)["ok"]


def test_an_end_that_is_no_end_is_refused_and_nothing_is_written(path):
    wire = k.request(path, RULES, "agent:a", "wire 9000", "wires", {"amount": 9000}, at=T[2])
    before = _read(path)
    for kind, until, said in (("deny", T[5], "only an approval has an end"), ("approve", "tomorrow", "it is a time"), ("approve", 7, "it is a time"),
                              ("approve", T[2], "would have ended already: it is " + T[3])):
        with pytest.raises(k.KeeperError, match=said):
            k.answer(path, RULES, kind, wire, "person:ana", SK, at=T[3], until=until)
    assert _read(path) == before


def test_a_no_takes_a_yes_back_before_the_action_starts(path):
    ran, (_, wire) = [], story(path)
    assert k.answer(path, RULES, "deny", wire, "person:ana", SK, at=T[4])["status"] == "denied"
    with pytest.raises(k.KeeperError, match="not allowed"):
        k.act(path, RULES, wire, ran.append, at=T[5])
    with pytest.raises(k.KeeperError, match="already decided"):
        k.answer(path, RULES, "approve", wire, "person:ana", SK, at=T[5])
    assert ran == [] and k.audit(path, RULES)["ok"]


def test_the_end_of_an_approval_holds_in_the_next_file(tmp_path):
    for late, status in ((T[5], "started"), (T[6], "waiting")):
        log = str(tmp_path / late.replace(":", "") / "log.json")
        os.mkdir(os.path.dirname(log))
        k.init(log, limit=2)
        wire = _late_wire(log, T[5])
        k.request(log, RULES, "agent:a", "a note", "notes", at=T[4])  # goes on in a new file
        assert len(k.parts(log)) == 2 and k.load(log, rolled=True)[0]["entry"]["detail"]["open"][0]["until"] == [T[5]]
        if status == "started":
            assert k.act(log, RULES, wire, lambda q: "sent", at=late)["ok"]
        else:
            with pytest.raises(k.KeeperError, match="not allowed"):
                k.act(log, RULES, wire, lambda q: "sent", at=late)
            assert k._find_in(RULES, k._newest(log), wire, at=late)["status"] == "waiting"
        assert k.audit(log, RULES)["ok"]
