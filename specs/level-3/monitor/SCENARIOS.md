# SCENARIOS: monitor
# ⚠️ HOLDOUT

## S1: Basic monitoring
- let value = 50; const m = monitor(() => value, { intervalMs: 50, thresholds: { high: { check: v => v > 80, severity: "warn" } } }); m.start(); await delay(100); m.status() → "healthy"

## S2: Threshold breach triggers alert
- value = 90; await delay(100); m.status() → "degraded"

## S3: Alert event
- let alerts = []; m.on("alert", a => alerts.push(a.severity)); value = 95; await delay(100); alerts includes "warn"

## S4: Recovery event
- let recovered = false; m.on("recovery", () => recovered = true); value = 50; await delay(100); recovered → true; m.status() → "healthy"

## S5: Manual check
- const m = monitor(async () => 42); const r = await m.check(); r.isOk() → true

## S6: Cooldown suppresses duplicate alerts
- let alertCount = 0; const m = monitor(() => 100, { intervalMs: 20, cooldownMs: 200, thresholds: { high: { check: v => v > 50, severity: "warn" } } }); m.on("alert", () => alertCount++); m.start(); await delay(150); alertCount → 1

## S7: Critical severity
- const m = monitor(() => 100, { intervalMs: 50, thresholds: { danger: { check: v => v > 90, severity: "critical" } } }); m.start(); await delay(100); m.status() → "critical"

## S8: History
- const m = monitor(() => Math.random(), { intervalMs: 50 }); m.start(); await delay(200); m.history().length ≥ 3

## S9: Probe error
- let errors = []; const m = monitor(() => { throw "fail" }, { intervalMs: 50 }); m.on("error", e => errors.push(e)); m.start(); await delay(100); errors.length ≥ 1

## S10: Stop
- const m = monitor(() => 1, { intervalMs: 50 }); m.start(); m.stop(); const count = m.history().length; await delay(200); m.history().length → count (no new readings)
