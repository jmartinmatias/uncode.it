---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: process scheduler with global resource visibility
---

# Portfolio Planning — L6 Planning Primitive

## Primitive
The coordination of multiple projects and initiatives sharing resources and strategic intent; prioritization, resource allocation, and health monitoring at the portfolio level rather than the project level.

## Role
Portfolio planning solves a problem that project-level planning cannot: the organization runs many projects simultaneously, and decisions that are rational at the project level are often irrational at the portfolio level. A project that is the best use of three engineers might not be the best use of those same engineers if a higher-priority project also needs them. Portfolio planning establishes a single decision-making view across all projects, enabling trade-off decisions that are impossible when each project is planned in isolation.

## Properties
- **Cross-project visibility** — the portfolio view shows all active projects, their resource consumption, their health, and their strategic alignment simultaneously
- **Strategic alignment gate** — portfolio planning evaluates whether each project is still the best use of its resources given strategic priorities
- **Resource optimization** — allocates resources across projects to maximize portfolio value, not just individual project efficiency
- **Health monitoring** — tracks portfolio health through leading and lagging indicators
- **Prioritization authority** — portfolio planning has the authority to reprioritize, pause, or cancel projects in favor of higher-priority alternatives

## Behavior
```
Given: a set of active and proposed projects with resource requirements and strategic alignment
Apply: portfolio prioritization — rank projects by strategic value, allocate resources to highest-priority projects first
Yield: a resource-feasible portfolio with explicit prioritization, health monitoring, and decision rights
```

## Interactions
- **project-plan** — portfolio planning manages the collection of project plans
- **project-management-office** — the PMO is often the organizational home for portfolio planning
- **strategic-plan** — portfolio priorities are derived from the strategic plan
- **resource-plan** — portfolio planning requires a cross-project resource plan
- **prioritize** — portfolio planning applies the Prioritize operation at the portfolio level

## Failure Modes
- **Project-level planning only** — each project plans independently; portfolio-level resource conflicts are invisible
- **Portfolio without authority** — portfolio planning exists but lacks authority to reprioritize or stop projects
- **Strategic-portfolio disconnect** — portfolio prioritization not aligned to strategic plan; projects are continued for political reasons
- **Over-committed portfolio** — more projects in the portfolio than available resources can support; everyone does everything at 30% quality
- **Portfolio theater** — portfolio reviews that discuss health but never make prioritization decisions

## Composes Into
- **integrated-planning-cycle** — portfolio review is a key step in the planning cycle
- **project-management-office** — the PMO operationalizes portfolio planning
- **capacity-planning** — portfolio planning drives capacity planning requirements
- **strategic-plan** — portfolio planning translates strategic priorities into project funding decisions

## uncode.it Analog
**process scheduler with global resource visibility** — Portfolio planning is the process scheduler: it has visibility into all running processes (projects), their resource consumption, and their priority, and makes allocation decisions with global (not local) optimization. Just as an OS scheduler allocates CPU time across all processes to maximize overall throughput rather than optimizing for any single process, portfolio planning allocates resources across all projects to maximize overall portfolio value.
