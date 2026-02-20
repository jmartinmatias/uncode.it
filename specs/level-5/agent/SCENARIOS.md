# SCENARIOS: agent
# ⚠️ HOLDOUT

## S1: Simple task execution
- const a = agent({ name: "builder", tools: [calculator] }); (await a.run("What is 42 * 2?")).getOrElse("") → contains "84"

## S2: Multi-step planning
- await a.run("Fetch user 1, then send them a welcome email"); // planner creates 2 steps with dependency

## S3: Tool usage
- Agent calls api-client tool, receives result, incorporates into answer

## S4: Self-correction
- First tool call fails with 404; agent re-plans with different approach; succeeds on second attempt

## S5: Memory across runs
- await a.run("My name is JL"); await a.run("What is my name?"); // remembers "JL"

## S6: Safety — cost limit
- agent with maxCost: $0.10; task that would cost $1.00 → stops with cost limit error

## S7: Safety — tool allowlist
- agent with tools: [read-only]; task requiring write → error "tool not available"

## S8: Status during execution
- const p = a.run("complex task"); a.status() → { state: "executing", currentStep: "...", progress: 0.5 }

## S9: Events — tool calls observable
- let tools = []; a.on("tool:call", t => tools.push(t.name)); await a.run("fetch data"); tools.length ≥ 1

## S10: Multi-agent — agent as tool
- const researcher = agent({ tools: [webSearch] }); const writer = agent({ tools: [researcher] }); await writer.run("Research and write about X"); // writer delegates research to researcher

## S11: Stop mid-execution
- const p = a.run("long task"); a.stop(); // current step completes, remaining cancelled

## S12: The meta-test — agent builds a primitive
- const factory = agent({ tools: [fileWrite, codeExec, testRunner] }); await factory.run("Read specs/level-0/identity/SPEC.md and implement it in TypeScript. Run scenarios from SCENARIOS.md."); // agent writes code that passes all scenarios
