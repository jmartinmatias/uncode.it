"""release bot: ships one version of one product. Written by the library's third outside user on the
installed package, then rewritten on what their report led to: tools that are safe to repeat, tools bound
to a stage of the workflow, and a tool's outcome moving the workflow (see README.md). Usage:
    python -B releasebot.py <shared dir> <sandbox dir> <product> <version>
<shared dir> holds log.json (the one gate log, shared by all bots) and rules.json (gate rules with
the approver's public key). Run it again after a stop, a kill or an approval: it goes on from the log.
Test hooks (environment): RB_SLOW=seconds each tool sleeps; RB_DIE=<tool>:before|after  os._exit there."""
import json, os, sys, time
from types import SimpleNamespace
from uncode import keeper
from uncode.toolbox import toolbox, history, ToolboxError
from uncode.kept_machine import kept_machine, KeptMachineError

APPROVER = "person:ana"
SLOW = float(os.environ.get("RB_SLOW", "0"))
DIE = os.environ.get("RB_DIE", "")


class NeedsPerson(Exception):
    pass


def bot(shared, sandbox, product, version):
    log = os.path.join(shared, "log.json")
    with open(os.path.join(shared, "rules.json")) as fh:
        rules = json.load(fh)
    who, release = "bot:" + product, product + "@" + version
    os.makedirs(sandbox, exist_ok=True)
    keeper.open_log(log)                    # creates the log if it is missing; safe when two bots start at once
    keeper.clear_dead_lock(log)             # a lock left by a bot that was killed; a live writer's lock is left alone

    # ---- the workflow: only these arrows exist ------------------------------------------------
    def fail(context, why):
        context["why"] = why
    failed = {"target": "failed", "action": fail}
    machine = kept_machine(log, rules, who, release, "preparing", {
        "preparing": {"on": {"PREPARED": "awaiting_approval", "FAILED": failed}},
        "awaiting_approval": {"on": {"APPROVED": "publishing", "DENIED": failed}},
        "publishing": {"on": {"PUBLISHED": "announcing", "FAILED": failed}},
        "announcing": {"on": {"ANNOUNCED": "done", "FAILED": failed}},
        "done": {"on": {}}, "failed": {"on": {}},
    }, {"why": None}, "free")

    # ---- the four tools ------------------------------------------------------------------------
    def path(name):
        return os.path.join(sandbox, name)

    def append(name, line):
        with open(path(name), "a") as fh:
            fh.write(line + "\n")
            fh.flush()
            os.fsync(fh.fileno())

    def tool(name, stage, effect):
        """glue: a tool works only in its stage, and carries the test hooks."""
        def fn(args):
            if DIE == name + ":before":
                os._exit(9)
            time.sleep(SLOW)
            result = effect(args)
            time.sleep(SLOW)
            if DIE == name + ":after":
                os._exit(9)
            return result
        return fn

    def run_checks(args):
        with open(path("checks.txt")) as fh:
            verdict = fh.read().strip()
        if verdict != "pass":
            raise RuntimeError("checks say: " + verdict)
        return "pass"

    def bump_version(args):
        if os.path.exists(path("VERSION")) and open(path("VERSION")).read().strip() == args["to"]:
            return args["to"]                         # already set: setting it again is harmless, so it is repeatable
        with open(path("VERSION"), "w") as fh:
            fh.write(args["to"] + "\n")
        append("bumps.txt", args["to"])              # so that a test can count bumps
        return args["to"]

    def publish(args):
        append("registry.txt", product + " " + args["version"])
        return "published " + args["version"]

    flaky = {"n": 0}

    def notify(args):
        flaky["n"] += 1
        if flaky["n"] <= 2:                           # fails twice, writing nothing, then works
            raise RuntimeError("outbox busy")
        if os.path.exists(path("outbox.txt")) and args["text"] in open(path("outbox.txt")).read().split("\n"):
            return "sent"                             # already there: sending twice is harmless now
        append("outbox.txt", args["text"])
        return "sent"

    box = toolbox(log, rules, who, {
        "run_checks": {"fn": tool("run_checks", "preparing", run_checks), "rule": "free", "only_if": machine.only_in("preparing"), "repeatable": True},
        "bump_version": {"fn": tool("bump_version", "preparing", bump_version), "rule": "free", "only_if": machine.only_in("preparing"), "repeatable": True},
        "publish": {"fn": tool("publish", "publishing", publish), "rule": "release", "only_if": machine.only_in("publishing")},
        "notify": {"fn": tool("notify", "announcing", notify), "rule": "free", "only_if": machine.only_in("announcing"),
                   "attempts": 3, "wait_ms": 20, "repeatable": True},
    })

    # ---- glue between the toolbox and the kept machine -----------------------------------------
    def use(name, args, then=None, run=True):
        """One tool use per release, whatever the number of runs; how it ended moves the workflow, once."""
        key = release + ":" + name
        if not run:                         # ask only: 'call' would run it as soon as it is allowed
            box.ask(name, args, key)
        story = box.call(name, args, key) if run else box.story(key)
        if story["status"] == "started":
            raise NeedsPerson("%s (%s) was started and never ended; a person must find out what "
                              "happened and resolve request %s" % (name, release, story["id"][:12]))
        on = dict({"failed": "FAILED", "denied": "DENIED"}, **(then or {}))
        why = {"failed": name + ": " + str(story["reason"]), "denied": name + " denied by " + str(story["denied_by"]),
               "allowed": story["approved_by"]}.get(story["status"])
        if DIE == "move:" + str(on.get(story["status"])):
            os._exit(9)
        got = machine.send_outcome(story, on, why)
        if got is not None and not got:
            raise RuntimeError("workflow refused %s in %s: %s" % (on[story["status"]], machine.state(), got.error))
        return story

    def step(stage):
        if stage == "preparing":
            if use("run_checks", {})["status"] == "done":
                use("bump_version", {"to": version}, {"done": "PREPARED"})
        elif stage == "awaiting_approval":
            story = use("publish", {"version": version}, {"allowed": "APPROVED"}, run=False)
            if story["status"] == "waiting":
                return "waiting for a signed approval of request %s by %s" % (story["id"][:12], APPROVER)
        elif stage == "publishing":
            use("publish", {"version": version}, {"done": "PUBLISHED"})
        elif stage == "announcing":
            use("notify", {"text": release + " is out"}, {"done": "ANNOUNCED"})

    def run():
        note = None
        try:
            while machine.state() not in ("done", "failed") and note is None:
                note = step(machine.state())
        except NeedsPerson as err:
            note = "NEEDS A PERSON: " + str(err)
        except (ToolboxError, KeptMachineError, keeper.KeeperError) as err:
            # a lock held by a writer that is alive, or a log that cannot be read
            note = "STOPPED, NEEDS A PERSON: " + str(err)
        return report(log, rules, who, machine, note)
    return SimpleNamespace(run=run, machine=machine, box=box, log=log, rules=rules, who=who)


def report(log, rules, who, machine, note):
    lines = ["audit: %s" % keeper.audit(log, rules),
             "stage: %s%s" % (machine.state(), "  (%s)" % machine.context()["why"]
                              if machine.context().get("why") else "")]
    for s in history(log, rules, who):
        decided = ("approved by " + ", ".join(s["approved_by"]) if s["approved_by"] else
                   "denied by " + s["denied_by"] if s["denied_by"] else
                   "nobody yet" if s["status"] == "waiting" else "no approval needed")
        if s["resolved_by"]:
            decided += "; resolved by " + s["resolved_by"]
        lines.append("  %-8s %-13s %-22s %s" % (s["status"], s["tool"], json.dumps(s["args"]), decided))
    if note:
        lines.append(note)
    return "\n".join(lines)


if __name__ == "__main__":
    print(bot(*sys.argv[1:5]).run())
