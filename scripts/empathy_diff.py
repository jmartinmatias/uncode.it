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
The Rust and lunna empathies are models of these rules (pure functions; users, destinations and
error types are numbers, as in the Lean model): they answer every part of every case from the
interactions that are well formed. That an interaction that is not well formed (no user, a kind,
a complexity or a sentiment that does not exist, a time that is no number) is refused is left out
for them: a model is given numbers and has nothing to refuse, and the Lean definitions are not
given these either. Not a proof that the code is right: a check that they agree.

    python3 scripts/empathy_diff.py [cases] [seed]   needs lean on PATH; node, go and cargo when present
"""
import shutil
import sys

from diff_common import arguments, lean_rows, lunna_model, other_languages, python_brick, report, rust_rows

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


def run_python(cases):
    em = python_brick(10, "empathy")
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


def run_models(cases):
    """The Rust and lunna empathies are models: every answer is a function of the well formed
    interactions, which are all they are given (as the Lean driver)."""
    out = {}
    if shutil.which("cargo"):
        out["rust (model)"] = rust_rows(10, "empathy", [lean_line(c) for c in cases])
    fn = lunna_model(10, "empathy")

    def millionths(n, d):
        return (2 * n * 1000000 + d) // (2 * d) if d else 0   # as Lean divides by nothing

    def src(t):
        return "fb" if t is None else "e%d" % t
    rows = []
    for c in cases:
        # in the lunna model the value of a feedback is 1 when it is negative
        obs = tuple({"i": {"k": k, "ts": ts, "v": (1 if v == 2 else 0) if k == "f" else v}, "u": u}
                    for u, ts, k, v in c["obs"] if k != "x")
        parts = []
        for u in fn("users")(obs):
            xs = fn("of")(c["depth"], obs, u)
            head = "%d k%d" % (u, len(xs))
            if len(xs) < c["th"]:
                parts.append(head)
                continue
            navs, q, cx = len(fn("dests")(xs)), fn("queries")(xs), fn("cx_pref")(xs)
            parts.append(" ".join([
                head,
                "x%d" % fn("expertise")(xs),
                "t%d-%d" % (fn("first_seen")(xs), fn("last_seen")(xs)),
                "p" + (",".join("%d:%d:%d" % (x["d"], x["n"], millionths(x["n"], navs)) for x in fn("nav_prefs")(xs)) or "-"),
                "c" + ("-" if cx is None else "%d:%d:%d" % (cx, fn("count")(q, cx), millionths(fn("count")(q, cx), len(q)))),
                "g" + (",".join("%s:%d:%d" % ("l" if g["learn"] else "e", g["progress"], g["related"]) for g in fn("goals")(xs)) or "-"),
                "f" + (",".join("%s:%d:%d:%d" % (src(f["src"]), f["n"], f["sev"], f["last"]) for f in fn("frustrations")(xs)) or "-"),
                "n" + (",".join("%d:%d" % (n["kind"], n["conf"]) + ("" if n["fr"] is None else ":" + src(n["fr"]["src"]))
                                for n in fn("needs")(xs)) or "-"),
                "r" + (".".join(str(fn("priority")(n["conf"])) for n in fn("recs")(c["cap"], xs)) or "-"),
            ]))
        rows.append((" | ".join(parts) or "-") + " ; O " + (".".join(map(str, fn("profiles")(c["depth"], c["th"], obs))) or "-"))
    out["lunna (model)"] = rows
    return out


def main():
    n, rng = arguments(800, 20261207)
    cases = [some_case(rng) for _ in range(n)]
    lean = lean_rows("EmpathyDiff", [lean_line(c) for c in cases])
    langs = {"python": run_python(cases), **other_languages("empathy", cases), **run_models(cases)}
    seen = sum(sum(1 for o in c["obs"] if o[2] != "x") for c in cases)
    turned = sum(sum(1 for o in c["obs"] if o[2] == "x") for c in cases)
    profiles = sum(0 if row.endswith("; O -") else row.rsplit("; O ", 1)[1].count(".") + 1 for row in lean)
    needs = sum(sum(0 if w == "n-" else w.count(",") + 1 for w in row.split(" ; O ")[0].split() if w[0] == "n" and (w == "n-" or ":" in w))
                for row in lean)
    note = lambda lang: "%d interactions, %s, %d profiles, %d needs" % (
        seen, "the %d to refuse left out: a model has nothing to refuse" % turned if lang.endswith("(model)") else "%d more refused" % turned, profiles, needs)
    sys.exit(1 if report(langs, lean, lambda i: lean_line(cases[i]), note) else 0)


if __name__ == "__main__":
    main()
