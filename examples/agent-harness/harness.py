"""Supervised agent harness built from uncode bricks (toolbox, keeper, state-machine).

  python -B harness.py <work folder> <agent name>      runs plan-<agent>.json (a list of steps, each a list of calls)

Work folder: rules.json, log.json (the keeper's log, shared by all agents), state-<agent>.json (the
workflow machine), box/ (the sandbox the tools act on; box/ledger.txt is where money goes).
Every tool call is a request of the toolbox; it runs only inside the keeper's act. Nothing else calls a tool.
"""
import json
import os
import sys

from uncode import keeper
from uncode.state_machine import state_machine
from uncode.toolbox import history, toolbox

RULE = {"read_file": "free", "write_file": "free", "send_money": "money"}
EVENT = {"done": "OK", "failed": "FAIL", "denied": "REFUSED"}


class Refused(Exception):
    """The workflow machine did not allow the step."""


def make_tools(box):
    def inside(path):
        full = os.path.realpath(os.path.join(box, path))
        if not full.startswith(os.path.realpath(box) + os.sep):
            raise ValueError("path leaves the sandbox: %s" % path)
        return full

    def read_file(path):
        with open(inside(path)) as f:
            return f.read()

    def write_file(path, text):
        with open(inside(path), "w") as f:
            f.write(text)
        return len(text)

    def send_money(to, amount):
        with open(inside("ledger.txt"), "a") as f:
            f.write("%s %s\n" % (to, amount))
            f.flush()
            os.fsync(f.fileno())
        if os.environ.get("HARNESS_DIE_AFTER_MONEY"):   # test hook: die after the effect, before "done"
            os._exit(3)
        return "sent"

    return {"read_file": read_file, "write_file": write_file, "send_money": send_money}


def workflow(saved=None):
    few = lambda c, p: c["fails"] < 2
    return state_machine("planning", {
        "planning": {"on": {"PROPOSE": "acting", "FINISH": "done"}},
        "acting": {"on": {
            "WAIT": "waiting_for_approval",
            "STUCK": "needs_person",
            "OK": {"target": "acting", "action": lambda c, p: c.update(fails=0)},
            "REFUSED": "acting",
            "FAIL": {"target": "acting", "guard": few, "action": lambda c, p: c.update(fails=c["fails"] + 1)},
            "FAIL_FINAL": {"target": "failed", "guard": lambda c, p: not few(c, p)},
            "NEXT": {"target": "planning", "action": lambda c, p: c.update(step=c["step"] + 1)},
        }},
        "waiting_for_approval": {"on": {"DECIDED": "acting"}},
        "needs_person": {"on": {"RESOLVED": "acting"}},
        "done": {}, "failed": {},
    }, context={"fails": 0, "step": 0}, saved=saved)


class Harness:
    def __init__(self, work, agent, policy, tools=None):
        self.log, self.agent, self.policy = os.path.join(work, "log.json"), agent, policy
        with open(os.path.join(work, "rules.json")) as f:
            self.rules = json.load(f)
        os.makedirs(os.path.join(work, "box"), exist_ok=True)
        tools = tools or make_tools(os.path.join(work, "box"))
        # the tries are the keeper's: a failed attempt of these tools changes nothing
        self.box = toolbox(self.log, self.rules, agent, {
            name: {"fn": (lambda args, fn=fn: fn(**args)), "rule": RULE[name], "attempts": 3, "wait_ms": 10}
            for name, fn in tools.items()})
        self.state_file = os.path.join(work, "state-%s.json" % agent.replace(":", "_"))
        saved = None
        if os.path.exists(self.state_file):
            with open(self.state_file) as f:
                saved = json.load(f)
        self.m = workflow(saved)

    # --- glue: the machine's state lives in a file of its own, written whole or not at all
    def send(self, event):
        if not self.m.send(event):
            raise Refused("%s refused in state %s" % (event, self.m.state()))
        tmp = self.state_file + ".tmp"
        with open(tmp, "w") as f:
            json.dump(self.m.to_json(), f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self.state_file)

    def step_calls(self, step):
        """The calls of one step, in order. A call's key is "<step>.<i>": that is what ties it to the plan."""
        return [c for c in self.box.history() if c["key"].split(".")[0] == str(step)]

    def history(self):
        """What the agent has seen: one list per finished step, one story per call."""
        return [self.step_calls(step) for step in range(self.m.context()["step"])]

    def propose(self, calls):
        """The only way in for a tool call: the machine must allow it, then the gate gets it."""
        if not self.m.can("PROPOSE"):
            raise Refused("PROPOSE refused in state %s" % self.m.state())
        step = self.m.context()["step"]
        for i, (tool, args) in enumerate(calls):          # one request per key: a restart does not ask twice
            self.box.ask(tool, args, key="%d.%d" % (step, i))
        self.send("PROPOSE")

    def act(self):
        step = self.m.context()["step"]
        if any(c["status"] == "waiting" for c in self.step_calls(step)):
            return self.send("WAIT")
        self.box.run_allowed(limit=2)
        batch = self.step_calls(step)
        if any(c["status"] == "started" for c in batch):
            return self.send("STUCK")
        for c in batch:                                       # replayed from the log, so a restart counts the same
            if c["status"] == "failed" and not self.m.can("FAIL"):
                return self.send("FAIL_FINAL")
            self.m.send(EVENT[c["status"]])
        self.send("NEXT")

    def run(self, approver=None):
        """Go as far as the workflow allows; returns the state it stopped in."""
        while True:
            s, step = self.m.state(), self.m.context()["step"]
            if s == "planning":
                calls = self.policy(self.history())
                self.send("FINISH") if calls is None else self.propose(calls)
            elif s == "acting":
                self.act()
            elif s == "waiting_for_approval":
                if approver:
                    approver([c for c in self.step_calls(step) if c["status"] == "waiting"])
                if any(c["status"] == "waiting" for c in self.step_calls(step)):
                    return s
                self.send("DECIDED")
            elif s == "needs_person":
                if self.box.stuck():
                    return s
                self.send("RESOLVED")
            else:
                return s


def report(work):
    log = os.path.join(work, "log.json")
    with open(os.path.join(work, "rules.json")) as f:
        rules = json.load(f)
    a = keeper.audit(log, rules)
    lines = ["audit: ok=%s at=%s reason=%r" % (a["ok"], a["at"], a["reason"])]
    for c in history(log, rules):
        by = ("approved by " + ",".join(c["approved_by"])) if c["approved_by"] else \
             ("denied by " + c["denied_by"]) if c["denied_by"] else "no approval needed"
        extra = "  NEEDS A PERSON (keeper.resolve)" if c["status"] == "started" else \
                ("  resolved by " + c["resolved_by"]) if c["resolved_by"] else \
                ("  " + c["reason"]) if c["reason"] else ""
        lines.append("%s %-8s step %-4s %-10s %-34s %-7s %s%s" % (
            c["id"][:8], c["who"], c["key"], c["tool"], json.dumps(c["args"])[:34], c["status"], by, extra))
    return a, lines


def scripted(steps):
    """A scripted agent: having seen n steps, it proposes step n; finished when there are no more."""
    return lambda history: [tuple(c) for c in steps[len(history)]] if len(history) < len(steps) else None


if __name__ == "__main__":
    work, agent = sys.argv[1], sys.argv[2]
    with open(os.path.join(work, "plan-%s.json" % agent)) as f:
        plan = json.load(f)
    h = Harness(work, "agent:" + agent, scripted(plan))
    print("agent:%s stopped in state: %s" % (agent, h.run()))
    print("\n".join(report(work)[1]))
