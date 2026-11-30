# SCENARIOS: task-engine
# ⚠️ HOLDOUT

(S2, S4-S9 rewritten 30 Nov 2026 to the API every language has: a step is `fn(input)`, with each dependency's output added to the input under its name; a step is tried again only when the engine is made with `retries` (Python also takes it per step); `run` gives the result, and a run's id is found with `list`. They used `fn(input, deps)`, a default retry and `run(...).id`, which no language had.)

## S1: Simple workflow
- engine.define("greet", [{ name: "build", fn: input => `Hello ${input.name}` }]); (await engine.run("greet", { name: "JL" })).getOrElse("") → "Hello JL"

## S2: Multi-step with dependencies
- engine.define("calc", [{ name: "fetch", fn: () => 5 }, { name: "double", fn: input => input.fetch * 2, dependsOn: ["fetch"] }]); (await engine.run("calc", {})).getOrElse(0) → 10

## S3: Parallel steps
- let order = []; engine.define("par", [{ name: "a", fn: async () => { await delay(100); order.push("a") }, parallel: true }, { name: "b", fn: async () => { order.push("b") }, parallel: true }, { name: "merge", fn: () => "done", dependsOn: ["a", "b"] }]); await engine.run("par", {}); order includes both "a" and "b"

## S4: Human-in-the-loop
- engine.define("approve", [{ name: "prepare", fn: () => "draft" }, { name: "review", type: "human" }, { name: "publish", fn: input => `published: ${input.review}`, dependsOn: ["review"] }]); const p = engine.run("approve", {}); // workflow pauses at "review"; const runId = engine.list()[0].id; engine.inject(runId, "review", "approved"); (await p).getOrElse("") → "published: approved"

## S5: Retry on failure
- const engine = taskEngine({ retries: 2 }); let attempts = 0; engine.define("retry", [{ name: "flaky", fn: () => { attempts++; if (attempts < 3) throw "fail"; return "ok" } }]); await engine.run("retry", {}); attempts → 3

## S6: Workflow status
- engine.run("slow-workflow", {}); const runId = engine.list()[0].id; engine.runId(runId).status → "running"

## S7: Cancel workflow
- engine.run("long", {}); const id = engine.list()[0].id; engine.cancel(id); engine.runId(id).status → "cancelled"

## S8: Pause and resume
- engine.run("long", {}); const id = engine.list()[0].id; engine.pause(id); // stops after current step; engine.resume(id); // continues

## S9: Step output flows to dependents
- engine.define("chain", [{ name: "a", fn: () => 10 }, { name: "b", fn: input => input.a + 5, dependsOn: ["a"] }, { name: "c", fn: input => input.b * 2, dependsOn: ["b"] }]); (await engine.run("chain", {})).getOrElse(0) → 30

## S10: Events
- let events = []; engine.on("step:complete", e => events.push(e.name)); await engine.run("greet", { name: "X" }); events → ["build"]

## S11: List workflows
- engine.list({ status: "completed" }).length ≥ 1
