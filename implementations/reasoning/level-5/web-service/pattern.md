---
reviewed: 2026-03-27
---

# Web Service — Reasoning Pattern

## Pattern
Construct a self-contained, always-available reasoning system that exposes its capabilities through a stable interface, monitors its own health, and composes internal subsystems into coherent responses.

## Structure
```
Given: [a domain requiring persistent, multi-capability reasoning available on demand]
Apply: [integrate authentication, routing, workflows, events, and monitoring into a unified thinking service]
Yield: [a reasoning system that handles diverse requests reliably and reports its own health]
```

## When to Use
- When you need a standing reasoning capability that handles varied requests over time
- When multiple reasoning subsystems must work together under one coherent interface
- When the thinking system must be self-monitoring — aware of which of its capabilities are healthy
- When you're building a persistent advisory capacity rather than answering one-off questions

## How It Works
1. Define the interface — what kinds of reasoning requests will this service handle?
2. Compose internal subsystems — authentication (are you qualified?), routing (which approach?), workflow (what steps?), events (what side effects?)
3. Start the service with a health check that reports the status of each subsystem
4. Handle incoming requests by routing them through the appropriate internal pathway
5. Support background processes — ongoing analysis that runs alongside request handling

## Example
A senior consultant operates as a web-service. They're "always on" — available for diverse requests. When a client asks about market entry, the consultant's internal routing sends it to their strategy subsystem. When asked about team dynamics, it routes to their people subsystem. They maintain a health check: "My finance knowledge is current, my tech knowledge needs updating, my regulatory knowledge is strong." Background processes run continuously — they're always reading industry news (data pipeline) even while handling client calls. The consultant is not a single skill but a composed service.

## Failure Modes
- Monolithic thinking — trying to handle everything in one undifferentiated process instead of routing to specialized subsystems
- Ignoring health — continuing to provide reasoning in areas where your capabilities have degraded
- Interface sprawl — accepting so many types of requests that no single one is handled well
- Missing side effects — handling the direct request but forgetting the secondary consequences

## Composes With
- **api-gateway**: Routes incoming requests to the right internal handler
- **auth-system**: Validates that each request is properly authenticated
- **task-engine**: Orchestrates multi-step workflows triggered by requests
- **event-bus**: Coordinates side effects across subsystems

## Antidote
**split** — When the unified service becomes too complex and its subsystems too entangled, decompose it back into independent, focused reasoning processes that operate separately.
