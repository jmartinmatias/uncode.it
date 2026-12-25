"""An agent that wants to pay a bill, in Python. Run it with the folder that holds rules.json:

    python3 -B agent.py <folder>

Run it again after a crash, or a hundred times: it asks once and pays once.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "implementations", "python"))
from bricks import brick  # noqa: E402  with the package installed: from uncode import keeper, toolbox

keeper, toolbox = brick(4, "keeper"), brick(5, "toolbox")
folder = sys.argv[1]
log = os.path.join(folder, "log.json")


def send_money(args):  # the call to your bank goes here; this one writes a line
    with open(os.path.join(folder, "bank.txt"), "a", encoding="utf-8") as fh:
        fh.write(f"{args['amount']} to {args['to']}\n")
    return "sent"


with open(os.path.join(folder, "rules.json"), encoding="utf-8") as fh:
    rules = json.load(fh)
keeper.open_log(log)  # makes the log on the first run, goes on with it on every later one
box = toolbox.toolbox(log, rules, "agent:a", {"send_money": {"fn": send_money, "rule": "money"}})
call = box.call("send_money", {"to": "bob", "amount": 10}, key="bill-71")
print(call["status"], call["id"])
