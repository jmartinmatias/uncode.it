"""Compare the api-client with its Lean definition, on random cases.

The api-client's rules (proofs/lean/Uncode/Level3.lean: a client error is not tried again, a call
never reaches the service more than retries + 1 times, with the breaker open a call is refused at
once, transient failures are tried again until a success, every failed try counts for the breaker,
and a base URL and a path are joined with exactly one slash) are about `Uncode.L3.aCall` and
`Uncode.L3.aJoin`. This runs those definitions, through Lean's interpreter
(proofs/lean/diff/ApiClientDiff.lean), beside the client in Python, TypeScript and Go, each talking
to a fake service that answers from a list (200, 404, 503, a network error, a timeout), and
compares each call's result and the tries that reached the service, and the URL the service saw.
Not a proof that the code is right: a check that they agree.

    python3 scripts/api_client_diff.py [cases] [seed]        needs lean on PATH; node and go when present

Delays between tries are 0 here; their growth (doubling) is checked by each language's tests.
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
    answers = "".join(rng.choice("oooccssnnt") for _ in range(rng.randint(0, 10)))
    base = "http://svc" + rng.choice(["", "/", "//", "/api", "/api/"])
    path = rng.choice(["", "/", "x", "/x", "//x/y", "x/"])
    return {"k": rng.choice([0, 0, 1, 2, 3]), "retries": rng.randint(0, 3), "calls": rng.randint(1, 4),
            "answers": answers, "base": base, "path": path}


def lean_line(c):
    return "%d %d %d ; %s ; %s %s" % (c["k"], c["retries"], c["calls"], c["answers"], c["base"], c["path"])


def run_lean(cases):
    out = subprocess.run(["lake", "env", "lean", "--run", "diff/ApiClientDiff.lean"], cwd=LEAN,
                         input="".join(lean_line(c) + "\n" for c in cases), capture_output=True, text=True, timeout=1800)
    rows = [l for l in out.stdout.splitlines() if not l.startswith("diff/")]
    if out.returncode != 0 or len(rows) != len(cases):
        sys.exit("lean did not answer every case:\n" + out.stderr[-2000:])
    return rows


def said(code, status):
    if code == "ok":
        return "ok"
    if code == "HTTP_ERROR":
        return "client" if status is not None and status < 500 else "s"
    return {"NETWORK_ERROR": "n", "TIMEOUT": "t", "CIRCUIT_OPEN": "refused"}.get(code, "?" + str(code))


def run_python(cases, am=None):
    if am is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location("api_client_for_diff", os.path.join(ROOT, "implementations", "python", "level-3", "api-client", "__init__.py"))
        am = importlib.util.module_from_spec(spec)
        sys.modules["api_client_for_diff"] = am
        spec.loader.exec_module(am)

    async def one(c):
        answers = list(c["answers"])
        seen = {"tries": 0, "url": None}

        def transport(url, method, headers, body, timeout_s):
            seen["tries"] += 1
            seen["url"] = url
            a = answers.pop(0) if answers else "o"
            if a == "n":
                raise ConnectionError("refused")
            if a == "t":
                raise TimeoutError()
            return {"o": 200, "c": 404, "s": 503}[a], {}, {"v": 1}
        cb = am.CircuitBreakerConfig(failure_threshold=c["k"], reset_time_ms=10 ** 9) if c["k"] else None
        client = am.create_api_client(base_url=c["base"], max_attempts=c["retries"] + 1, delay_ms=0,
                                      circuit_breaker=cb, transport=transport)
        parts = []
        for i in range(c["calls"]):
            before = seen["tries"]
            r = await client.get(c["path"]) if i == 0 else await client.get("/again")
            word = "ok" if isinstance(r, am.Ok) else said(r.error.code, r.error.status)
            parts.append("%s%d" % (word, seen["tries"] - before))
            if i == 0:
                first_url = seen["url"]
        return ",".join(parts), first_url

    out = []
    for c in cases:
        calls, url = asyncio.run(one(c))
        out.append({"calls": calls, "url": url})
    return out


def run_other(cmd, cwd, cases):
    out = subprocess.run(cmd, cwd=cwd, input=json.dumps(cases), capture_output=True, text=True, timeout=1800)
    if out.returncode != 0:
        sys.exit("%s failed:\n%s" % (" ".join(cmd), (out.stdout + out.stderr)[-2000:]))
    return json.loads(out.stdout)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 600
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = run_lean(cases)
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "api_client_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "api_client_diff_go"), cases)
    bad = 0
    for lang, got in langs.items():
        diffs = []
        for i in range(n):
            calls, joined = lean[i].split("|")
            # The service sees the joined URL; only the first call's path varies.
            # A first call refused at once sends nothing, so there is no URL to compare.
            if got[i]["calls"] != calls or (got[i]["url"] is not None and got[i]["url"] != joined):
                diffs.append(i)
        bad += len(diffs)
        print("%-10s %d of %d cases agree with the Lean definition" % (lang, n - len(diffs), n))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
