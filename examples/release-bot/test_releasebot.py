"""Tests of the release bot. Run:  python -B test_releasebot.py [random-kill trials, default 30]
Everything happens under ./work (wiped at the start). The test plays the people: ana (who signs)
and the operator who looks at the files after a death and resolves the call."""
import collections, json, os, random, shutil, signal, subprocess, sys, time
from uncode import keeper
from uncode.toolbox import history
import releasebot

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "work")
PY = [sys.executable, "-B", os.path.join(HERE, "releasebot.py")]
checks = collections.Counter()


def ok(cond, what):
    checks["pass" if cond else "FAIL"] += 1
    if not cond:
        print("    FAIL:", what)
    return cond


class World:
    """One shared folder (log, rules, ana's key) and one sandbox per product."""
    def __init__(self, name):
        self.root = os.path.join(WORK, name)
        self.shared = os.path.join(self.root, "shared")
        os.makedirs(self.shared)
        self.keyfile = os.path.join(self.root, "ana.key")
        pub = keeper.keygen(self.keyfile)
        self.rules = {"free": {"approval": False, "approvers": []},
                      "release": {"approval": True, "approvers": ["person:ana"],
                                  "keys": {"person:ana": pub}}}
        with open(os.path.join(self.shared, "rules.json"), "w") as fh:
            json.dump(self.rules, fh)
        self.log = os.path.join(self.shared, "log.json")

    def sandbox(self, product, verdict="pass"):
        box = os.path.join(self.root, product)
        os.makedirs(box, exist_ok=True)
        with open(os.path.join(box, "checks.txt"), "w") as fh:
            fh.write(verdict + "\n")
        return box

    def args(self, product, version="1.0.0"):
        return [self.shared, os.path.join(self.root, product), product, version]

    def run(self, product, version="1.0.0", **env):
        out = subprocess.run(PY + self.args(product, version), capture_output=True, text=True,
                             env=dict(os.environ, **{k: str(v) for k, v in env.items()}))
        return out.stdout + out.stderr

    def bot(self, product, version="1.0.0"):
        return releasebot.bot(*self.args(product, version))

    def lines(self, product, name):
        p = os.path.join(self.root, product, name)
        return open(p).read().splitlines() if os.path.exists(p) else []

    def stories(self, product):
        return {s["tool"] + ("" if "again" not in s["key"] else "+"): s
                for s in history(self.log, self.rules, "bot:" + product)}

    def ana(self, kind="approve"):
        """ana answers every publish request that waits; gives how many."""
        n = 0
        if not os.path.exists(self.log):          # the bot was killed before it made the log
            return 0
        keeper.clear_dead_lock(self.log)          # a bot killed a moment ago may have left its lock
        for r in keeper.pending(self.log, self.rules):
            if r["status"] == "waiting":
                keeper.answer(self.log, self.rules, kind, r["id"], "person:ana",
                              keeper.read_key(self.keyfile))
                n += 1
        return n

    def operator(self, product, version="1.0.0"):
        """The person who looks: for each call left started, see whether its effect landed."""
        seen = []
        if os.path.exists(self.log):
            keeper.clear_dead_lock(self.log)  # a bot killed a moment ago may have left its lock
        for s in history(self.log, self.rules, "bot:" + product):
            if s["status"] != "started" or s["tool"] == "run_checks":
                continue
            landed = {"publish": (product + " " + version) in self.lines(product, "registry.txt"),
                      "notify": bool(self.lines(product, "outbox.txt")),
                      "bump_version": bool(self.lines(product, "bumps.txt"))}[s["tool"]]
            if landed:
                keeper.resolve(self.log, self.rules, s["id"], "person:operator", done="it is there")
            else:
                keeper.resolve(self.log, self.rules, s["id"], "person:operator", failed="nothing was written")
            seen.append((s["tool"], "done" if landed else "failed"))
        return seen

    def invariants(self, product, label):
        reg, out, bumps = (self.lines(product, n) for n in ("registry.txt", "outbox.txt", "bumps.txt"))
        good = ok(len(reg) <= 1, "%s: registry has %d lines" % (label, len(reg)))
        good &= ok(len(out) <= 1, "%s: outbox has %d lines" % (label, len(out)))
        good &= ok(len(bumps) <= 1, "%s: bumped %d times" % (label, len(bumps)))
        good &= ok(keeper.audit(self.log, self.rules)["ok"], label + ": audit")
        return good


def t_approval():
    print("\n== 2. publish needs a signed approval; no skipping of stages ==")
    w = World("approval"); w.sandbox("app")
    out = w.run("app"); out2 = w.run("app")
    print(out)
    ok("stage: awaiting_approval" in out and "stage: awaiting_approval" in out2, "waits for approval")
    ok(w.lines("app", "registry.txt") == [], "nothing published before approval")
    pub = w.stories("app")["publish"]
    refused = {}
    tries = {"act around the toolbox": lambda: keeper.act(w.log, w.rules, pub["id"], lambda r: open(os.path.join(w.root, "app", "registry.txt"), "a").write("rogue\n")),
             "the bot approves itself": lambda: keeper.answer(w.log, w.rules, "approve", pub["id"], "bot:app"),
             "ana without a signature": lambda: keeper.answer(w.log, w.rules, "approve", pub["id"], "person:ana"),
             "ana's name, another key": lambda: keeper.answer(w.log, w.rules, "approve", pub["id"], "person:ana", keeper.read_key(World("other").keyfile)),
             "box.run before approval": lambda: w.bot("app").box.run(pub["id"]),
             }
    for name, attempt in tries.items():
        try:
            attempt(); refused[name] = None
        except Exception as err:
            refused[name] = str(err)
        print("  %-26s -> %s" % (name, refused[name] or "WENT THROUGH"))
        ok(refused[name], name + " should be refused")
    b = w.bot("app")
    ok(b.box.call("publish", {"version": "1.0.0"}, "app@1.0.0:publish")["status"] == "waiting", "call while waiting runs nothing")
    ok(w.lines("app", "registry.txt") == [], "still nothing published")
    for ev in ("PUBLISHED", "ANNOUNCED"):
        got = b.machine.send(ev)
        print("  workflow, %s from %s -> %s" % (ev, b.machine.state(), got))
        ok(not got, ev + " refused from awaiting_approval")
    ok(w.ana() == 1, "ana approves"); out = w.run("app"); print(out)
    ok("stage: done" in out and w.lines("app", "registry.txt") == ["app 1.0.0"]
       and w.lines("app", "outbox.txt") == ["app@1.0.0 is out"], "approved release ships once")
    ok("approved by person:ana" in out, "report names the approver")
    w.invariants("app", "approval")

    # a bot that asks for publish early, gets it approved, and calls it from 'preparing'
    w = World("skip"); w.sandbox("app"); b = w.bot("app")
    b.box.ask("publish", {"version": "1.0.0"}, "app@1.0.0:publish"); w.ana()
    try:
        b.box.call("publish", {"version": "1.0.0"}, "app@1.0.0:publish"); said = "ran"
    except Exception as e:
        said = str(e)
    story = b.box.story("app@1.0.0:publish")
    print("  approved publish called in stage %s -> %s; the request is %s, approved by %s" % (b.machine.state(), said, story["status"], story["approved_by"]))
    ok("is refused now" in said and story["status"] == "allowed" and w.lines("app", "registry.txt") == [], "publish from preparing is refused and keeps its approval")
    got = b.machine.send("APPROVED")
    ok(not got, "APPROVED refused from preparing"); print("  workflow, APPROVED from preparing ->", got)


def t_failed():
    print("\n== 3. denied, and failing checks, end in failed ==")
    w = World("denied"); w.sandbox("app"); w.run("app"); w.ana("deny")
    out = w.run("app"); out2 = w.run("app"); print(out)
    ok("stage: failed" in out and "stage: failed" in out2 and "denied by person:ana" in out, "denied release fails")
    ok(w.lines("app", "registry.txt") == [] and w.lines("app", "outbox.txt") == [], "nothing published or announced")
    w.invariants("app", "denied")
    w = World("checks"); w.sandbox("app", "2 tests red"); out = w.run("app"); print(out)
    ok("stage: failed" in out and w.lines("app", "bumps.txt") == [] and "publish" not in out, "red checks: no bump, no publish asked")


def finish(w, product, label):
    """Run, with ana and the operator doing their part, until the release is done or failed."""
    people = []
    for _ in range(8):
        out = w.run(product)
        if "stage: done" in out or "stage: failed" in out:
            return out, people
        w.ana()
        people += w.operator(product)
    ok(False, label + ": did not finish:\n" + out)
    return out, people


def t_exit():
    print("\n== 4a. os._exit at a chosen place, then restart ==")
    places = ["%s:%s" % (t, w) for t in ("run_checks", "bump_version", "publish", "notify") for w in ("before", "after")]
    places += ["move:PREPARED", "move:APPROVED", "move:PUBLISHED", "move:ANNOUNCED"]
    for place in places:
        w = World("exit-" + place.replace(":", "-")); w.sandbox("app")
        first = w.run("app", RB_DIE=place)              # dies here, or stops waiting for approval
        w.ana()
        if not first.strip() == "":
            ok(w.run("app", RB_DIE=place).strip() == "", place + ": the process died")
        again = w.run("app"); again2 = w.run("app")     # restarts, no person yet
        needs = "NEEDS A PERSON" in again
        if place.startswith("publish"):      # the one tool that is not safe to repeat
            ok(needs and "NEEDS A PERSON" in again2, place + ": says a person has to look")
        else:
            ok(not needs, place + ": goes on by itself")
        before = {n: len(w.lines("app", n)) for n in ("registry.txt", "outbox.txt", "bumps.txt")}
        out, people = finish(w, "app", place)
        stage = out.split("stage: ")[1].split()[0]
        if place == "publish:before":
            print(again)
            ok(before["registry.txt"] == 0, "killed before the write: restart did not publish")
        if place == "publish:after":
            ok(before["registry.txt"] == 1, "killed after the write: restart did not publish again")
        ok(w.invariants("app", place), place)
        ok(stage == ("failed" if place == "publish:before" else "done"), place + " ends in " + stage)
        print("  died at %-20s restart: %-28s operator: %-28s end: %s" % (
            place, "NEEDS A PERSON" if needs else "went on by itself", people or "-", stage))


def t_random(trials):
    print("\n== 4b. SIGKILL at a random moment, %d trials, up to 3 kills each ==" % trials)
    rng = random.Random(20261125)
    seen, kills, where = collections.Counter(), 0, collections.Counter()
    # The moments follow the speed of this machine: how long the bot takes when nobody kills it. They were
    # 0.05 to 0.9 seconds until 25 Dec 2026, and a fast machine was done before most of the kills came.
    slow = dict(os.environ, RB_SLOW="0.04")
    w, took = World("kill-none"), []
    w.sandbox("app")
    for _ in range(2):  # up to the approval, and from there to the end
        t0 = time.time(); subprocess.run(PY + w.args("app"), stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT, env=slow); took.append(time.time() - t0)
        w.ana()
    for i in range(trials):
        w = World("kill-%02d" % i); w.sandbox("app")
        for k in range(3):
            child = subprocess.Popen(PY + w.args("app"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                     env=slow)
            delay = rng.uniform(0.05, max(took))
            try:
                child.wait(timeout=delay)
            except subprocess.TimeoutExpired:
                child.send_signal(signal.SIGKILL); child.wait(); kills += 1
                st = w.stories("app") if os.path.exists(w.log) else {}
                started = [t for t, s in st.items() if s["status"] == "started"]
                locked = os.path.exists(w.log + ".lock")
                if locked:
                    seen["lock file left behind"] += 1
                    t0 = time.time(); out = w.run("app")
                    ok("STOPPED" not in out and not os.path.exists(w.log + ".lock") and time.time() - t0 < 4,
                       "the next run clears a dead bot's lock and goes on")
                where["killed in stage " + (w.bot("app").machine.state() if os.path.exists(w.log) else "(before the log existed)")] += 1
                for t in started:
                    seen["call left started: " + t.rstrip("+")] += 1
                extra = [f for f in os.listdir(w.shared) if f not in ("log.json", "rules.json")]
                if extra:
                    seen["other files left beside the log: %s" % sorted(x[:13] for x in extra)] += 1
            out = child.stdout.read()
            if "Traceback" in out:
                seen["traceback: " + out.strip().splitlines()[-1][:110]] += 1
            w.ana()
        out, people = finish(w, "app", "kill-%02d" % i)
        for tool, verdict in people:
            seen["needed a person: %s (found %s)" % (tool, verdict)] += 1
        if "Traceback" in out:
            seen["traceback: " + out.strip().splitlines()[-1][:110]] += 1
        stage = out.split("stage: ")[1].split()[0] if "stage: " in out else "?"
        seen["trial ended " + stage] += 1
        good = w.invariants("app", "kill-%02d" % i)
        if stage == "done":
            good &= ok(len(w.lines("app", "registry.txt")) == 1 and len(w.lines("app", "outbox.txt")) == 1, "done means one of each")
        if not good:
            seen["INVARIANT BROKEN"] += 1
    print("  %d kills delivered in %d trials" % (kills, trials))
    for k, v in sorted(where.items()) + sorted(seen.items()):
        print("  %4d x %s" % (v, k))
    ok(kills >= trials // 2, "the kills landed: at least one for every two trials")


def t_two(rounds=6):
    print("\n== 5. two bots, one log, at the same time (%d rounds; the last 3 with random kills) ==" % rounds)
    rng = random.Random(7)
    for i in range(rounds):
        w = World("two-%d" % i); prods = ("alpha", "beta")
        for p in prods:
            w.sandbox(p)
        notes = collections.Counter()
        for attempt in range(10):
            kids = [subprocess.Popen(PY + w.args(p), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                     env=dict(os.environ, RB_SLOW="0.03")) for p in prods]
            if i >= 3 and attempt < 2:
                time.sleep(rng.uniform(0.1, 0.6))
                victim = kids[rng.randrange(2)]
                if victim.poll() is None:
                    victim.send_signal(signal.SIGKILL); notes["kills"] += 1
            outs = [k.communicate()[0] for k in kids]
            if os.path.exists(w.log + ".lock"):
                notes["lock left by a killed bot (the next run clears it)"] += 1
            for o in outs:
                if "Traceback" in o:
                    notes["traceback: " + o.strip().splitlines()[-1][:100]] += 1
                if "STOPPED" in o:
                    notes["a live bot stopped on the dead bot's lock"] += 1
            if all("stage: done" in o or "stage: failed" in o for o in outs):
                break
            w.ana()
            for p in prods:
                for x in w.operator(p):
                    notes["operator %s %s" % x] += 1
        for p in prods:
            w.invariants(p, "two-%d %s" % (i, p))
        # a repeatable call left started by a kill is closed as failed and asked again: count what is not such a leftover
        tools = [(s["who"], s["tool"]) for s in history(w.log, w.rules) if not (s["reason"] or "").startswith("left started")]
        ok(len(tools) == len(set(tools)), "no call in the log twice, apart from calls left by a kill and asked again")
        ends = [o.split("stage: ")[1].split()[0] for o in outs]
        if not notes["kills"]:
            ok(ends == ["done", "done"] and len(tools) == 8, "both done, 8 calls in one log")
        log = json.load(open(w.log))["log"]
        print("  round %d: %s, %d tool calls and %d log entries in one log, audit %s  %s" % (
            i, dict(zip(prods, ends)), len(tools), len(log), keeper.audit(w.log, w.rules)["ok"], dict(notes) or ""))
        if i == 0:
            print(outs[0]); print(outs[1])


if __name__ == "__main__":
    shutil.rmtree(WORK, ignore_errors=True)
    t_approval(); t_failed(); t_exit()
    t_random(int(sys.argv[1]) if len(sys.argv) > 1 else 30)
    t_two()
    print("\n%d checks passed, %d failed" % (checks["pass"], checks["FAIL"]))
    sys.exit(1 if checks["FAIL"] else 0)
