# SPEC: web-service

## Purpose
A complete web application. Zero new code — pure composition of Level 4 organs. The proof that the stack works: from axioms to production service through locked, tested layers.

## Composed From (Level 4)
- `api-gateway` — HTTP interface, routing, middleware
- `auth-system` — authentication and authorization
- `data-pipeline` — background data processing
- `event-bus` — internal communication
- `task-engine` — workflow orchestration
- `notification-system` — user notifications

## Interface (pseudocode)
```
webService(config) → WebService

Config:
  name: string
  port: number
  routes: RouteConfig[]
  auth: AuthConfig
  pipelines: PipelineConfig[]
  workflows: WorkflowConfig[]
  notifications: NotificationConfig

service.start()     → Promise<void>
service.stop()      → Promise<void>
service.status()    → ServiceStatus
service.health()    → HealthReport  (per-organ health)
```

## Behavior
- Orchestrates all organs into a cohesive application
- Start sequence: event-bus → auth → gateway → pipelines → workers
- Stop sequence: reverse of start (graceful drain at each level)
- Health aggregates all organ health — if any organ unhealthy, service reports degraded
- Configuration-driven: the service IS the config. No imperative code.
- Every HTTP request: gateway → auth middleware → route handler → response
- Background work: data pipelines and task engine run independently
- Events flow through event-bus connecting all organs
- This is Level 5: the organism. No new primitives. Only composition.

## The Proof
If this works — if a web service can be built entirely by composing locked, tested primitives from Levels 0-4 — then uncode.it's thesis is validated. Software IS composition. The dark factory builds the primitives. Humans compose the application.
