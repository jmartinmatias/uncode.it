# SPEC: OpenClaw Digital Twin

## Purpose

An autonomous digital twin of the OpenClaw robotic system. Mirrors the physical claw in real-time: ingests sensor data, maintains a synchronized state model, runs physics simulation for prediction, detects anomalies between twin and reality, and provides a control interface for remote operation and testing.

The twin is not a monolith — it is pure composition from uncode.it primitives L0-L6.

---

## Architecture

```
                    ┌─────────────────────────────────────┐
                    │         OpenClaw Digital Twin        │
                    │                                     │
  Physical Claw ──► │  Ingestion ──► State Model ──► API  │ ◄── Operators
  (sensors/cams)    │      │              │              │
                    │      ▼              ▼              │
                    │  Event Bus    Simulation Engine     │
                    │      │              │              │
                    │      ▼              ▼              │
                    │  Anomaly ◄── Drift Detector        │
                    │  Detector         │                │
                    │      │            ▼                │
                    │      ▼       Auto-Calibrate        │
                    │  Alerts ──► Notification           │
                    └─────────────────────────────────────┘
```

---

## Subsystems

### 1. Sensor Ingestion Pipeline

Continuously reads sensor data from the physical claw and normalizes it into the twin's internal format.

**Data sources:**
- Joint encoders (position, velocity) — 6 axes
- Force/torque sensor (end effector) — 6 DOF
- Camera feeds (optional, frame metadata only — not pixel processing)
- Temperature sensors (motor thermal)
- Gripper state (open %, force)

**Composed from:**
- L4 `data-pipeline` — extract→transform→load flow
  - Extract: poll sensor APIs or consume sensor stream
  - Transform: normalize units, filter noise (rolling average), validate ranges
  - Load: push to state model
- L3 `queue` — buffer sensor readings during processing spikes
- L2 `validator` — reject out-of-range readings (e.g., joint angle > max)
- L2 `circuit-breaker` — stop polling a dead sensor, alert, recover when it comes back
- L1 `retry` — transient sensor read failures
- L1 `debounce` — prevent flooding on high-frequency sensors

**Interface:**
```
SensorConfig:
  id: string
  type: 'encoder' | 'force' | 'temperature' | 'gripper' | 'camera'
  source: { url: string, protocol: 'http' | 'mqtt' | 'websocket' | 'poll' }
  pollIntervalMs: number
  range: { min: number, max: number }
  noiseFilter: { type: 'rolling_avg' | 'kalman' | 'none', windowSize: number }

SensorReading:
  sensorId: string
  timestamp: number (epoch ms)
  value: number | number[] | Record<string, number>
  raw: unknown (original sensor payload)
  quality: 'good' | 'degraded' | 'stale'
```

---

### 2. State Model

The synchronized representation of the claw's current physical state. Single source of truth for all downstream consumers.

**State shape:**
```
ClawState:
  timestamp: number
  joints: JointState[6]
    position: number (radians)
    velocity: number (rad/s)
    torque: number (Nm)
    temperature: number (celsius)
    mode: 'idle' | 'moving' | 'holding' | 'error'
  endEffector:
    position: Vec3 { x, y, z } (meters, world frame)
    orientation: Quaternion { w, x, y, z }
    force: Vec3
    torque: Vec3
  gripper:
    openPercent: number (0-100)
    grippingForce: number (newtons)
    hasObject: boolean
  system:
    powerState: 'off' | 'standby' | 'active' | 'emergency_stop'
    uptime: number (seconds)
    errors: Error[]
```

**Composed from:**
- L3 `store` — immutable state container with undo/redo history
  - Subscribe for real-time updates
  - Lens-based access for subsystem reads (joints[2].position)
  - Transaction batching (all sensors in one tick update atomically)
- L3 `state-machine` — system power state transitions
  - off → standby → active → emergency_stop
  - Guards: cannot go active if any joint in error
  - Effects: log transitions, emit events
- L2 `lens` — focused reads/writes into nested state (joints[i].position)
- L2 `emitter` — state change events for subscribers

**Update protocol:**
1. Sensor readings arrive via ingestion pipeline
2. State model validates consistency (no impossible transitions)
3. Batch update applied atomically via store transaction
4. Subscribers notified (simulation engine, anomaly detector, API)
5. History entry pushed for replay/debugging

---

### 3. Simulation Engine

Runs a simplified physics model of the claw to predict future states. Used for:
- Motion planning validation (will this trajectory collide?)
- Predictive maintenance (torque trending toward limit?)
- Drift detection (simulation diverges from reality = something wrong)

**Physics model:**
- Forward kinematics: joint angles → end effector position/orientation (DH parameters)
- Inverse dynamics: desired motion → required torques
- Thermal model: torque × time → temperature rise (first-order ODE)
- Collision detection: end effector + object bounding boxes

**Composed from:**
- L3 `pipeline` — sequential simulation stages:
  1. Read current state from store
  2. Apply forward kinematics
  3. Compute predicted end effector pose
  4. Run thermal model
  5. Check collision constraints
  6. Output predicted state
- L3 `worker` — parallel simulation for multi-scenario planning
- L3 `cache` — memoize DH parameter matrices (they don't change)
- L2 `result` — Ok(predicted_state) | Err(collision | singularity | thermal_limit)
- L1 `timeout` — simulation must complete within tick interval

**Interface:**
```
simulate(currentState, deltaT) → Result<PredictedState, SimulationError>
plan(currentState, targetPose, constraints) → Result<Trajectory, PlanError>
  Trajectory: JointState[][] (sequence of joint configurations)
```

---

### 4. Drift Detector

Compares simulation predictions with actual sensor readings. When they diverge beyond threshold, something is wrong — either the physical claw has changed (wear, damage, miscalibration) or the model is inaccurate.

**Drift metrics:**
- Position drift: |predicted.position - actual.position| per joint
- Force drift: |predicted.force - actual.force| at end effector
- Thermal drift: |predicted.temperature - actual.temperature| per motor
- Timing drift: predicted.timestamp vs actual.timestamp skew

**Composed from:**
- L4 `bug-detector` — anomaly detection with rules:
  - Position drift > 0.01 rad for > 5 consecutive readings → WARNING
  - Position drift > 0.05 rad → CRITICAL
  - Force drift > 5N sustained → WARNING (possible collision or payload change)
  - Thermal drift > 10°C → CRITICAL (motor issue)
  - State machine transition mismatch → CRITICAL
- L3 `monitor` — polling comparison at simulation tick rate
- L2 `stream` — continuous drift metric feed
- L1 `filter` — only pass readings that exceed threshold
- L1 `map` — transform raw readings to drift metrics

**Health states:** healthy → degraded → critical → disconnected

---

### 5. Control Interface

REST/WebSocket API for operators and external systems to interact with the twin.

**Endpoints:**
```
GET  /state                    → current ClawState
GET  /state/joints/:id        → single joint state
GET  /state/history?last=100   → historical states
POST /command                  → send control command to physical claw
POST /simulate                 → run simulation without executing
GET  /health                   → twin health (all subsystem status)
WS   /stream                   → real-time state updates via WebSocket
GET  /drift                    → current drift metrics
GET  /drift/history            → drift history
POST /calibrate                → trigger auto-calibration
GET  /metrics                  → system metrics (latency, throughput, uptime)
```

**Composed from:**
- L4 `api-gateway` — HTTP routing, middleware, rate limiting, CORS
- L4 `auth-system` — operator authentication (JWT), role-based authorization
  - Roles: viewer (read state), operator (send commands), admin (calibrate, configure)
- L4 `event-bus` — WebSocket subscription routing
- L3 `router` — path parameter extraction (/joints/:id)
- L3 `middleware` — request logging, timing, error formatting
- L3 `cache` — cache state snapshots for high-frequency GET /state

---

### 6. Alert & Notification System

Delivers alerts when anomalies are detected.

**Alert channels:**
- Webhook (to operator dashboard)
- Email (for critical/emergency)
- Event bus (for internal subscribers)
- Log (structured JSON for observability)

**Alert rules:**
- Drift WARNING → webhook + event bus
- Drift CRITICAL → webhook + email + event bus
- Sensor offline → webhook + event bus
- Emergency stop → all channels
- Calibration drift > threshold → email + event bus

**Composed from:**
- L4 `notification-system` — multi-channel delivery with templates
- L4 `event-bus` — internal event routing
- L3 `queue` — buffer alerts during delivery spikes
- L2 `emitter` — alert event emission

---

### 7. Auto-Calibration

When drift is detected, the twin can recalibrate its model by adjusting DH parameters, friction coefficients, or thermal constants to match observed reality.

**Calibration strategy:**
1. Collect N readings where drift exceeds threshold
2. Compute parameter adjustments using least-squares fit
3. Run simulation with adjusted parameters on historical data
4. If adjusted model reduces drift by > 50%, accept new parameters
5. If not, escalate to human operator

**Composed from:**
- L4 `task-engine` — calibration workflow as DAG:
  1. Collect drift data (depends on: drift detector)
  2. Compute adjustments (depends on: collect)
  3. Validate adjustments (depends on: compute) — parallel with step 4
  4. Run regression test (depends on: compute)
  5. Apply or escalate (depends on: validate + regression)
- L4 `data-pipeline` — historical data replay for validation
- L3 `store` — persist calibration parameters with undo
- L2 `result` — Ok(new_params) | Err(calibration_failed)

---

## Composition Map

Every subsystem maps to existing uncode.it primitives:

```
Digital Twin
├── Sensor Ingestion
│   ├── L4 data-pipeline
│   ├── L3 queue
│   ├── L2 validator, circuit-breaker
│   └── L1 retry, debounce
├── State Model
│   ├── L3 store (with lens, transactions, undo)
│   ├── L3 state-machine (power states)
│   └── L2 emitter, lens
├── Simulation Engine
│   ├── L3 pipeline (physics stages)
│   ├── L3 worker (parallel scenarios)
│   ├── L3 cache (DH matrices)
│   └── L2 result, L1 timeout
├── Drift Detector
│   ├── L4 bug-detector (anomaly rules)
│   ├── L3 monitor (polling)
│   └── L2 stream, L1 filter, map
├── Control Interface
│   ├── L4 api-gateway (HTTP)
│   ├── L4 auth-system (JWT, RBAC)
│   ├── L4 event-bus (WebSocket)
│   └── L3 router, middleware, cache
├── Alerts
│   ├── L4 notification-system
│   ├── L4 event-bus
│   └── L3 queue, L2 emitter
├── Auto-Calibration
│   ├── L4 task-engine (DAG workflow)
│   ├── L4 data-pipeline (replay)
│   └── L3 store, L2 result
└── Factory (self-build)
    ├── L6 factory (build all subsystems)
    ├── L6 council (evaluate each)
    └── L6 evolver (optimize simulation accuracy)
```

---

## Autonomous Build Process

The L6 factory builds this twin by:

1. **Spec ingestion**: Factory reads this SPEC.md
2. **Decomposition**: L5 agent plans which subsystems to build in what order
3. **Dependency resolution**: L4 task-engine creates build DAG (state model before simulation, ingestion before drift detector)
4. **Per-subsystem build**:
   - L6 factory.build("typescript", "openclaw", "sensor-ingestion")
   - Builder agent reads subsystem spec + available primitives
   - Generates implementation composing from L1-L4
   - L6 council evaluates (correctness, performance, security, elegance, composability)
   - Retry up to 3× on failure
   - Lock on 5.0/5.0
5. **Integration test**: Run all subsystems together
6. **Drift calibration**: L6 evolver A/B tests simulation strategies
7. **Deploy**: Twin runs as L5 web-service

---

## Non-Goals

- Pixel-level camera processing (use external CV pipeline, twin receives metadata)
- Real-time control loop < 1ms (twin is for monitoring/planning, not hard real-time servo)
- Hardware driver layer (twin consumes sensor APIs, doesn't talk to hardware directly)
- 3D visualization (twin provides data, external dashboard renders it)
