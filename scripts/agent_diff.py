"""Compare the agent's guardrails with their Lean definition, on random cases.

The agent's rules (proofs/lean/Uncode/Level5.lean: a tool that is not allowed never runs and ends
the run; before every call the step limit and the cost limit hold, so a run never makes more calls
than the one or spends more than the other; what is spent is what the calls cost, failed tries
included; a step is tried at most `tries` times) are about `Uncode.L5.agRun`. This runs that
definition, through Lean's interpreter (proofs/lean/diff/AgentDiff.lean), beside the agent in
Python, TypeScript and Go, with a plan given by the test and tools that fail on chosen calls, and
compares every call made, in order, what was spent and how the run ended. The models of the rules
in Rust and lunna answer the same cases (they run no tools and no planner: the plan and which calls
fail are passed in). Not a proof that the code is right: a check that they agree.

    python3 scripts/agent_diff.py [cases] [seed]   needs lean on PATH; node, go and cargo when present
"""
import asyncio
import shutil
import sys

from diff_common import arguments, lean_rows, lunna_model, other_languages, python_brick, report, rust_rows


def some_case(rng):
    tools = [{"cost": rng.randint(0, 5), "allowed": rng.random() < 0.85,
              "fails": "".join(rng.choice("0001") for _ in range(rng.randint(0, 5)))} for _ in range(rng.randint(1, 4))]
    return {"maxCost": rng.randint(0, 25), "maxSteps": rng.randint(1, 12), "tries": rng.randint(1, 3), "tools": tools,
            "plan": [rng.randrange(len(tools)) for _ in range(rng.randint(1, 7))]}


def lean_line(c):
    tools = " ".join("%d:%d:%s" % (t["cost"], int(t["allowed"]), t["fails"]) for t in c["tools"])
    return "%d %d %d ; %s ; %s" % (c["maxCost"], c["maxSteps"], c["tries"], tools, " ".join(map(str, c["plan"])))


def run_python(cases):
    am = python_brick(5, "agent")

    async def one(c):
        calls, seen = [], {}

        def fn(i):
            def run(x):
                n = seen.get(i, 0)
                seen[i] = n + 1
                calls.append(i)
                if n < len(c["tools"][i]["fails"]) and c["tools"][i]["fails"][n] == "1":
                    raise RuntimeError("fail:%d" % i)
                return x
            return run
        tools = [am.SimpleTool(name="t%d" % i, _fn=fn(i), cost=t["cost"]) for i, t in enumerate(c["tools"])]
        plan = [am.PlanStep(name="s%d" % k, tool="t%d" % t, input_data="x", depends_on=["s%d" % (k - 1)] if k else [])
                for k, t in enumerate(c["plan"])]
        allowed = {"t%d" % i for i, t in enumerate(c["tools"]) if t["allowed"]}
        a = am.agent(am.AgentConfig(name="diff", tools=tools, planner=am.PlannerConfig(planner_fn=lambda task: plan),
                                    safety=am.SafetyConfig(max_cost=c["maxCost"], max_steps=c["maxSteps"], max_retries=c["tries"] - 1, tool_allowlist=allowed)))
        r = await a.run("task")
        if type(r).__name__ == "Ok":
            end = "ok"
        else:
            e = r.error
            while e is not None and not isinstance(e, am.SafetyError) and not str(e).startswith("fail:"):
                e = e.__cause__ or e.__context__
            if isinstance(e, am.SafetyError):
                end = "denied:%s" % e.tool[1:] if e.reason == "denied" else e.reason
            elif e is not None:
                end = "failed:%s" % str(e).split(":")[1]
            else:
                end = "?" + str(r.error)
        return "%s | %d | %s" % (",".join(map(str, calls)), round(a.status().total_cost), end)

    return [asyncio.run(one(c)) for c in cases]


def run_models(cases):
    """The Rust and lunna agents are the model of the guardrails: the plan and the failing calls passed in."""
    out = {}
    if shutil.which("cargo"):
        out["rust (model)"] = rust_rows(5, "agent", [lean_line(c) for c in cases])
    run = lunna_model(5, "agent")("run")
    rows = []
    for c in cases:
        cfg = {"max_cost": c["maxCost"], "max_steps": c["maxSteps"], "tries": c["tries"],
               "tools": tuple({"allowed": t["allowed"], "cost": t["cost"], "fails": tuple(f == "1" for f in t["fails"])} for t in c["tools"])}
        r = run(cfg, tuple(c["plan"]))
        rows.append("%s | %d | %s" % (",".join(map(str, r["st"]["calls"])), r["st"]["spent"], r["end"]))
    out["lunna (model)"] = rows
    return out


def main():
    n, rng = arguments(800, 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = lean_rows("AgentDiff", [lean_line(c) for c in cases])
    langs = {"python": run_python(cases), **other_languages("agent", cases), **run_models(cases)}
    ends = {}
    for r in lean:
        k = r.rsplit("| ", 1)[1].split(":")[0]
        ends[k] = ends.get(k, 0) + 1
    sys.exit(1 if report(langs, lean, lambda i: lean_line(cases[i]), "ends: %s" % (", ".join("%s %d" % kv for kv in sorted(ends.items())))) else 0)


if __name__ == "__main__":
    main()
