---
reviewed: 2026-03-28
level: L7
type: framework
uncode_analog: feedback loop model with state accumulation
---

# Systems Dynamics — L7 Planning Primitive

## Primitive
Forrester's framework of stocks, flows, and feedback loops; plans must account for the system's own response to interventions — including delays, accumulations, and the feedback effects that make systems behave counterintuitively.

## Role
Systems dynamics reveals why plans often produce the opposite of their intended effect. A plan to hire more people to go faster is undermined by the training burden on existing staff. A plan to cut costs by reducing maintenance produces higher costs later when systems fail. These effects are invisible to linear planning because they arise from feedback loops and delays that simple action-outcome models cannot see. Systems dynamics gives planners a language for these dynamics and a methodology for modeling them before committing to plans that will fight their own intended effects.

## Properties
- **Stocks** — accumulations that change over time (inventory, headcount, technical debt, customer trust)
- **Flows** — rates that change stocks (hiring rate, attrition rate, bug introduction rate, churn rate)
- **Feedback loops** — reinforcing loops (virtuous or vicious cycles) and balancing loops (goal-seeking behavior)
- **Delays** — time gaps between action and effect; the primary cause of counterintuitive system behavior
- **Nonlinearity** — system responses are not proportional; small changes can produce large effects, and large changes can produce small ones

## Behavior
```
Given: a plan that will intervene in a complex system
Apply: causal loop diagramming — map the stocks, flows, and feedback loops the plan will affect; identify delays
Yield: a richer understanding of second-order effects, unintended consequences, and the time scale on which the plan's effects will be felt
```

## Interactions
- **complexity-theory** — systems dynamics and complexity theory together explain why complex systems resist simple planning
- **uncertainty** — feedback loops and delays amplify uncertainty; planned interventions produce unexpected outcomes
- **risk** — systems dynamics analysis reveals systemic risks that linear risk analysis misses
- **scenario-planning** — systems dynamics models can simulate scenarios with feedback effects
- **wicked-problems** — wicked problems often involve systems dynamics effects; interventions create new problems

## Failure Modes
- **Linear thinking** — planning interventions that ignore feedback loops and delays; classic systems dynamics failure
- **Model complexity** — systems dynamics models become too complex to calibrate or interpret; lose practical utility
- **Short-horizon planning** — ignoring second-order effects that materialize over longer horizons
- **Fix that fails** — implementing a solution that appears to work (addressing symptoms) while the feedback loop creates a new, larger problem
- **Policy resistance** — the system resists planned policy change through compensating feedback mechanisms

## Composes Into
- **scenario-planning** — systems dynamics models provide the causal structure for scenario development
- **strategic-plan** — strategic plans for complex organizations benefit from systems dynamics analysis
- **complexity-theory** — systems dynamics is the quantitative complement to complexity theory's qualitative insights
- **risk-register** — systems dynamics analysis adds systemic risks to the risk register

## uncode.it Analog
**feedback loop model with state accumulation** — Systems dynamics is the feedback loop model: stocks accumulate state, flows change that state, and feedback loops connect outputs back to inputs. Just as a program with mutable state and feedback loops between modules is harder to reason about than a pure functional pipeline, a complex organization with feedback loops is harder to plan for than a linear process. Systems dynamics provides the analytical tools for reasoning about such systems.
