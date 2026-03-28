---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: recursive split into a complete tree
---

# Work Breakdown Structure — L3 Planning Primitive

## Primitive
Decompose total project scope into a hierarchical tree of deliverables where every element is a complete unit of work, the leaf nodes are executable tasks, and the entire tree exhausts the scope with no overlap.

## Role
The WBS is the scope management instrument of planning. It answers: what exactly is this project? By forcing decomposition from goal to deliverable to task, it surfaces scope that was assumed but unstated, reveals work that is "obvious" until it is missing, and creates the structure from which all other planning (estimation, scheduling, budgeting, resourcing) proceeds. The 100% rule — that the WBS must contain 100% of the scope with no duplication — forces completeness and exclusivity simultaneously.

## Properties
- **100% rule** — the WBS contains exactly all the scope; nothing is missing, nothing is counted twice
- **Deliverable orientation** — each node represents a deliverable (something produced), not an activity (something done); distinguishes what from how
- **Hierarchical structure** — the tree has levels; work packages at the bottom are the units of assignment and estimation
- **Mutually exclusive** — leaf nodes do not overlap; double-counting effort would inflate estimates
- **Traceable to goal** — every node traces to the project goal; any element that does not is out of scope

## Behavior
```
Given: a defined project goal with stated scope
Apply: hierarchical decomposition — break goal into major deliverables, break deliverables into sub-deliverables, continue until work packages are estimable and assignable
Yield: a complete WBS tree where every leaf is a work package with defined scope, estimable effort, and traceable parentage
```

## Interactions
- **decompose** — the WBS is the structured application of the Decompose operation
- **task** — WBS leaf nodes are work packages that become tasks when assigned and scheduled
- **estimate** — WBS work packages are the units of estimation; the WBS is built before estimating
- **critical-path-method** — CPM operates on the tasks produced by the WBS
- **scope management** — the WBS is the baseline for scope change management; changes to scope are changes to WBS nodes

## Failure Modes
- **Activity-based WBS** — organizing by activities rather than deliverables; obscures scope, makes completeness harder to verify
- **Missing work packages** — leaving out "obvious" work (testing, documentation, deployment); costs surface later as unplanned work
- **Wrong granularity** — top-level WBS too high-level (unusable for estimation); work packages too granular (unmanageable overhead)
- **Team-based WBS** — organizing by organizational unit rather than deliverable; creates coordination risks and scope gaps between teams
- **WBS as one-time artifact** — creating the WBS at kickoff and not updating it as scope changes; WBS becomes misaligned with reality

## Composes Into
- **critical-path-method** — CPM uses the tasks from the WBS as its network nodes
- **project-plan** — the WBS is the scope foundation of the project plan
- **resource-plan** — work packages are the units of resource assignment
- **budget** — budget is allocated to WBS work packages

## uncode.it Analog
**recursive split into a complete tree** — The WBS is a recursive `split` that produces a complete tree: every node is split into children that together exhaust the parent's scope. Just as a recursive tree data structure uses the same operation at every level until leaf nodes are reached, the WBS applies decomposition recursively until work packages (leaf nodes) are reached. The completeness constraint — every level exhausts its parent — is the tree analog of the 100% rule.
