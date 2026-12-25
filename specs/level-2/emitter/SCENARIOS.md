# SCENARIOS: emitter
# ⚠️ HOLDOUT

## S1: on + emit
- const e = emitter(); let v; e.on("click", data => v = data); e.emit("click", 42); v → 42

## S2: Multiple handlers
- const e = emitter(); let a = [], b = []; e.on("x", d => a.push(d)); e.on("x", d => b.push(d)); e.emit("x", 1); a → [1]; b → [1]

## S3: Unsubscribe
- const e = emitter(); let count = 0; const unsub = e.on("x", () => count++); e.emit("x"); unsub(); e.emit("x"); count → 1

## S4: once — fires once
- const e = emitter(); let count = 0; e.once("x", () => count++); e.emit("x"); e.emit("x"); count → 1

## S5: off removes handler
- const e = emitter(); let count = 0; const fn = () => count++; e.on("x", fn); e.off("x", fn); e.emit("x"); count → 0

## S6: off without handler removes all
- const e = emitter(); let count = 0; e.on("x", () => count++); e.on("x", () => count++); e.off("x"); e.emit("x"); count → 0

## S7: Emit with no handlers — no error
- const e = emitter(); e.emit("nonexistent", 42) → no error

## S8: Handler throws — others still run
- const e = emitter(); let ran = false; e.on("x", () => { throw "boom" }); e.on("x", () => ran = true); e.emit("x"); ran → true

## S9: Wildcard
- const e = emitter(); let log = []; e.on("*", (event, data) => log.push(event)); e.emit("a", 1); e.emit("b", 2); log → ["a", "b"]

## S10: Registration order preserved
- const e = emitter(); let order = []; e.on("x", () => order.push(1)); e.on("x", () => order.push(2)); e.emit("x"); order → [1, 2]

## S11: listeners
- const e = emitter(); const fn = () => {}; e.on("x", fn); e.listeners("x") → [fn]

## S12: clear
- const e = emitter(); e.on("x", () => {}); e.on("y", () => {}); e.clear(); e.listeners("x") → []; e.listeners("y") → []

## S13: off touches nobody else
- const e = emitter(); let told = []; const fns = [1, 2, 3].map((n) => () => told.push(n)); fns.forEach((fn) => e.on("x", fn)); e.off("x", fns[1]); e.emit("x"); told → [1, 3]
