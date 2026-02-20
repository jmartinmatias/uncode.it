# SCENARIOS: web-service
# ⚠️ HOLDOUT

## S1: Start and health check
- const svc = webService({ name: "test", port: 3000, routes: [...] }); await svc.start(); GET /health → 200 { status: "ok", organs: { gateway: "ok", auth: "ok", ... } }

## S2: Authenticated route
- POST /login { username, password } → 200 { token }; GET /protected with token → 200; GET /protected without token → 401

## S3: CRUD operations
- POST /items { name: "test" } → 201 { id, name }; GET /items/:id → 200 { id, name }; PUT /items/:id { name: "updated" } → 200; DELETE /items/:id → 204

## S4: Background pipeline runs
- Data pipeline processes incoming records while service handles HTTP requests concurrently

## S5: Workflow with human step
- POST /workflows/approve { document } → 202 { workflowId }; POST /workflows/:id/inject { step: "review", data: "approved" } → 200; workflow completes

## S6: Event-driven side effects
- POST /users → triggers "user.created" event → notification sent to admin

## S7: Rate limiting
- 100 rapid requests → some return 429

## S8: Graceful shutdown
- await svc.stop(); in-flight requests complete; new requests rejected; pipelines drain; workers stop

## S9: Status report
- svc.status() → { uptime, totalRequests, activeConnections, pipelineStatus, workerStatus }

## S10: Configuration-only
- Two different webService configs → two completely different applications, zero shared imperative code

## S11: No new primitives
- Every feature traces back to a locked Level 0-4 primitive. No ad-hoc code anywhere in the organism.
