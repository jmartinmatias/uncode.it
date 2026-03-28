---
reviewed: 2026-03-28
---

# OpenClaw Digital Twin — Scenarios

Behavioral scenarios that any implementation of the digital twin must satisfy.

---

## S1: Sensor ingestion — valid reading accepted
Given: encoder reading within declared range arrives from joint 3
Expected: reading normalized, validated, queued, and applied to state model within one tick
Must NOT: reading be dropped or delayed beyond tick interval

## S2: Sensor ingestion — out-of-range reading rejected
Given: temperature reading of 500°C (above max 120°C) arrives
Expected: reading rejected by validator; circuit-breaker tracking for that sensor; alert emitted
Must NOT: invalid reading be applied to state model

## S3: Drift detection — within threshold, no alert
Given: simulation predicts joint 2 position = 1.234 rad; actual reading = 1.237 rad (delta 0.003 rad)
Expected: delta recorded; no alert (below 0.01 rad WARNING threshold)
Must NOT: false positive alert for sub-threshold drift

## S4: Drift detection — WARNING threshold crossed
Given: joint 1 predicted = 1.000 rad; actual = 1.015 rad (delta 0.015 rad) for 5 consecutive readings
Expected: WARNING alert emitted to webhook + event bus; degraded health state
Must NOT: alert fire on first reading above threshold (requires 5 consecutive)

## S5: Auto-calibration — drift reduction > 50%, parameters applied
Given: sustained CRITICAL drift on joint 4; calibration collects 30s of data; adjusted DH parameters reduce drift from 0.08 to 0.03 rad (62.5% reduction)
Expected: new parameters applied; twin health transitions from critical to degraded; calibration success logged
Must NOT: parameters applied without validation against historical data

## S6: Auto-calibration — drift reduction < 50%, escalation
Given: calibration attempt produces adjusted parameters that reduce drift by only 30%
Expected: new parameters rejected; human operator notified via email; current parameters preserved
Must NOT: sub-threshold calibration result be silently applied

## S7: Control interface — unauthorized command rejected
Given: viewer-role token attempts POST /command
Expected: 403 Forbidden; command not forwarded to physical claw
Must NOT: viewer role execute physical commands

## S8: Simulation tick — completes within interval
Given: simulation tick interval = 10ms; physics model computation starts
Expected: simulation completes and predicted state produced within 10ms
Must NOT: tick overrun block next tick (timeout fires, partial result discarded, next tick starts)

## S9: Sensor offline — circuit-breaker opens
Given: sensor 2 fails to respond for 5 consecutive polls
Expected: circuit-breaker opens for sensor 2; last known good value frozen in state; alert emitted; polling suspended
Must NOT: failed sensor continue to corrupt state model with stale/zero readings

## S10: State history — replay available
Given: request for last 100 state snapshots via GET /state/history?last=100
Expected: 100 chronologically ordered ClawState objects returned
Must NOT: history exceed configured retention limit or return states out of order
