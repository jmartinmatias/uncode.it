"""Compare the auth system with its Lean definition, on random cases.

The auth system's rules (proofs/lean/Uncode/Level4.lean: a revoked session never acts again, a
session past its end never acts, refreshing ends the old session, a role the permission table does
not list may do nothing, a locked-out user cannot log in, the lockout is per user) are about
`Uncode.L4.aStep` and `Uncode.L4.aMay`. This runs those definitions, through Lean's interpreter
(proofs/lean/diff/AuthDiff.lean), beside the auth system in Python, TypeScript and Go, on the same
clock, and compares every answer: each login (opened, locked out, refused), each refresh, and each
"may this session read / write" asked of sessions that are open, revoked, refreshed or past their
end. Not a proof that the code is right: a check that they agree.

    python3 scripts/auth_diff.py [cases] [seed]        needs lean on PATH; node and go when present

Token signatures, API keys and the middleware are outside the model.
"""
import asyncio
import json
import os
import random
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")


def some_case(rng):
    if rng.random() < 0.3:
        # One user's logins over time, so lockouts start, end and start again.
        t, ops = 0, []
        for _ in range(rng.randint(3, 14)):
            t += rng.choice([0, 1, 2, 4, 8, 21])
            ops.append("l1%s@%d" % ("g" if rng.random() < 0.3 else "b", t))
        return {"ttl": 10, "max": rng.randint(1, 3), "lock": rng.choice([2, 7, 20]), "empty": 0, "ops": ops}
    t, ops, opened = 0, [], 0
    for _ in range(rng.randint(1, 14)):
        t += rng.choice([0, 0, 1, 2, 3, 5, 9])
        k = rng.random()
        if k < 0.35 or opened == 0:
            ops.append("l%d%s@%d" % (rng.randint(0, 1), "g" if rng.random() < 0.6 else "b", t))
            opened += 1  # an upper bound; the asks may name sessions that never opened
        elif k < 0.5:
            ops.append("r%d" % rng.randrange(opened))
        elif k < 0.65:
            ops.append("f%d@%d" % (rng.randrange(opened), t))
            opened += 1
        else:
            ops.append("a%d%s@%d" % (rng.randrange(opened), rng.choice("rw"), t))
    return {"ttl": rng.choice([3, 10, 30]), "max": rng.randint(1, 3), "lock": rng.choice([2, 7, 20]),
            "empty": 1 if rng.random() < 0.15 else 0, "ops": ops}


def lean_line(c):
    return "%d %d %d %d ; %s" % (c["ttl"], c["max"], c["lock"], c["empty"], " ".join(c["ops"]))


def run_lean(cases):
    out = subprocess.run(["lake", "env", "lean", "--run", "diff/AuthDiff.lean"], cwd=LEAN,
                         input="".join(lean_line(c) + "\n" for c in cases), capture_output=True, text=True, timeout=1800)
    rows = [l for l in out.stdout.splitlines() if not l.startswith("diff/")]
    if out.returncode != 0 or len(rows) != len(cases):
        sys.exit("lean did not answer every case:\n" + out.stderr[-2000:])
    return rows


def parse(op):
    """('l', user, good, t) | ('r', k) | ('f', k, t) | ('a', k, act, t)"""
    if op[0] == "l":
        return ("l", int(op[1]), op[2] == "g", int(op.split("@")[1]))
    if op[0] == "r":
        return ("r", int(op[1:]))
    if op[0] == "f":
        k, t = op[1:].split("@")
        return ("f", int(k), int(t))
    body, t = op[1:].split("@")
    return ("a", int(body[:-1]), "write" if body[-1] == "w" else "read", int(t))


def run_python(cases, am=None):
    if am is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location("auth_for_diff", os.path.join(ROOT, "implementations", "python", "level-4", "auth-system", "__init__.py"))
        am = importlib.util.module_from_spec(spec)
        sys.modules["auth_for_diff"] = am
        spec.loader.exec_module(am)

    async def one(c):
        clock = [0.0]
        perms = {} if c["empty"] else {"admin": ["*"], "user": ["read"]}
        a = am.auth_system(am.AuthConfig(session_ttl_s=c["ttl"], max_failed_attempts=c["max"], lockout_duration_s=c["lock"],
                                         permissions=perms, now=lambda: clock[0], password_iterations=1))
        a.register_user("u0", "pw", ["admin"])
        a.register_user("u1", "pw", ["user"])
        sessions, out = [], []
        for op in map(parse, c["ops"]):
            if op[0] == "l":
                clock[0] = op[3]
                r = await a.authenticate({"type": "jwt", "username": "u%d" % op[1], "password": "pw" if op[2] else "nope"})
                if isinstance(r, am.Ok):
                    sessions.append(r.value); out.append("ok")
                else:
                    out.append("locked" if r.error.code == "LOCKED" else "bad")
            elif op[0] == "r":
                if op[1] < len(sessions):
                    a.revoke(sessions[op[1]].session_id)
                out.append("-")
            elif op[0] == "f":
                clock[0] = op[2]
                r = await a.refresh(sessions[op[1]]) if op[1] < len(sessions) else None
                if r is not None and isinstance(r, am.Ok):
                    sessions.append(r.value); out.append("ok")
                else:
                    out.append("no")
            else:
                clock[0] = op[3]
                ok = op[1] < len(sessions) and isinstance(await a.authorize(sessions[op[1]], op[2]), am.Ok)
                out.append("1" if ok else "0")
        return " ".join(out)

    return [asyncio.run(one(c)) for c in cases]


def run_other(cmd, cwd, cases):
    payload = [{**c, "ops": [list(parse(o)) for o in c["ops"]]} for c in cases]
    out = subprocess.run(cmd, cwd=cwd, input=json.dumps(payload), capture_output=True, text=True, timeout=1800)
    if out.returncode != 0:
        sys.exit("%s failed:\n%s" % (" ".join(cmd), (out.stdout + out.stderr)[-2000:]))
    return json.loads(out.stdout)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 800
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = run_lean(cases)
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "auth_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "auth_diff_go"), cases)
    bad = 0
    asks = sum(r.split().count("1") + r.split().count("0") for r in lean)
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-10s %d of %d cases agree with the Lean definition (%d questions asked)" % (lang, n - len(diffs), n, asks))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
