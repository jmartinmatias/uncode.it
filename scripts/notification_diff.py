"""Compare the notification-system with its Lean definition, on random cases.

The notification rules (proofs/lean/Uncode/Level4.lean: the channel is the one named, else the
user's preferred one, else the default; an urgent message goes at once; any other message never
goes inside its user's quiet hours and is held less than a day; a message that is due at a tick is
sent then, so a held message is not lost; a cancelled message never goes) are about
`Uncode.L4.nSend`, `nTick` and `nCancel`. This runs those definitions, through Lean's interpreter
(proofs/lean/diff/NotificationDiff.lean), beside the notification system in Python, TypeScript and
Go, on one clock (minutes, in UTC), and compares every delivery: which message, on which channel,
at what time, in what order. Not a proof that the code is right: a check that they agree.

    python3 scripts/notification_diff.py [cases] [seed]   needs lean on PATH; node and go when present
"""
import asyncio
import json
import os
import random
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")
CHANNELS = ["email", "sms", "push", "webhook"]


def some_case(rng):
    quiet = [rng.choice([None, None, (22, 7), (0, 6), (9, 17), (rng.randrange(24), rng.randrange(24))]) for _ in range(3)]
    pref = [rng.choice([None, None, 1, 2, 3]) for _ in range(3)]
    t, ops, n, keys = rng.randrange(0, 2880), [], 0, []
    for _ in range(rng.randint(1, 18)):
        t += rng.choice([0, 1, 30, 60, 180, 420, 700])
        r = rng.random()
        n += 1
        msg = [n, rng.randrange(3), int(rng.random() < 0.2), rng.choice([None, None, None, 0, 2])]
        if r < 0.35:
            ops.append(["S", t] + msg)
        elif r < 0.5:
            k = len(keys) + 1
            keys.append(k)
            ops.append(["D", t] + msg + [t + rng.choice([1, 30, 120, 600, 1500]), k])  # due strictly later
        elif r < 0.6 and keys:
            ops.append(["C", t, rng.choice(keys)])
        else:
            ops.append(["T", t])
    ops.append(["T", t + 3000])
    return {"quiet": quiet, "pref": pref, "ops": ops}


def lean_line(c):
    q = " ".join("-" if x is None else "%d-%d" % x for x in c["quiet"])
    p = " ".join("-" if x is None else str(x) for x in c["pref"])
    ops = " ".join(",".join("-" if v is None else str(v) for v in op) for op in c["ops"])
    return "%s | %s ; %s" % (q, p, ops)


def run_lean(cases):
    out = subprocess.run(["lake", "env", "lean", "--run", "diff/NotificationDiff.lean"], cwd=LEAN,
                         input="".join(lean_line(c) + "\n" for c in cases), capture_output=True, text=True, timeout=1800)
    rows = [l for l in out.stdout.splitlines() if not l.startswith("diff/")]
    if out.returncode != 0 or len(rows) != len(cases):
        sys.exit("lean did not answer every case:\n" + out.stderr[-2000:])
    return rows


def said(held, sent):
    return " ".join(["h%s@%d" % h for h in held] + ["%s/%d/%d" % s for s in sent]) or "none"


def load_python():
    import importlib.util
    spec = importlib.util.spec_from_file_location("ns_for_diff", os.path.join(ROOT, "implementations", "python", "level-4", "notification-system", "__init__.py"))
    nm = importlib.util.module_from_spec(spec)
    sys.modules["ns_for_diff"] = nm
    spec.loader.exec_module(nm)
    return nm


def run_python(cases, nm=None):
    nm = nm or load_python()
    os.environ["TZ"] = "UTC"
    time.tzset()

    async def one(c):
        clock, sent, held = [0], [], []

        def channel(i):
            return nm.ChannelConfig(name=CHANNELS[i], send=lambda to, body, data: sent.append((body, i, clock[0])), max_retries=0)
        ns = nm.notification_system(nm.NotificationConfig(
            channels={CHANNELS[i]: channel(i) for i in range(4)}, templates={"t": nm.TemplateConfig(name="t", body="{{id}}")},
            default_channel="email", now=lambda: clock[0] * 60.0))
        for u in range(3):
            q, p = c["quiet"][u], c["pref"][u]
            if q is not None or p is not None:
                ns.set_preferences("u%d" % u, nm.UserPreferences(user_id="u%d" % u, preferred_channel=None if p is None else CHANNELS[p],
                                                                quiet_hours=None if q is None else {"start": q[0], "end": q[1]}))
        keys = {}
        for op in c["ops"]:
            clock[0] = op[1]
            if op[0] in ("S", "D"):
                _, _, i, u, urg, ch = op[:6]
                m = nm.Notification(to="u%d" % u, template="t", data={"id": i}, priority="urgent" if urg else "normal",
                                    channel=None if ch is None else CHANNELS[ch])
                if op[0] == "S":
                    r = await ns.send(m)
                    held += [(i, round(x.deliver_at / 60)) for x in r.value if x.status == 'delayed']
                else:
                    keys[op[7]] = ns.schedule(m, op[6] * 60.0)
            elif op[0] == "C":
                ns.cancel(keys[op[2]])
            else:
                await ns.run_due()
        return said(held, sent)

    return [asyncio.run(one(c)) for c in cases]


def run_other(cmd, cwd, cases):
    out = subprocess.run(cmd, cwd=cwd, input=json.dumps(cases), capture_output=True, text=True, timeout=1800,
                         env={**os.environ, "TZ": "UTC"})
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
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "notification_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "notification_diff_go"), cases)
    bad = 0
    held = sum(r.count("h") for r in lean)
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-10s %d of %d cases agree with the Lean definition (%d sends held by quiet hours)" % (lang, n - len(diffs), n, held))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
