# Cross-Language Verification Report

Generated: 2026-03-14 01:30:19 UTC
Total runtime: 7.0s

## Summary

| Metric | Count |
|--------|-------|
| Total test runs | 30 |
| Pass | 10 |
| Fail | 10 |
| Error | 0 |
| Skip (runtime missing) | 10 |
| Missing (no implementation) | 0 |
| Behavioral divergences | 8 |
| Coverage gaps | 0 |

## Level 3 Coverage Matrix

| Primitive | TS | PY | GO |
|-----------|---:|---:|---:|
| api-client | **FAIL** | **FAIL** | SKIP |
| cache | PASS | **FAIL** | SKIP |
| middleware | PASS | **FAIL** | SKIP |
| monitor | PASS | **FAIL** | SKIP |
| pipeline | PASS | **FAIL** | SKIP |
| queue | PASS | **FAIL** | SKIP |
| router | PASS | **FAIL** | SKIP |
| state-machine | PASS | **FAIL** | SKIP |
| store | PASS | PASS | SKIP |
| worker | PASS | **FAIL** | SKIP |

## Divergences

### Behavioral Divergences

#### L3/cache

PASS in TS but FAIL in PY.
  PY:
      
        self._warn_or_fail_if_strict(f"Unknown config option: {key}\n")
    
    -- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
    =========================== short test summary info ============================
    ERROR level-3/cache/test_cache.py
    !!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
    ========================= 2 warnings, 1 error in 0.18s =========================

#### L3/middleware

PASS in TS but FAIL in PY.
  PY:
      
        self._warn_or_fail_if_strict(f"Unknown config option: {key}\n")
    
    -- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
    =========================== short test summary info ============================
    ERROR level-3/middleware/test_middleware.py
    !!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
    ========================= 2 warnings, 1 error in 0.18s =========================

#### L3/monitor

PASS in TS but FAIL in PY.
  PY:
      
        self._warn_or_fail_if_strict(f"Unknown config option: {key}\n")
    
    -- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
    =========================== short test summary info ============================
    ERROR level-3/monitor/test_monitor.py
    !!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
    ========================= 2 warnings, 1 error in 0.18s =========================

#### L3/pipeline

PASS in TS but FAIL in PY.
  PY:
    FAILED level-3/pipeline/test_pipeline.py::TestValidation::test_validation_rejects_invalid_input
    FAILED level-3/pipeline/test_pipeline.py::TestValidation::test_validation_passes_valid_input
    FAILED level-3/pipeline/test_pipeline.py::TestRetry::test_retry_succeeds_eventually
    FAILED level-3/pipeline/test_pipeline.py::TestRetry::test_retry_exhausted_returns_error
    FAILED level-3/pipeline/test_pipeline.py::TestEvents::test_events_fired_for_successful_pipeline
    FAILED level-3/pipeline/test_pipeline.py::TestEvents::test_events_fired_for_failed_pipeline
    FAILED level-3/pipeline/test_pipeline.py::TestImmutability::test_stage_returns_new_builder
    ================== 15 failed, 2 passed, 17 warnings in 0.07s ===================

#### L3/queue

PASS in TS but FAIL in PY.
  PY:
    FAILED level-3/queue/test_queue.py::TestPauseResume::test_messages_queued_while_paused
    FAILED level-3/queue/test_queue.py::TestDrain::test_drain_resolves_when_empty
    FAILED level-3/queue/test_queue.py::TestDrain::test_drain_immediate_if_empty
    FAILED level-3/queue/test_queue.py::TestMultipleConsumers::test_round_robin_distribution
    FAILED level-3/queue/test_queue.py::TestMultipleConsumers::test_unsubscribe_consumer
    FAILED level-3/queue/test_queue.py::TestEvents::test_consume_event_fires - Fa...
    FAILED level-3/queue/test_queue.py::TestEvents::test_drain_event_fires - Fail...
    ================== 14 failed, 5 passed, 16 warnings in 0.07s ===================

#### L3/router

PASS in TS but FAIL in PY.
  PY:
      
        self._warn_or_fail_if_strict(f"Unknown config option: {key}\n")
    
    -- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
    =========================== short test summary info ============================
    ERROR level-3/router/test_router.py
    !!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
    ========================= 2 warnings, 1 error in 0.18s =========================

#### L3/state-machine

PASS in TS but FAIL in PY.
  PY:
      
        self._warn_or_fail_if_strict(f"Unknown config option: {key}\n")
    
    -- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
    =========================== short test summary info ============================
    ERROR level-3/state-machine/test_state_machine.py
    !!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
    ========================= 2 warnings, 1 error in 0.20s =========================

#### L3/worker

PASS in TS but FAIL in PY.
  PY:
      
        self._warn_or_fail_if_strict(f"Unknown config option: {key}\n")
    
    -- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
    =========================== short test summary info ============================
    ERROR level-3/worker/test_worker.py
    !!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
    ========================= 2 warnings, 1 error in 0.18s =========================

## Detailed Results

### L3/api-client

| Language | Status | Exit Code | Duration |
|----------|--------|-----------|----------|
| TS | **FAIL** | 1 | 1.403s |
| PY | **FAIL** | 2 | 0.741s |
| GO | SKIP | -1 | 0.000s |

### L3/cache

| Language | Status | Exit Code | Duration |
|----------|--------|-----------|----------|
| TS | PASS | 0 | 1.388s |
| PY | **FAIL** | 2 | 0.622s |
| GO | SKIP | -1 | 0.000s |

### L3/middleware

| Language | Status | Exit Code | Duration |
|----------|--------|-----------|----------|
| TS | PASS | 0 | 1.138s |
| PY | **FAIL** | 2 | 0.618s |
| GO | SKIP | -1 | 0.000s |

### L3/monitor

| Language | Status | Exit Code | Duration |
|----------|--------|-----------|----------|
| TS | PASS | 0 | 1.349s |
| PY | **FAIL** | 2 | 0.619s |
| GO | SKIP | -1 | 0.000s |

### L3/pipeline

| Language | Status | Exit Code | Duration |
|----------|--------|-----------|----------|
| TS | PASS | 0 | 1.150s |
| PY | **FAIL** | 1 | 0.510s |
| GO | SKIP | -1 | 0.000s |

### L3/queue

| Language | Status | Exit Code | Duration |
|----------|--------|-----------|----------|
| TS | PASS | 0 | 1.443s |
| PY | **FAIL** | 1 | 0.519s |
| GO | SKIP | -1 | 0.000s |

### L3/router

| Language | Status | Exit Code | Duration |
|----------|--------|-----------|----------|
| TS | PASS | 0 | 1.653s |
| PY | **FAIL** | 2 | 0.634s |
| GO | SKIP | -1 | 0.000s |

### L3/state-machine

| Language | Status | Exit Code | Duration |
|----------|--------|-----------|----------|
| TS | PASS | 0 | 1.212s |
| PY | **FAIL** | 2 | 0.641s |
| GO | SKIP | -1 | 0.000s |

### L3/store

| Language | Status | Exit Code | Duration |
|----------|--------|-----------|----------|
| TS | PASS | 0 | 1.216s |
| PY | PASS | 0 | 0.525s |
| GO | SKIP | -1 | 0.000s |

### L3/worker

| Language | Status | Exit Code | Duration |
|----------|--------|-----------|----------|
| TS | PASS | 0 | 1.912s |
| PY | **FAIL** | 2 | 0.624s |
| GO | SKIP | -1 | 0.000s |
