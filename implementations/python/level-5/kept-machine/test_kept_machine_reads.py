"""How often one call of the kept machine reads a file of the log from disk, counted (SPEC.md,
"What one call reads"). Added 7 Dec 2026, evening, with the same count for the keeper and the
toolbox. The kept machine was at the bound already; this keeps it there.

The bound: `send` is one locked operation and reads the newest file once; `state`, `context`
and `can` look once; an older file (the one the carry record names for the last step, or for a
key) is read at most once in a call, and once for each process.
"""
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
RULES = {"free": {"approval": False}}
STATES = {"a": {"on": {"GO": "b"}}, "b": {"on": {"GO": "a"}}}


def fresh(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, "__init__.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


km = fresh("kept_machine_reads_module")
k = km.keeper


def when(n):
    return "2026-12-07T%02d:%02d:%02dZ" % (10 + n // 3600, n // 60 % 60, n % 60)


def counted(monkeypatch, mod):
    read, real = [], mod.keeper._read_file

    def reading(path):
        out = real(path)
        read.append(os.path.basename(path))
        return out

    monkeypatch.setattr(mod.keeper, "_read_file", reading)
    return read


def test_a_step_reads_the_newest_file_once_wherever_the_log_stands(tmp_path, monkeypatch):
    path = str(tmp_path / "log.json")
    k.init(path, limit=4)
    m = km.kept_machine(path, RULES, "agent:a", "m", "a", STATES, context={}, rule="free")
    for n in range(9):  # 9 steps of 3 records on files of 4: every position, several roll-overs
        read = counted(monkeypatch, km)
        assert m.send("GO", key="k%d" % n, at=when(n))
        monkeypatch.undo()
        assert read.count("log.json") == 1 and len(read) <= 2, (n, read)
    assert len(k.parts(path)) > 5 and k.audit(path, RULES)["ok"] and m.state() == "b"


def test_a_new_process_reads_the_newest_file_once_and_at_most_the_one_older_file_the_carry_names(tmp_path, monkeypatch):
    path = str(tmp_path / "log.json")
    k.init(path, limit=4)
    m = km.kept_machine(path, RULES, "agent:a", "m", "a", STATES, context={}, rule="free")
    for n in range(9):
        assert m.send("GO", key="k%d" % n, at=when(n))
    for filler in range(4):  # the machine's last step now lies in an older file
        k.act(path, RULES, k.request(path, RULES, "agent:b", "note", "free", at=when(20 + filler)), lambda q: 1, at=when(20 + filler))
    last = k.gate.carried(k.load(path, rolled=True))["machines"]["agent:a"]["m"]
    for at, look in enumerate((lambda c: c.state(), lambda c: c.send("GO", key="k0", at=when(40)), lambda c: c.send("GO", at=when(41)))):
        cold = fresh("kept_machine_reads_cold_%d" % at)
        read = counted(monkeypatch, cold)
        assert look(cold.kept_machine(path, RULES, "agent:a", "m", "a", STATES, context={}, rule="free"))
        monkeypatch.undo()
        assert read.count("log.json") == 1 and len(read) == len(set(read)) and len(read) <= 3, (at, read)
        assert "log.json.%d" % last["file"] in read
    # an event under each old key: the file of the last step and the file of the step under the
    # key, each once, also when they are one file (it was read twice)
    for n in range(9):
        cold = fresh("kept_machine_reads_cold_key_%d" % n)
        read = counted(monkeypatch, cold)
        assert cold.kept_machine(path, RULES, "agent:a", "m", "a", STATES, context={}, rule="free").send("GO", key="k%d" % n, at=when(50))
        monkeypatch.undo()
        assert read.count("log.json") == 1 and len(read) == len(set(read)) and len(read) <= 3, (n, read)
    assert k.audit(path, RULES)["ok"]


def test_the_last_step_and_the_step_under_a_key_in_one_older_file_cost_one_read_of_it(tmp_path, monkeypatch):
    """Two requests in one older file: it was read, and checked, once for each."""
    path = str(tmp_path / "log.json")
    k.init(path, limit=8)
    m = km.kept_machine(path, RULES, "agent:a", "m", "a", STATES, context={}, rule="free")
    assert m.send("GO", key="k0", at=when(0)) and m.send("GO", key="k1", at=when(1))
    for filler in range(4):
        k.act(path, RULES, k.request(path, RULES, "agent:b", "note", "free", at=when(2 + filler)), lambda q: 1, at=when(2 + filler))
    carry = k.gate.carried(k.load(path, rolled=True))
    assert carry["machines"]["agent:a"]["m"]["file"] == 1 and carry["keys"]["agent:a"]["k0"][0][1] == 1
    assert carry["keys"]["agent:a"]["k0"][0][0] != carry["machines"]["agent:a"]["m"]["last"]
    held = sum(len(part) for part in k.parts(path))
    cold = fresh("kept_machine_reads_cold_two")
    read = counted(monkeypatch, cold)
    again = cold.kept_machine(path, RULES, "agent:a", "m", "a", STATES, context={}, rule="free")
    assert again.send("GO", key="k0", at=when(9)) and again.state() == "a"
    monkeypatch.undo()
    assert read[:2] == ["log.json", "log.json.1"] and read.count("log.json.1") == 1, read
    assert sum(len(part) for part in k.parts(path)) == held  # nothing was written: the event was recorded under the key already
