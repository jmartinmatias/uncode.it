"""Compare the api-client with its Lean definition, on random cases.

The api-client's rules (proofs/lean/Uncode/Level3.lean: a client error is not tried again, a call
never reaches the service more than retries + 1 times, with the breaker open a call is refused at
once, transient failures are tried again until a success, every failed try counts for the breaker,
and a base URL and a path are joined with exactly one slash) are about `Uncode.L3.aCall` and
`Uncode.L3.aJoin`. This runs those definitions, through Lean's interpreter
(proofs/lean/diff/ApiClientDiff.lean), beside the client in Python, TypeScript and Go, each talking
to a fake service that answers from a list (200, 404, 503, a network error, a timeout), and
compares each call's result and the tries that reached the service, and the URL the service saw.
The api-client models in Rust and lunna (the service's answers are handed in as a list: there is
no network, no transport and no timer) answer the same: each call's result and tries, and the
joined URL, which for them is compared in every case, also when the first call is refused.
Not a proof that the code is right: a check that they agree.

    python3 scripts/api_client_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present

Delays between tries are 0 here; their growth (doubling) is checked by each language's tests.
"""
import asyncio
import shutil
import sys

from diff_common import arguments, lean_rows, lunna_model, other_languages, python_brick, report, rust_rows


def some_case(rng):
    answers = "".join(rng.choice("oooccssnnt") for _ in range(rng.randint(0, 10)))
    base = "http://svc" + rng.choice(["", "/", "//", "/api", "/api/"])
    path = rng.choice(["", "/", "x", "/x", "//x/y", "x/"])
    return {"k": rng.choice([0, 0, 1, 2, 3]), "retries": rng.randint(0, 3), "calls": rng.randint(1, 4),
            "answers": answers, "base": base, "path": path}


def lean_line(c):
    return "%d %d %d ; %s ; %s %s" % (c["k"], c["retries"], c["calls"], c["answers"], c["base"], c["path"])


def said(code, status):
    if code == "ok":
        return "ok"
    if code == "HTTP_ERROR":
        return "client" if status is not None and status < 500 else "s"
    return {"NETWORK_ERROR": "n", "TIMEOUT": "t", "CIRCUIT_OPEN": "refused"}.get(code, "?" + str(code))


def run_python(cases):
    am = python_brick(3, "api-client")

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


def run_models(cases):
    """The api-client models in Rust and lunna: the answers are a list handed in, nothing is sent.
    Each answer is the whole line of the Lean driver: the calls, `|`, the joined URL."""
    out = {}
    if shutil.which("cargo"):
        out["rust (model)"] = rust_rows(3, "api_client", [lean_line(c) for c in cases])
    fn = lunna_model(3, "api_client")
    names = {"o": "ok", "c": "c4", "s": "s5", "n": "net", "t": "tmo"}
    words = {"ok": "ok", "client": "client", "refused": "refused", "s5": "s", "net": "n", "tmo": "t"}
    points = lambda text: tuple(ord(ch) for ch in text)  # lunna cannot cut a text: the model joins lists of code points
    rows = []
    for c in cases:
        f, outs, parts = 0, tuple(names[a] for a in c["answers"]), []
        for _ in range(c["calls"]):
            r = fn("call")(c["k"], c["retries"], f, outs)
            f, outs = r["f"], r["outs"]
            parts.append("%s%d" % (words.get(r["result"], "?"), r["tries"]))
        joined = "".join(chr(p) for p in fn("a_join")(points(c["base"]), points(c["path"])))
        rows.append(",".join(parts) + "|" + joined)
    out["lunna (model)"] = rows
    return out


def main():
    n, rng = arguments(600, 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = lean_rows("ApiClientDiff", [lean_line(c) for c in cases])
    langs = {"python": run_python(cases), **other_languages("api_client", cases)}
    models = run_models(cases)
    langs.update(models)
    # The service sees the joined URL; only the first call's path varies. A first call refused at once
    # sends nothing, so there is no URL to compare: Lean's stands in for it.
    for lang in set(langs) - set(models):
        langs[lang] = ["%s|%s" % (g["calls"], l.split("|")[1] if g["url"] is None else g["url"]) for g, l in zip(langs[lang], lean)]
    note = lambda lang: "the answers are handed in; no network or timer" if lang in models else ""
    sys.exit(1 if report(langs, lean, lambda i: lean_line(cases[i]), note) else 0)


if __name__ == "__main__":
    main()
