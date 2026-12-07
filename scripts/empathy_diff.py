"""Compare the empathy with its Lean definitions, on random runs of interactions.

The rules (proofs/lean/Uncode/Level10.lean, `empathy_*`: the newest interactions of each user are
kept and no more than the depth; the expertise follows the complex and simple queries and the share
of errors; a destination gone to twice, an error type met twice and any negative feedback are read
as such, each once; the needs come most certain first and the recommendations are the most certain
of them; the profiles come the user seen last first) are about `Uncode.L10.emOf`, `emExpertise`,
`emNavPrefs`, `emCxPref`, `emGoals`, `emFrustrations`, `emNeeds`, `emRecs`, `emPriority`,
`emFirst`, `emLast`, `emUsers` and `emProfiles`. This runs those definitions, through Lean's
interpreter (proofs/lean/diff/EmpathyDiff.lean), beside the empathy in Python, TypeScript and Go,
on random runs (several users mixed, times out of order and equal, more interactions than the
depth, users below the threshold, interactions that must be refused) and compares every answer.
Not a proof that the code is right: a check that they agree.

    python3 scripts/empathy_diff.py [cases] [seed]   needs lean on PATH; node and go when present
"""
import importlib.util
import os
import random
import shutil
import sys

from diff_common import lean_rows, run_json

ROOT = os.path.dirname(os.path.abspath(os.path.dirname(__file__)))
CX = ["simple", "moderate", "complex"]
SENT = ["positive", "neutral", "negative"]
LEVELS = ["novice", "intermediate", "advanced", "expert"]
NEEDS = ["guidance", "recovery", "advanced", "simplification"]
PRIORITIES = ["low", "medium", "high", "critical"]
# what each kind of user mostly does: simple, moderate and complex queries, navigations, errors,
# negative and other feedback
PERSONAS = [
    (1, 1, 1, 1, 1, 1, 1),
    (0, 1, 6, 1, 0, 0, 1),    # asks complex things, no error
    (1, 1, 4, 1, 1, 0, 0),    # complex, some errors
    (6, 1, 0, 1, 0, 0, 1),    # simple questions
    (2, 0, 0, 0, 5, 1, 0),    # errors
    (0, 0, 0, 6, 1, 0, 1),    # goes around
    (1, 0, 1, 1, 1, 4, 1),    # complains
    (3, 0, 3, 1, 1, 0, 0),    # as many complex as simple
]


def some_case(rng):
    depth = rng.choice([1, 2, 3, 4, 6, 10, 200, 200])
    th = rng.choice([1, 2, 3, 3, 3, 5])
    cap = rng.choice([1, 2, 3, 10, 10])
    users = list(range(1, rng.choice([1, 1, 2, 3, 4]) + 1))
    persona = {u: rng.choice(PERSONAS) for u in users}
    clock = rng.choice(["up", "up", "any", "few"])
    obs, now = [], 0
    for _ in range(rng.choice([0, 1, 2, 4, 8, 12, 20, 30, 45])):
        u = rng.choice(users)
        now += rng.choice([0, 1, 1, 2, 5])
        ts = now if clock == "up" else rng.randrange(0, 60) if clock == "any" else rng.randrange(0, 4)
        if rng.random() < 0.06:
            obs.append([u, ts, "x", rng.randrange(0, 6)])      # one that must be refused
            continue
        what = rng.choices(range(7), weights=persona[u])[0]
        if what < 3:
            obs.append([u, ts, "q", what])
        elif what == 3:
            obs.append([u, ts, "n", rng.choice([1, 1, 2, 2, 3, 4, 5, 6])])
        elif what == 4:
            obs.append([u, ts, "e", rng.choice([1, 1, 1, 2, 2, 3])])
        else:
            obs.append([u, ts, "f", 2 if what == 5 else rng.choice([0, 1])])
    return {"depth": depth, "th": th, "cap": cap, "obs": obs}


def lean_line(c):
    obs = "/".join("%d.%d.%s.%d" % tuple(o) for o in c["obs"] if o[2] != "x") or "-"
    return "%d %d %d ; %s" % (c["depth"], c["th"], c["cap"], obs)


def load_python():
    path = os.path.join(ROOT, "implementations", "python", "level-10", "empathy", "__init__.py")
    spec = importlib.util.spec_from_file_location("empathy_diff_mod", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["empathy_diff_mod"] = mod
    spec.loader.exec_module(mod)
    return mod


def refused(em, e, uid, ts, v):
    """Offer an interaction that must be refused; whether it was."""
    bad = [
        lambda: em.QueryInteraction(" \t", ts, "q", "simple"),
        lambda: em.QueryInteraction(uid, ts, "q", "simple", kind="search"),
        lambda: em.QueryInteraction(uid, ts, "q", "hard"),
        lambda: em.FeedbackInteraction(uid, ts, "angry", "f"),
        lambda: em.ErrorInteraction(uid, float("nan"), "t1"),
        lambda: None,
    ][v]()
    try:
        e.observe(bad)
    except ValueError:
        return True
    return False


def run_python(cases, em=None):
    em = em or load_python()
    out = []
    for c in cases:
        e = em.Empathy(em.EmpathyConfig(profile_threshold=c["th"], max_recommendations=c["cap"], profile_depth=c["depth"]))
        users, ok = [], True
        for u, ts, k, v in c["obs"]:
            uid = "u%d" % u
            if k == "x":
                ok = refused(em, e, uid, ts, v) and ok
                continue
            if k == "q":
                e.observe(em.QueryInteraction(uid, ts, "q", CX[v]))
            elif k == "n":
                e.observe(em.NavigationInteraction(uid, ts, "home", "d%d" % v, 5.0))
            elif k == "e":
                e.observe(em.ErrorInteraction(uid, ts, "t%d" % v, "ctx", v % 2 == 0))
            else:
                e.observe(em.FeedbackInteraction(uid, ts, SENT[v], "said"))
            if uid not in users:
                users.append(uid)
        parts = []
        for uid in users:
            kept = e.interactions(uid)
            head = "%s k%d" % (uid[1:], len(kept))
            p = e.profile(uid)
            if p is None:
                parts.append(head)
                continue
            src = {f.description: ("fb" if f.id == "frustration:feedback" else "e" + f.id[len("frustration:error:t"):])
                   for f in p.frustrations}
            needs = e.anticipate_needs(uid)
            recs = e.generate_recommendations(uid)
            cx = [x for x in p.preferences if x.category == "query-complexity"]
            parts.append(" ".join([
                head,
                "x%d" % LEVELS.index(p.expertise),
                "t%d-%d" % (p.first_seen, p.last_seen),
                "p" + (",".join("%s:%d:%d" % (x.value[1:], x.observed_count, int(x.confidence * 1e6 + 0.5))
                                for x in p.preferences if x.category == "navigation") or "-"),
                "c" + ("%d:%d:%d" % (CX.index(cx[0].value), cx[0].observed_count, int(cx[0].confidence * 1e6 + 0.5)) if cx else "-"),
                "g" + (",".join("%s:%d:%d" % ("e" if g.id == "goal:explore" else "l", round(g.progress * 5), g.related_interactions)
                                for g in p.goals) or "-"),
                "f" + (",".join("%s:%d:%d:%d" % (src[f.description], f.occurrences, ["low", "medium", "high"].index(f.severity) + 1, f.last_seen)
                                for f in p.frustrations) or "-"),
                "n" + (",".join("%d:%d" % (NEEDS.index(n.kind), round(n.confidence * 10)) + (":" + src[n.area] if n.kind == "recovery" else "")
                                for n in needs) or "-"),
                "r" + (".".join(str(PRIORITIES.index(r.priority)) for r in recs) or "-"),
            ]))
        row = (" | ".join(parts) or "-") + " ; O " + (".".join(p.user_id[1:] for p in e.profiles()) or "-")
        out.append(row if ok else "NOT REFUSED " + row)
    return out


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 800
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261207)
    cases = [some_case(rng) for _ in range(n)]
    lean = lean_rows("EmpathyDiff", [lean_line(c) for c in cases])
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_json(["npx", "tsx", os.path.join(ROOT, "scripts", "empathy_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_json(["go", "run", "."], os.path.join(ROOT, "scripts", "empathy_diff_go"), cases)
    bad = 0
    seen = sum(sum(1 for o in c["obs"] if o[2] != "x") for c in cases)
    turned = sum(sum(1 for o in c["obs"] if o[2] == "x") for c in cases)
    profiles = sum(0 if row.endswith("; O -") else row.rsplit("; O ", 1)[1].count(".") + 1 for row in lean)
    needs = sum(sum(0 if w == "n-" else w.count(",") + 1 for w in row.split(" ; O ")[0].split() if w[0] == "n" and (w == "n-" or ":" in w))
                for row in lean)
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-10s %d of %d cases agree with the Lean definition (%d interactions, %d more refused, %d profiles, %d needs)"
              % (lang, n - len(diffs), n, seen, turned, profiles, needs))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
