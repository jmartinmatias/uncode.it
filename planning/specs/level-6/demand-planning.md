---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: input forecasting for the scheduler
---

# Demand Planning — L6 Planning Primitive

## Primitive
The ongoing process of forecasting future resource and capability needs before they materialize; feeds capacity planning so that supply can be prepared before demand arrives.

## Role
Demand planning is the intelligence function of planning systems. It asks: what will we need, when, and in what form? Without demand forecasting, capacity planning is reactive — organizations hire after they are already overloaded, acquire tools after projects need them, and build capabilities after the market has moved. Demand planning provides the lead time that capacity planning requires to be proactive. The accuracy of demand planning determines how efficiently capacity can be matched to need.

## Properties
- **Forward horizon** — demand planning forecasts 6-24 months ahead; sufficient lead time for capacity actions to take effect
- **Signal-based** — demand planning uses observable signals (pipeline, backlog, strategic direction) to forecast future demand
- **Uncertainty acknowledgment** — demand forecasts are uncertain; good demand planning expresses ranges, not point forecasts
- **Segment-specific** — demand planning must forecast by resource type and skill, not just total headcount
- **Feedback loop** — demand forecasts are compared against actual demand; calibration improves forecast accuracy over time

## Behavior
```
Given: current project portfolio, strategic pipeline, and observable demand signals
Apply: demand forecasting — estimate future resource needs by type, time period, and skill category
Yield: a demand forecast that feeds capacity planning with sufficient lead time for supply actions
```

## Interactions
- **capacity-planning** — demand planning is the upstream input to capacity planning; capacity responds to demand forecasts
- **portfolio-planning** — the project portfolio is the primary source of demand signals
- **resource-plan** — current resource plan shows committed demand; demand planning extends the forecast horizon
- **strategic-plan** — strategic priorities generate anticipated demand that feeds the demand forecast
- **scenario-planning** — demand planning under high uncertainty uses scenario planning to generate demand ranges

## Failure Modes
- **Demand without scenarios** — single-point demand forecasts without ranges; when demand varies, capacity planning is blindsided
- **Portfolio-only demand** — forecasting only committed project demand while ignoring strategic pipeline and operational growth
- **No feedback loop** — demand forecasts never compared to actuals; accuracy cannot improve
- **Short horizon** — demand planning with insufficient lead time for capacity actions; produces reactive hiring and rush procurement
- **Demand inflation** — teams inflate demand forecasts to "reserve" capacity; produces waste and distorted planning signals

## Composes Into
- **capacity-planning** — demand planning feeds capacity planning
- **integrated-planning-cycle** — demand review is part of the planning cycle
- **resource-plan** — demand planning informs resource plan projections
- **scenario-planning-system** — demand planning under high uncertainty requires scenario-based approaches

## uncode.it Analog
**input forecasting for the scheduler** — Demand planning is input forecasting for the scheduler: predict what jobs will arrive and when, so the scheduler can provision appropriate resources in advance. Just as a predictive scheduler uses arrival rate forecasting to pre-warm resource pools before load spikes, demand planning uses demand signal analysis to pre-provision human and material resources before project demand arrives.
