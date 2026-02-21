# SCENARIOS: bug-detector
# ⚠️ HOLDOUT

## S1: Healthy process — no alerts
- const bd = bugDetector({ type: 'function', fn: () => ({ status: 'ok', latency: 50 }) }, [{ name: 'slow', check: r => r.value.latency > 500, severity: 'warn' }], alertFn); bd.start(); await delay(200); bd.state() → 'healthy'; alerts.length → 0

## S2: Bug detected — alert fires immediately
- let latency = 50; const bd = bugDetector({ type: 'function', fn: () => ({ latency }) }, [{ name: 'slow', check: r => r.value.latency > 500, severity: 'warn' }], alertFn, { intervalMs: 50 }); bd.start(); latency = 800; await delay(100); alerts.length ≥ 1; alerts[0].rule → 'slow'; alerts[0].severity → 'warn'

## S3: State transition healthy → degraded
- Same as S2; bd.state() → 'degraded'

## S4: Critical severity → critical state
- const bd = bugDetector({ type: 'function', fn: () => null }, [{ name: 'crash', check: r => r.value === null, severity: 'critical' }], alertFn, { intervalMs: 50 }); bd.start(); await delay(100); bd.state() → 'critical'

## S5: Recovery — alert clears, state returns to healthy
- let broken = true; const bd = bugDetector({ type: 'function', fn: () => broken ? null : 'ok' }, [{ name: 'null-check', check: r => r.value === null, severity: 'warn' }], alertFn, { intervalMs: 50 }); bd.start(); await delay(100); broken = false; await delay(200); bd.state() → 'healthy'; recoveries.length ≥ 1

## S6: Cooldown suppresses duplicate alerts
- let alertCount = 0; const bd = bugDetector({ type: 'function', fn: () => 'bad' }, [{ name: 'always', check: () => true, severity: 'warn' }], () => alertCount++, { intervalMs: 20, cooldownMs: 500 }); bd.start(); await delay(200); alertCount → 1

## S7: Consecutive mode — requires N failures before alert
- let callCount = 0; let failing = true; const bd = bugDetector({ type: 'function', fn: () => { callCount++; return failing ? 'error' : 'ok'; } }, [{ name: 'persistent', check: r => r.value === 'error', severity: 'warn', consecutive: 3 }], alertFn, { intervalMs: 30 }); bd.start(); await delay(50); alerts.length → 0; await delay(100); alerts.length ≥ 1

## S8: Window mode — 3 out of 5 readings fail
- let counter = 0; const bd = bugDetector({ type: 'function', fn: () => { counter++; return counter % 2 === 0 ? 'fail' : 'ok'; } }, [{ name: 'flaky', check: r => r.value === 'fail', severity: 'warn', window: { size: 5, threshold: 3 } }], alertFn, { intervalMs: 30 }); bd.start(); await delay(300); // depends on fail ratio

## S9: Probe crash doesn't crash detector
- const bd = bugDetector({ type: 'function', fn: () => { throw new Error('boom'); } }, [{ name: 'error', check: r => r.error !== undefined, severity: 'critical' }], alertFn, { intervalMs: 50 }); bd.start(); await delay(200); bd.state() !== undefined; // detector still running

## S10: Circuit breaker — too many failures → dead state
- const bd = bugDetector({ type: 'function', fn: () => { throw 'fail'; } }, [{ name: 'crash', check: r => r.error !== undefined, severity: 'critical' }], alertFn, { intervalMs: 20, circuitBreaker: { threshold: 3, resetMs: 500 } }); bd.start(); await delay(200); bd.state() → 'dead'

## S11: Manual one-shot check
- const bd = bugDetector({ type: 'function', fn: () => 42 }, [], alertFn); const result = await bd.check(); result.value → 42; result.responseMs > 0

## S12: Multiple rules — independent evaluation
- const bd = bugDetector({ type: 'function', fn: () => ({ latency: 600, errors: 10 }) }, [{ name: 'slow', check: r => r.value.latency > 500, severity: 'warn' }, { name: 'errors', check: r => r.value.errors > 5, severity: 'critical' }], alertFn, { intervalMs: 50 }); bd.start(); await delay(100); alerts.filter(a => a.rule === 'slow').length ≥ 1; alerts.filter(a => a.rule === 'errors').length ≥ 1; bd.state() → 'critical'

## S13: Hot-add rule at runtime
- const bd = bugDetector({ type: 'function', fn: () => ({ x: 100 }) }, [], alertFn, { intervalMs: 50 }); bd.start(); await delay(100); alerts.length → 0; bd.addRule({ name: 'high-x', check: r => r.value.x > 50, severity: 'warn' }); await delay(100); alerts.length ≥ 1

## S14: Stop halts all probing
- const bd = bugDetector({ type: 'function', fn: () => 1 }, [], alertFn, { intervalMs: 30 }); bd.start(); await delay(100); const count = bd.history().length; bd.stop(); await delay(200); bd.history().length → count

## S15: History records all readings
- const bd = bugDetector({ type: 'function', fn: () => Math.random() }, [], alertFn, { intervalMs: 30, maxHistory: 10 }); bd.start(); await delay(400); bd.history().length → 10 (capped at maxHistory)

## S16: alertFn receives full context
- const bd = bugDetector({ type: 'function', fn: () => 'bad' }, [{ name: 'always-bad', check: () => true, severity: 'warn' }], (alert) => { expect(alert.rule).toBe('always-bad'); expect(alert.severity).toBe('warn'); expect(alert.reading).toBeDefined(); expect(alert.history).toBeDefined(); expect(alert.timestamp).toBeGreaterThan(0); expect(alert.message).toContain('always-bad'); }, { intervalMs: 50 }); bd.start(); await delay(100);

## S17: HTTP target — probe via fetch
- const server = mockServer(200, { status: 'ok' }); const bd = bugDetector({ type: 'http', url: server.url }, [{ name: 'non-200', check: r => r.value.status !== 200, severity: 'critical' }], alertFn, { intervalMs: 100 }); bd.start(); await delay(200); bd.state() → 'healthy'; server.setStatus(500); await delay(200); bd.state() → 'critical'
