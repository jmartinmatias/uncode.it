"""Compare the notification-system with its Lean definition, on random cases.

The notification rules (proofs/lean/Uncode/Level4.lean: the channel is the one named, else the
user's preferred one, else the default; an urgent message goes at once; any other message never
goes inside its user's quiet hours and is held less than a day; a message that is due at a tick is
sent then, so a held message is not lost; a cancelled message never goes) are about
`Uncode.L4.nSend`, `nTick` and `nCancel`. This runs those definitions, through Lean's interpreter
(proofs/lean/diff/NotificationDiff.lean), beside the notification system in Python, TypeScript and
Go, on one clock (minutes, in UTC), and compares every delivery: which message, on which channel,
at what time, in what order. The models of the rules in Rust and lunna answer the same cases (they
have no channels to send on and no clock: the time is passed in). Not a proof that the code is
right: a check that they agree.

    python3 scripts/notification_diff.py [cases] [seed]   needs lean on PATH; node, go and cargo when present
"""
import asyncio
import os
import shutil
import sys
import time

from diff_common import arguments, lean_rows, lunna_model, other_languages, python_brick, report, rust_rows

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


def said(held, sent):
    return " ".join(["h%s@%d" % h for h in held] + ["%s/%d/%d" % s for s in sent]) or "none"


def run_python(cases):
    nm = python_brick(4, "notification-system")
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


def run_models(cases):
    """The Rust and lunna notification systems are the model of the rules: no channels, the time passed in."""
    out = {}
    if shutil.which("cargo"):
        out["rust (model)"] = rust_rows(4, "notification", [lean_line(c) for c in cases])
    fn = lunna_model(4, "notification_system")
    send, tick, cancel, is_held, due_at = fn("send"), fn("tick"), fn("cancel"), fn("held"), fn("due_at")
    rows = []
    for c in cases:
        cfg = {"quiet": {str(u): None if q is None else {"s": q[0], "e": q[1]} for u, q in enumerate(c["quiet"])},
               "pref": {str(u): p for u, p in enumerate(c["pref"])}}
        st, held = {"sent": (), "waiting": ()}, []
        for op in c["ops"]:
            t = op[1]
            if op[0] in ("S", "D"):
                m = {"id": op[2], "user": str(op[3]), "urgent": op[4] == 1, "channel": op[5]}
                if op[0] == "S":
                    if is_held(cfg, m, t):
                        held.append((m["id"], due_at(cfg, m, t)))
                    st = send(cfg, st, m, t)
                else:  # scheduled: it waits until `at` under its key, as the Lean driver puts it
                    st = dict(st, waiting=st["waiting"] + ({"due": op[6], "key": op[7], "m": m},))
            elif op[0] == "C":
                st = cancel(st, op[2])
            else:
                st = tick(cfg, st, t)
        rows.append(said(held, [tuple(s) for s in st["sent"]]))
    out["lunna (model)"] = rows
    return out


def main():
    n, rng = arguments(800, 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = lean_rows("NotificationDiff", [lean_line(c) for c in cases])
    langs = {"python": run_python(cases), **other_languages("notification", cases, env={"TZ": "UTC"}), **run_models(cases)}
    held = sum(r.count("h") for r in lean)
    sys.exit(1 if report(langs, lean, lambda i: lean_line(cases[i]), "%d sends held by quiet hours" % held) else 0)


if __name__ == "__main__":
    main()
