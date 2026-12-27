"""An agent that pays, with a broker between it and the bank.
Case 2 of catalog/use-cases.md, which says how to run it.

No model is called: the agent is this script.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from stage import TOKEN, Stage  # noqa: E402

BILL = {"to": "acme", "euros": 480, "invoice": "1042"}
paid, late, trouble = [], [], ["it is still on its way"]


def bank(method, path, body):
    if method == "GET":
        return 200, f"{len(paid)} payments"
    what = trouble.pop() if trouble else ""
    (late if what == "it is still on its way" else paid).append(body)
    if what == "the broker dies":
        s.kill()
    return (None, "") if what else (200, "paid")


def at_the_bank():
    return f"At the bank: {len(paid)} payment{'s' * (len(paid) != 1)} of invoice 1042."


with Stage(HERE, bank) as s:
    s.tell("WITHOUT UNCODE. The agent pays and gets no answer. It looks at the bank, sees nothing, and pays again.")
    s.outside("POST", "/payments", BILL, TOKEN, says="no answer")
    s.outside("GET", "/payments?invoice=1042", token=TOKEN, says="0 payments")
    s.outside("POST", "/payments", BILL, TOKEN, says="paid")
    paid.extend(late)
    s.tell("The first payment was only slow, and arrives after all. " + at_the_bank())

    paid.clear()
    s.tell("WITH UNCODE. The broker, another user of the machine, holds the token. The rule wants two signatures.")
    s.serve()
    s.agent("pay", BILL, "invoice-1042", says="waits for a person's yes")
    bill = s.waits("ana", says="acme")
    s.person("ana", "approve", bill, "--key", "ana.key", "--yes", says="now waiting")
    s.agent("pay", BILL, "invoice-1042", says="waits for a person's yes")
    s.person("ben", "approve", bill, "--key", "ben.key", "--yes", says="now allowed")

    s.tell("The bank takes the payment, and the broker is killed before it hears so.")
    trouble.append("the broker dies")
    s.agent("pay", BILL, "invoice-1042", says="went away")
    s.tell("It starts again. The agent asks again, and nothing is paid again: that it began is in the log.")
    s.serve()
    s.agent("pay", BILL, "invoice-1042", says="its end is not recorded")
    s.tell("Nobody can know how it ended without looking at the bank. Ben looks, and says so.")
    s.person("ben", "resolve", bill, "--done", "seen at the bank", says="now done")
    s.agent("pay", BILL, "invoice-1042", says="seen at the bank")
    s.tell(at_the_bank())
