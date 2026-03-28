---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: auto-scaling system that matches supply to demand
---

# Capacity Planning — L6 Planning Primitive

## Primitive
The ongoing system for matching resource supply to demand over time; prevents both overload (which degrades quality and burns out people) and waste (which consumes resources without producing value).

## Role
Capacity planning is the organizational equivalent of supply chain management. It looks ahead at demand — from committed projects, operational needs, and anticipated requests — and ensures that supply (headcount, budget, infrastructure) is available when needed. The failure to do capacity planning has two faces: overload (demand exceeds supply; quality degrades, deadlines slip, people burn out) and underutilization (supply exceeds demand; waste and cost without value). Capacity planning is the system that keeps the organization in the productive zone between these extremes.

## Properties
- **Forward-looking** — capacity planning looks 3-12 months ahead; retrospective capacity analysis is useful for calibration but not for management
- **Skill-specific** — capacity is not fungible; 10 generalists cannot substitute for 1 specialist at the right moment
- **Demand-supply matching** — the core operation is comparing forecasted demand against available supply over time
- **Lead time sensitivity** — capacity investments (hiring, training) take time; capacity planning must begin early enough for those investments to be available when needed
- **Dynamic** — demand changes continuously; capacity planning must update as demand changes, not just at the annual planning cycle

## Behavior
```
Given: a portfolio of committed and anticipated work with resource requirements
Apply: demand forecasting — project resource needs by skill category over the planning horizon; compare to available supply
Yield: visibility into future capacity gaps and surpluses; triggers for hiring, training, contractor engagement, or project deferral
```

## Interactions
- **resource-plan** — the resource plan provides the detailed input to capacity planning
- **portfolio-planning** — portfolio planning determines the demand that capacity planning must meet
- **demand-planning** — demand planning forecasts the inputs to capacity planning
- **resource-leveling** — resource leveling is the technique-level response to capacity constraints
- **beyond-budgeting** — the evolution pattern that enables dynamic capacity allocation

## Failure Modes
- **Annual cycle only** — capacity planning done once a year; demand changes render the plan obsolete within months
- **Headcount-only planning** — counting people without accounting for skill requirements; produces the wrong people in the right numbers
- **Demand without portfolio commitment** — planning capacity against speculative demand; over-invests in supply that may not be needed
- **No lead time buffer** — capacity investments (hiring) planned too close to the need date; people not available in time
- **Supply planning without demand forecasting** — building capacity before understanding demand; excess capacity or wrong skills

## Composes Into
- **integrated-planning-cycle** — capacity planning is a continuous process within the planning cycle
- **project-management-office** — the PMO monitors portfolio-level capacity
- **resource-plan** — capacity planning is the forward-looking system; the resource plan is the current-state document
- **portfolio-planning** — portfolio decisions are constrained by capacity

## uncode.it Analog
**auto-scaling system that matches supply to demand** — Capacity planning is auto-scaling applied to organizational resources: monitor demand, forecast future load, provision capacity ahead of the need, and de-provision when demand drops. Just as an auto-scaler provisions server instances before traffic arrives (not after) and terminates them when traffic falls, capacity planning provisions people and resources before project demand peaks and reallocates them when projects complete.
