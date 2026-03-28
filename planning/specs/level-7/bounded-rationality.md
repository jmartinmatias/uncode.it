---
reviewed: 2026-03-28
level: L7
type: framework
uncode_analog: optimization under computational constraints
---

# Bounded Rationality — L7 Planning Primitive

## Primitive
Simon's framework: planners have limited information, limited time, and limited cognitive capacity; satisficing (finding a good-enough solution) is the rational response to these constraints; optimizing is a fantasy available only in simplified models.

## Role
Bounded rationality is the planning framework that accepts human cognitive limitations as a design constraint rather than a flaw to be overcome. The rational choice model assumes planners can enumerate all alternatives, estimate all outcomes, and compute the optimal choice. Simon showed that this is false in practice: the search space is too large, information is incomplete, and cognitive capacity is limited. Satisficing — searching for a solution that is "good enough" by some criterion — is not a failure of rationality; it is rational behavior under real cognitive constraints.

## Properties
- **Information limitation** — planners operate with incomplete information about the current state, available alternatives, and likely outcomes
- **Cognitive capacity constraint** — the human mind can hold and process a limited amount of information; this limits the complexity of plans that can be effectively reasoned about
- **Time pressure** — planning cannot continue indefinitely; at some point, a decision must be made with the information available
- **Satisficing** — search for a solution that meets a defined threshold rather than optimizing over all alternatives
- **Heuristics** — rules of thumb that produce good decisions most of the time with less cognitive effort than full optimization

## Behavior
```
Given: a planning problem that exceeds cognitive capacity for full optimization
Apply: satisficing — define a "good enough" criterion, search alternatives until one is found that meets the criterion, commit
Yield: a plan that is good enough given realistic constraints on information, time, and cognitive capacity
```

## Interactions
- **decision-theory** — bounded rationality is the practical constraint on applying full decision theory
- **uncertainty** — bounded rationality acknowledges that uncertainty is irreducible even with unlimited analysis
- **estimate** — estimation under bounded rationality uses heuristics rather than formal probability distributions
- **adaptive-planning** — adaptive planning is the operationalization of bounded rationality at the organizational level
- **pre-mortem** — the pre-mortem compensates for bounded rationality by structurally eliciting concerns that bounded attention misses

## Failure Modes
- **Satisficing too early** — accepting the first adequate solution without searching enough alternatives; produces plans that are "good enough" when better was easily available
- **Heuristic overapplication** — applying rules of thumb beyond the domain where they are reliable
- **Optimization theater** — appearing to optimize (elaborate spreadsheets, complex models) while actually satisficing on the model rather than the decision
- **Bounded rationality as excuse** — using cognitive limitations to justify poor planning rather than designing planning processes that compensate for them
- **Underinvestment in cognition augmentation** — not using available tools (checklists, templates, group process) that extend effective cognitive capacity

## Composes Into
- **decision-theory** — bounded rationality contextualizes decision theory's normative prescriptions
- **adaptive-planning** — adaptive planning is designed for bounded rational agents
- **pre-mortem** — the pre-mortem is a cognitive technique that partially compensates for bounded rationality
- **planning-is-for-humans** — bounded rationality is one of the key reasons planning must be designed for human cognitive capacity

## uncode.it Analog
**optimization under computational constraints** — Bounded rationality is optimization under computational constraints: just as an algorithm must operate within memory and time limits that prevent exhaustive search, a planner must operate within cognitive and information limits that prevent exhaustive optimization. The correct response is not to ignore the constraints (resource exhaustion) or to refuse to act (deadlock) but to use efficient heuristics that produce good solutions within the constraints.
