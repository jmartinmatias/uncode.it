"""The programs of LIBRARY.md, "If you are an AI agent", word for word, in the order an agent meets them.
They stood in section 6 of the README until 27 Dec 2026.

Until 24 Dec 2026 the first of them began with keeper.init, which refuses a log that is there: a
program copied from the page stopped at its first restart, which is what the toolbox is for.
Each block runs in a process of its own, in one folder, as the agent, the person and the reader would."""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PYTHON = os.path.join(HERE, "..", "..")
PAGE = os.path.join(PYTHON, "..", "..", "LIBRARY.md")

# `uncode` as the installed package gives it, from this checkout; and a bank that is one file.
BEFORE = f"""
import sys, types
sys.path.insert(0, {PYTHON!r})
from bricks import brick
u = types.ModuleType("uncode"); u.keeper = brick(4, "keeper"); sys.modules["uncode"] = u; sys.modules["uncode.toolbox"] = brick(5, "toolbox")
from uncode import keeper
import os
def read_rate(args):
    return 3
def send_money(args):
    with open("bank.txt", "a") as f:
        f.write(args["to"] + chr(10))
    if os.environ.get("DIE"):
        os._exit(9)
    return "sent"
"""


def blocks(whole=False):
    with open(PAGE, encoding="utf-8") as f:
        text = f.read()
    section = text[text.index("## If you are an AI agent"):text.index("## The whole shelf")]
    code = re.findall(r"```(python|json)\n(.*?)```", section, re.S)
    rules = next(body for kind, body in code if kind == "json")
    # the two tools of the text are taken out, so that the ones above, with the bank, are called
    python = [re.sub(r"def read_rate.*?(?=^rules = )", "", body, flags=re.S | re.M) if not whole else body for kind, body in code if kind == "python"]
    assert whole or not any("def send_money" in body for body in python), "the tools of the text are still there: the bank above would never be asked"
    return rules, {name: next(b for b in python if mark in b) for name, mark in
                   (("agent", "toolbox("), ("look", "keeper.pending"), ("answer", "keeper.answer"), ("resolve", "keeper.resolve"), ("questions", "keeper.audit"))}


def test_the_program_runs_as_it_stands(tmp_path):
    rules, code = blocks(whole=True)
    (tmp_path / "rules.json").write_text(rules)
    before = BEFORE[:BEFORE.index("from uncode import keeper")]
    p = subprocess.run([sys.executable, "-B", "-c", before + code["agent"]], cwd=tmp_path, capture_output=True, text=True)
    assert (p.returncode, p.stdout) == (0, "done waiting None\n"), p.stderr


def test_the_programs_of_the_page_survive_a_kill_and_answer_the_three_questions(tmp_path):
    rules, code = blocks()
    (tmp_path / "rules.json").write_text(rules)

    def run(name, before="", env=None):
        p = subprocess.run([sys.executable, "-B", "-c", BEFORE + before + code[name]], cwd=tmp_path, capture_output=True, text=True,
                           env=dict(os.environ, **(env or {})))
        return p.returncode, p.stdout, p.stderr

    def bank():
        return (tmp_path / "bank.txt").read_text().splitlines() if (tmp_path / "bank.txt").exists() else []

    assert run("agent")[:2] == (0, "done waiting None\n")
    assert run("agent")[:2] == (0, "done waiting None\n") and bank() == []     # a restart: nothing new, nothing paid
    code_, out, err = run("look")
    assert code_ == 0 and "waiting" in out and "'to': 'bob'" in out and "'amount': 10" in out, err
    one = f"rules = keeper.read_rules('rules.json')\nrequest_id = {out.split()[0]!r}\n"
    assert run("answer", one)[0] == 0
    assert run("agent", env={"DIE": "1"})[0] == 9 and bank() == ["bob"]       # killed after the money left
    for _ in range(2):
        code_, out, err = run("agent")
        assert (code_, out) == (0, "done started None\n"), err                # restarted: not paid again
    assert run("resolve", one)[0] == 0
    assert run("agent")[1].startswith("done done ") and bank() == ["bob"]     # one payment in all
    code_, out, err = run("questions")
    lines = out.splitlines()
    assert code_ == 0 and lines[0] == "True" and len(lines) == 4, err
    assert "pay-invoice-17 send_money {'to': 'bob', 'amount': 10} done approved by ['person:ana']" in lines[2]
    assert "resolved by person:ana" in lines[2]
    with open(tmp_path / "log.json") as f:
        assert lines[3] == json.load(f)["head"]
