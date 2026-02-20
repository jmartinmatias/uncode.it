# SCENARIOS: state-machine
# ⚠️ HOLDOUT

## S1: Initial state
- const m = stateMachine({ initial: "idle", states: { idle: { on: { START: "running" } }, running: { on: { STOP: "idle" } } } }); m.state() → "idle"

## S2: Valid transition
- m.send("START"); m.state() → "running"

## S3: Invalid event — error
- m.send("INVALID").isError() → true; m.state() → "running" (unchanged)

## S4: Guard blocks transition
- const m = stateMachine({ initial: "idle", states: { idle: { on: { GO: { target: "running", guard: (ctx) => ctx.ready } } }, running: {} }, context: { ready: false } }); m.send("GO").isError() → true; m.state() → "idle"

## S5: Guard allows transition
- m.context().ready = true; m.send("GO").isOk() → true; m.state() → "running"

## S6: Action modifies context
- const m = stateMachine({ initial: "idle", states: { idle: { on: { COUNT: { target: "idle", action: (ctx) => ctx.count++ } } } }, context: { count: 0 } }); m.send("COUNT"); m.send("COUNT"); m.context().count → 2

## S7: Entry/exit effects
- let log = []; const m = stateMachine({ initial: "a", states: { a: { exit: () => log.push("exit-a"), on: { GO: "b" } }, b: { entry: () => log.push("enter-b") } } }); m.send("GO"); log → ["exit-a", "enter-b"]

## S8: can() checks validity
- const m = stateMachine({ initial: "idle", states: { idle: { on: { START: "running" } }, running: {} } }); m.can("START") → true; m.can("STOP") → false

## S9: matches()
- m.matches("idle") → true; m.matches("running") → false

## S10: Event listener
- let transitions = []; m.on("transition", t => transitions.push(t)); m.send("START"); transitions → [{ from: "idle", to: "running", event: "START" }]

## S11: Serialization roundtrip
- const json = m.toJSON(); const m2 = stateMachine(config, json); m2.state() === m.state() → true

## S12: Reset
- m.send("START"); m.reset(); m.state() → "idle"
