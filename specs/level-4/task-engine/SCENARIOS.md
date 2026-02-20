# SCENARIOS: task-engine
# ⚠️ HOLDOUT

## S1: Simple workflow
- engine.define("greet", [{ name: "build", fn: input => `Hello ${input.name}` }]); (await engine.run("greet", { name: "JL" })).getOrElse("") → "Hello JL"

## S2: Multi-step with dependencies
- engine.define("calc", [{ name: "fetch", fn: () => 5 }, { name: "double", fn: (_, deps) => deps.fetch * 2, dependsOn: ["fetch"] }]); (await engine.run("calc", {})).getOrElse(0) → 10

## S3: Parallel steps
- let order = []; engine.define("par", [{ name: "a", fn: async () => { await delay(100); order.push("a") }, parallel: true }, { name: "b", fn: async () => { order.push("b") }, parallel: true }, { name: "merge", fn: () => "done", dependsOn: ["a", "b"] }]); await engine.run("par", {}); order includes both "a" and "b"

## S4: Human-in-the-loop
- engine.define("approve", [{ name: "prepare", fn: () => "draft" }, { name: "review", type: "human" }, { name: "publish", fn: (_, deps) => `published: ${deps.review}`, dependsOn: ["review"] }]); const p = engine.run("approve", {}); // workflow pauses at "review"; engine.inject(runId, "review", "approved"); (await p).getOrElse("") → "published: approved"

## S5: Retry on failure
- let attempts = 0; engine.define("retry", [{ name: "flaky", fn: () => { attempts++; if (attempts < 3) throw "fail"; return "ok" } }]); await engine.run("retry", {}); attempts → 3

## S6: Workflow status
- const runId = engine.run("slow-workflow", {}).id; engine.runId(runId).status → "running"

## S7: Cancel workflow
- const p = engine.run("long", {}); engine.cancel(p.id); engine.runId(p.id).status → "cancelled"

## S8: Pause and resume
- const p = engine.run("long", {}); engine.pause(p.id); // stops after current step; engine.resume(p.id); // continues

## S9: Step output flows to dependents
- engine.define("chain", [{ name: "a", fn: () => 10 }, { name: "b", fn: (_, deps) => deps.a + 5, dependsOn: ["a"] }, { name: "c", fn: (_, deps) => deps.b * 2, dependsOn: ["b"] }]); (await engine.run("chain", {})).getOrElse(0) → 30

## S10: Events
- let events = []; engine.on("step:complete", e => events.push(e.name)); await engine.run("greet", { name: "X" }); events → ["build"]

## S11: List workflows
- engine.list({ status: "completed" }).length ≥ 1
