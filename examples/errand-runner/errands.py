"""Errand runner for an AI agent, built from uncode.it bricks.

  python3 errands.py <work folder>

The work folder holds: rules.json (gate rules "small" and "big"), inbox/ (request slips),
log.json (the keeper's log, made on first run) and effects.txt (the outside world).
One run: take the slips in, run every allowed errand (2 at a time, each effect tried up to 3 times),
print an audit and one line per errand.
"""
import asyncio
import json
import os
import sys
import threading
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "implementations", "python"))
from bricks import brick  # noqa: E402

keeper = brick(4, "keeper")
worker_brick = brick(3, "worker")

LIVE = {"now": 0, "peak": 0, "lock": threading.Lock()}  # how many effects run at once
ATTEMPTS = {}  # errand id -> attempts made in this process (only used to simulate failures)


def effect_for(work):
    """The effect handed to keeper.act: append one line. The keeper tries it up to 3 times."""

    def append_line(req):
        payload = (req["data"] or {}).get("payload") or {}
        n = ATTEMPTS[req["id"]] = ATTEMPTS.get(req["id"], 0) + 1
        if n <= payload.get("fail_times", 0):          # test hook: fail before touching the world
            raise RuntimeError("simulated failure %d" % n)
        with open(os.path.join(work, "effects.txt"), "a") as f:
            f.write("%s %s\n" % (req["id"][:8], req["what"]))
            f.flush()
            os.fsync(f.fileno())
        if payload.get("crash"):                        # test hook: die after the effect, before "done"
            os._exit(3)
        return {"line": req["what"], "attempts": n}

    def effect(req):
        with LIVE["lock"]:
            LIVE["now"] += 1
            LIVE["peak"] = max(LIVE["peak"], LIVE["now"])
        try:
            time.sleep(((req["data"] or {}).get("payload") or {}).get("sleep_ms", 0) / 1000)  # test hook
            return append_line(req)
        finally:
            with LIVE["lock"]:
                LIVE["now"] -= 1

    return effect


async def run_allowed(work, log, rules):
    """Run every allowed errand through the worker brick, at most 2 at a time."""
    effect = effect_for(work)

    async def task(errand_id):
        # keeper.act is blocking (file lock, fsync, the effect itself): keep it off the event loop
        # attempts=3: a failed append_line has written nothing, so trying again is safe
        outcome = await asyncio.to_thread(keeper.act, log, rules, errand_id, effect, None, 3, 10)
        if not outcome["ok"]:
            raise RuntimeError(outcome["reason"])
        return outcome["result"]

    # retries=0 on purpose: once act has recorded a failure the gate never lets it start again.
    # The tries belong to the keeper (attempts=3 above), not to the worker.
    w = worker_brick.worker(task, concurrency=2, retries=0)
    w.start()
    allowed = [r["id"] for r in keeper.requests(log, rules) if r["status"] == "allowed"]
    results = await asyncio.gather(*(w.submit(i) for i in allowed))
    await w.stop()
    return dict(zip(allowed, results))


def main(work):
    log, inbox = os.path.join(work, "log.json"), os.path.join(work, "inbox")
    with open(os.path.join(work, "rules.json")) as f:
        rules = json.load(f)
    os.makedirs(inbox, exist_ok=True)
    keeper.open_log(log)  # creates it if missing; safe when two runners start together

    taken = keeper.ingest(log, rules, inbox)
    print("ingest: taken=%d refused=%d known=%d" % (len(taken["taken"]), len(taken["refused"]), taken["known"]))
    ran = asyncio.run(run_allowed(work, log, rules))
    print("ran this time: %d (at most %d at once)" % (len(ran), LIVE["peak"]))

    audit = keeper.audit(log, rules)
    print("audit: ok=%s at=%s reason=%s" % (audit["ok"], audit["at"], audit["reason"]))
    for r in keeper.requests(log, rules):
        print("%s  %-8s rule=%-5s who=%-8s approvals=%s  %s"
              % (r["id"][:8], r["status"], r["rule"], r["who"], ",".join(r["approvals"]) or "-", r["what"]))
    return 0 if audit["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
