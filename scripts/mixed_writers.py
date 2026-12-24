"""Writers in three languages on one log file at the same moment, some of them killed.

The keeper's rule about the lock (proofs/lean/Uncode/Level4.lean, keeper_lock_*) is proved on a
model of two writers; the code is tested per language. This puts Python, TypeScript and Go writers
on the same log at once, as a real system would (a Python agent, a Go service), and checks what
matters: every request a writer was told is written is in the log, the log checks out, and nothing
is left beside it.

    python3 scripts/mixed_writers.py [writers per language] [requests each] [waves of kills]   needs node and go

Round 1: all writers at once, none killed. Round 2: the same, in several waves, each with writers
killed at random moments (SIGKILL); a writer that finds a lock left by a killed one
clears it (clear_dead_lock) and goes on. A last round of one writer per language then finishes on
the same log. Not a proof: what it shows is that the three keepers share one file and one lock.
"""
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(ROOT, "scripts", "mixed_writers")
RULES = {"free": {"approval": False}}


def keeper():
    import importlib.util
    spec = importlib.util.spec_from_file_location("keeper_mixed", os.path.join(ROOT, "implementations", "python", "level-4", "keeper", "__init__.py"))
    k = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(k)
    return k


def commands(gobin):
    return {"python": lambda log, who, n: [sys.executable, "-B", os.path.join(HERE, "writer.py"), log, who, str(n)],
            "typescript": lambda log, who, n: ["npx", "tsx", os.path.join(HERE, "writer.ts"), log, who, str(n)],
            "go": lambda log, who, n: [gobin, log, who, str(n)]}


def start(cmds, log, per, each, tag):
    procs = []
    for lang, cmd in cmds.items():
        for i in range(per):
            # each writer in its own process group, so that a kill reaches the writer itself and not
            # only a launcher in front of it (npx starts the TypeScript writer two processes down)
            procs.append((lang, subprocess.Popen(cmd(log, "%s-%s-%d" % (tag, lang, i), each), cwd=ROOT, start_new_session=True,
                                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)))
    return procs


def acks(out):
    return re.findall(r"^ACK (\S+)$", out, re.M)


def main():
    per = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    each = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    rounds = int(sys.argv[3]) if len(sys.argv) > 3 else 12
    k = keeper()
    work = tempfile.mkdtemp(prefix="mixed-writers-")
    gobin = os.path.join(work, "writer-go")
    subprocess.run(["go", "build", "-o", gobin, "."], cwd=os.path.join(HERE, "go"), check=True)
    cmds = commands(gobin)
    log = os.path.join(work, "log.json")
    acked, kills, problems = [], 0, []
    rng = random.Random(20261129)
    try:
        # round 1: everyone at once
        for lang, p in start(cmds, log, per, each, "r1"):
            out, err = p.communicate(timeout=600)
            got = acks(out)
            acked += got
            if p.returncode != 0 or len(got) != each:
                problems.append("round 1 %s writer: exit %s, %d of %d acknowledged: %s" % (lang, p.returncode, len(got), each, err[-300:]))
        print("round 1: %d writers (%d per language) at once, %d requests acknowledged" % (3 * per, per, len(acked)))
        # round 2: the same, with kills, several times over
        before, cleared, by_lang = len(acked), 0, {}
        for wave in range(rounds):
            procs = start(cmds, log, per, each, "r2w%d" % wave)
            killed = set()
            time.sleep(rng.uniform(0.3, 1.2))  # let them all get going: TypeScript starts slowest
            for _ in range(per):
                alive = [(l, p) for l, p in procs if p.poll() is None]
                if not alive:
                    break
                lang, victim = rng.choice(alive)
                killed.add(victim)
                os.killpg(victim.pid, signal.SIGKILL)
                kills += 1
                by_lang[lang] = by_lang.get(lang, 0) + 1
                time.sleep(rng.uniform(0.0, 0.15))
            for lang, p in procs:
                out, err = p.communicate(timeout=600)
                acked += acks(out)
                cleared += out.count("CLEARED")
                if p.returncode not in (0, -signal.SIGKILL) and not (lang == "typescript" and p.returncode != 0 and p in killed):
                    problems.append("round 2 %s writer: exit %s: %s" % (lang, p.returncode, err[-300:]))
        print("round 2: %d waves of %d writers, %d killed at random moments (%s), %d dead writers' locks cleared by others, %d more acknowledged" % (
            rounds, 3 * per, kills, ", ".join("%s %d" % kv for kv in sorted(by_lang.items())), cleared, len(acked) - before))
        # round 3: one writer per language finishes on the same log, clearing what the dead left
        before = len(acked)
        for lang, p in start(cmds, log, 1, 5, "r3"):
            out, err = p.communicate(timeout=600)
            cleared += out.count("CLEARED")
            got = acks(out)
            acked += got
            if p.returncode != 0 or len(got) != 5:
                problems.append("round 3 %s writer: exit %s, %d of 5: %s" % (lang, p.returncode, len(got), err[-300:]))
        print("round 3: one writer per language after the kills, %d more acknowledged" % (len(acked) - before))
        # what the log holds
        ids = {q["id"] for q in k.requests(log, RULES)}
        lost = [a for a in acked if a not in ids]
        verdict = k.audit(log, RULES)
        k.clear_dead_lock(log)  # sweeps the files of their own that killed writers left; writers call it only when stuck
        left = sorted(f for f in os.listdir(work) if f not in ("log.json", "writer-go"))
        print("the log: %d requests, %d acknowledged, %d acknowledged but missing, audit %s, left beside it: %s" % (
            len(ids), len(acked), len(lost), "ok" if verdict["ok"] else verdict, left or "nothing"))
        if lost:
            problems.append("%d acknowledged requests are not in the log" % len(lost))
        if len(set(acked)) != len(acked):
            problems.append("a request was acknowledged twice")
        if not verdict["ok"]:
            problems.append("the log does not check out")
        if any(not f.startswith("log.json.new.") for f in left):  # a killed creator can leave a .new file; documented
            problems.append("files left beside the log: %s" % left)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    for p in problems:
        print("PROBLEM:", p)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
