# SCENARIOS: pipeline
# ⚠️ HOLDOUT

## S1: Simple two-stage
- const p = pipeline().stage("double", x => x * 2).stage("add10", x => x + 10).build(); (await p.run(5)).getOrElse(0) → 20

## S2: Stage failure stops pipeline
- const p = pipeline().stage("ok", x => x).stage("fail", x => { throw "boom" }).stage("never", x => x).build(); const r = await p.run(1); r.isError() → true

## S3: Error includes stage info
- const r = await p.run(1); r.match({ error: e => e.stage }) → "fail"

## S4: Rollback on failure
- let rolled = []; const p = pipeline().stage("a", x => x, { rollback: () => rolled.push("a") }).stage("b", x => x, { rollback: () => rolled.push("b") }).stage("c", x => { throw "fail" }).build(); await p.run(1); rolled → ["b", "a"]

## S5: Validation
- const p = pipeline().stage("process", x => x * 2, { validate: x => x > 0 ? ok(x) : error("must be positive") }).build(); (await p.run(-1)).isError() → true; (await p.run(5)).getOrElse(0) → 10

## S6: Stage retry
- let attempt = 0; const p = pipeline().stage("flaky", x => { attempt++; if (attempt < 3) throw "fail"; return x * 2 }, { retry: 3 }).build(); (await p.run(5)).getOrElse(0) → 10

## S7: Stage timeout
- const p = pipeline().stage("slow", async x => { await delay(5000); return x }, { timeout: 100 }).build(); (await p.run(1)).isError() → true

## S8: Events
- let events = []; const p = pipeline().stage("a", x => x * 2).build(); p.on("stage:complete", e => events.push(e.name)); await p.run(5); events → ["a"]

## S9: runDry
- const p = pipeline().stage("fetch", x => x).stage("transform", x => x).stage("save", x => x).build(); p.runDry(1) → ["fetch", "transform", "save"]

## S10: Three stages compose types
- const p = pipeline().stage("parse", s => parseInt(s)).stage("double", n => n * 2).stage("stringify", n => `Result: ${n}`).build(); (await p.run("21")).getOrElse("") → "Result: 42"

## S11: Empty pipeline is identity
- const p = pipeline().build(); (await p.run(42)).getOrElse(0) → 42
