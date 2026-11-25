"""Supervised agent harness built from uncode bricks (keeper, state-machine, worker).

  python -B harness.py <work folder> <agent name>      runs plan-<agent>.json (a list of steps, each a list of calls)

Work folder: rules.json, log.json (the keeper's log, shared by all agents), state-<agent>.json (the
workflow machine), box/ (the sandbox the tools act on; box/ledger.txt is where money goes).
Every tool call is a gate request; it runs only inside keeper.act. Nothing else calls a tool.
"""
import asyncio
import json
import os
import sys

from uncode import keeper
from uncode.state_machine import Err, state_machine
from uncode.worker import worker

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
        self.tools = tools or make_tools(os.path.join(work, "box"))
        self.state_file = os.path.join(work, "state-%s.json" % agent.replace(":", "_"))
        saved = None
        if os.path.exists(self.state_file):
            with open(self.state_file) as f:
                saved = json.load(f)
        self.m = workflow(saved)

    # --- glue: the machine's state lives in a file of its own, written whole or not at all
    def send(self, event):
        r = self.m.send(event)
        if isinstance(r, Err):
            raise Refused("%s refused in state %s: %s" % (event, self.m.state(), r.error))
        tmp = self.state_file + ".tmp"
        with open(tmp, "w") as f:
            json.dump(self.m.to_json(), f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self.state_file)

    # --- glue: which requests belong to which step is kept in the log itself (data.step, data.i)
    def mine(self, step=None):
        rs = [r for r in keeper.requests(self.log, self.rules)
              if r["who"] == self.agent and step in (None, r["data"]["step"])]
        return sorted(rs, key=lambda r: (r["data"]["step"], r["data"]["i"]))

    def history(self):
        """What the agent has seen: one list per finished step, one record per call."""
        notes, steps = outcomes(self.log), [[] for _ in range(self.m.context()["step"])]
        for r in self.mine():
            if r["data"]["step"] < len(steps):
                steps[r["data"]["step"]].append(dict(what=r["what"], args=r["data"]["args"], status=r["status"], **notes.get(r["id"], {})))
        return steps

    def propose(self, calls):
        """The only way in for a tool call: the machine must allow it, then the gate gets it."""
        if not self.m.can("PROPOSE"):
            raise Refused("PROPOSE refused in state %s" % self.m.state())
        step = self.m.context()["step"]
        have = {r["data"]["i"] for r in self.mine(step)}     # after a restart: do not ask twice
        for i, (what, args) in enumerate(calls):
            if i not in have:
                keeper.request(self.log, self.rules, self.agent, what, RULE[what], {"step": step, "i": i, "args": args})
        self.send("PROPOSE")

    def effect(self, req):
        return self.tools[req["what"]](**req["data"]["args"])

    async def run_calls(self, ids):
        async def task(rid):   # act blocks, so it goes to a thread; the tries are the keeper's
            out = await asyncio.to_thread(keeper.act, self.log, self.rules, rid, self.effect, None, 3, 10)
            if not out["ok"]:
                raise RuntimeError(out["reason"])
            return out
        w = worker(task, concurrency=2, retries=0)
        w.start()
        await asyncio.gather(*(w.submit(i) for i in ids))
        await w.stop()

    def act(self):
        step = self.m.context()["step"]
        if any(r["status"] == "waiting" for r in self.mine(step)):
            return self.send("WAIT")
        todo = [r["id"] for r in self.mine(step) if r["status"] == "allowed"]
        if todo:
            asyncio.run(self.run_calls(todo))
        batch = self.mine(step)
        if any(r["status"] == "started" for r in batch):
            return self.send("STUCK")
        for r in batch:                                       # replayed from the log, so a restart counts the same
            if r["status"] == "failed" and not self.m.can("FAIL"):
                return self.send("FAIL_FINAL")
            self.m.send(EVENT[r["status"]])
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
                    approver([r for r in self.mine(step) if r["status"] == "waiting"])
                if any(r["status"] == "waiting" for r in self.mine(step)):
                    return s
                self.send("DECIDED")
            elif s == "needs_person":
                if any(r["status"] == "started" for r in self.mine(step)):
                    return s
                self.send("RESOLVED")
            else:
                return s


def outcomes(log):
    """Glue: what `requests` does not say (who denied, the result, the reason), read from the log's entries."""
    notes = {}
    with open(log) as f:
        for e in json.load(f)["log"]:
            e, d = e["entry"], e["entry"]["detail"]
            if d["kind"] == "denial":
                notes.setdefault(d["ref"], {})["denied_by"] = e["who"]
            elif d["kind"] == "done":
                notes.setdefault(d["ref"], {})["result"] = d.get("result")
            elif d["kind"] == "failure":
                notes.setdefault(d["ref"], {})["reason"] = d["reason"]
    return notes


def report(work):
    log = os.path.join(work, "log.json")
    with open(os.path.join(work, "rules.json")) as f:
        rules = json.load(f)
    a = keeper.audit(log, rules)
    lines, notes = ["audit: ok=%s at=%s reason=%r" % (a["ok"], a["at"], a["reason"])], outcomes(log)
    for r in keeper.requests(log, rules):
        n = notes.get(r["id"], {})
        by = ("approved by " + ",".join(r["approvals"])) if r["approvals"] else \
             ("denied by " + n["denied_by"]) if "denied_by" in n else "no approval needed"
        extra = "  NEEDS A PERSON (keeper.resolve)" if r["status"] == "started" else \
                ("  " + n["reason"]) if "reason" in n else ""
        lines.append("%s %-8s step %d.%d %-10s %-34s %-7s %s%s" % (
            r["id"][:8], r["who"], r["data"]["step"], r["data"]["i"], r["what"],
            json.dumps(r["data"]["args"])[:34], r["status"], by, extra))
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
