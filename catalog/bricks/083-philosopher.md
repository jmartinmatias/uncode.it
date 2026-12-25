# 083 · philosopher

Level 9 (Wisdom) · family: Reflection · introduced 2026-03-19

## What it is

Questions the structure of a system and shows what a change to it would do. The philosopher is given a description of a system: its primitives, what each depends on, and its rules. It asks the questions that weigh most, simulates a removal, a merge or a move to another level without changing anything, and makes proposals that carry their simulations and a recommendation. Its output is understanding: who acts on a proposal is decided elsewhere.

## Interface

```
createPhilosopher(config) -> Philosopher

Config:
  maxSimulationDepth: number      (how many steps of dependents a simulation follows, default 5)
  maxQuestions: number            (how many questions are asked at most, default 10)

philosopher.loadSystem(system)                  -> void
philosopher.generateQuestions()                 -> Question[]
philosopher.simulateRemoval(name)               -> Simulation
philosopher.simulateMerge(nameA, nameB)         -> Simulation
philosopher.simulateRestructure(name, toLevel)  -> Simulation
philosopher.propose(title, changes)             -> Proposal
philosopher.questions()                         -> Question[]    (those of the last generateQuestions)
philosopher.simulations()                       -> Simulation[]  (oldest first)
philosopher.proposals()                         -> Proposal[]    (oldest first)
philosopher.status()                            -> Status
philosopher.on(event, handler)                  -> unsubscribe
philosopher.destroy()                           -> void

System:      name, primitives: Primitive[], rules: Rule[]
Primitive:   name, level, dependsOn: string[], essential?, tags?, description?
Rule:        name, appliesTo: string[], description?
Question:    kind: 'foundation' | 'necessity' | 'redundancy' | 'missing' | 'coherence',
             target, other, weight, text
Simulation:  kind: 'removal' | 'merge' | 'restructure', target, affected: string[],
             impact: 'none' | 'low' | 'medium' | 'high' | 'critical', description,
             removal:     cascadeDepth, brokenDependencies
             merge:       other, mergedName, dependsOn, eliminatedDependencies
             restructure: fromLevel, toLevel, rules
Change:      kind and target; other for a merge; toLevel for a restructure
Proposal:    id, title, changes, simulations, impact, recommendation: 'proceed' | 'defer' | 'reject',
             description, createdAt
Status:      loaded, systemName, primitives, rules, questions, simulations, proposals

Events:      'system:loaded', 'question:generated', 'simulation:complete', 'proposal:created'
```

Names follow each language: `load_system`, `simulate_removal`, `max_simulation_depth`, `depends_on` in Python; `LoadSystem`, `SimulateRemoval`, `WithMaxSimulationDepth`, `DependsOn` in Go. In Go the calls return an error where the others throw (`ErrNoSystem`, `ErrNotFound`, `ErrBadSystem`, `ErrBadChange`, wrapped), and what is handed out is a copy. Python also has `get_proposal(id)`. The functions of the model are exported in each language (`cascadeLayers`, `impactLevel`, `candidateQuestions`, `rankQuestions`, `worstImpact`, `recommend`).

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

41 theorems in `proofs/lean/Uncode/Level9.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `philosopher_cascade_depth_bounded`: A cascade takes no more steps than the depth it is given.
- `philosopher_cascade_without_target`: The primitive that is removed is not among those its removal affects.
- `philosopher_cascade_sound`: Everything a removal affects is a primitive of the system that depends on the target or on something else the removal affects.
- `philosopher_cascade_direct`: With a depth of 1 or more, every primitive other than the target itself that depends on the target is affected.
- `philosopher_cascade_complete`: When the cascade ended before the depth ran out, nothing is missed: every primitive that depends on the target or on an affected primitive is the target or is affected.
- `philosopher_leaf_removal`: Removing a primitive nothing else depends on affects nothing.
- `philosopher_impact_none_iff`: The impact is none exactly when nothing is affected.
- `philosopher_impact_monotone`: Affecting more primitives of the same system never gives a lower impact.
- `philosopher_impact_bounded`: An impact is one of the five levels.
- `philosopher_merge_deps_exact`: The merged primitive depends on exactly what one of the two depends on, the two themselves left out.
- `philosopher_merge_affected_exact`: A merge touches exactly the primitives, other than the two, that depend on one of the two.
- `philosopher_merge_symmetric`: A merge touches the same primitives, depends on the same names and does away with as many dependencies whichever of the two is named first.
- `philosopher_restructure_exact`: A move breaks the level order with exactly the other primitives that the target depends on and that would not be below it, or that depend on the target and would not be above it.
- `philosopher_restructure_clean`: A move breaks nothing exactly when every other primitive the target depends on stays below the new level and every other primitive that depends on the target stays above it.
- `philosopher_restructure_impact`: A move that breaks the level order has a high impact; one that breaks nothing has a low impact, or none when the level is the one the primitive has.
- `philosopher_questions_budget`: No more questions are asked than the budget.
- `philosopher_questions_count`: The questions asked are as many as the budget, or all the candidates when they are fewer.
- `philosopher_questions_ranked`: The questions come heaviest first.
- `philosopher_questions_are_candidates`: Every question asked is one of the candidates.
- `philosopher_questions_keep_heaviest`: A candidate that is left out weighs no more than any question that is asked.
- `philosopher_questions_all_when_room`: When the candidates fit in the budget every one of them is asked.
- `philosopher_candidates_weigh`: Every candidate weighs 1 or more.
- `philosopher_foundation_weight`: A question about what rests on a primitive weighs as many primitives as its removal affects.
- `philosopher_necessity_exact`: A primitive is asked whether it is necessary exactly when it is not marked essential and no other primitive depends on it.
- `philosopher_worst_is_upper`: A proposal's impact is no lower than the impact of any of its changes.
- `philosopher_worst_is_one`: A proposal with at least one change has the impact of one of its changes.
- `philosopher_proceed_iff`: A proposal is recommended to proceed exactly when every change has an impact of none or low.
- `philosopher_reject_iff`: A proposal is recommended to be rejected exactly when some change has a high or critical impact.
- `philosopher_more_changes_never_better`: Adding changes to a proposal never lowers its impact.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-9/philosopher` |
| Python | `implementations/python/level-9/philosopher` |
| Go | `implementations/go/level-9/philosopher` |
| Rust | `implementations/rust/level-9/src/philosopher.rs` |
| lunna | `implementations/lunna/level-9/philosopher.lunna` |
| Reasoning pattern | `implementations/reasoning/level-9/philosopher` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/philosopher_diff.py`, 800 cases.

## Faults found

21 rows in `BUGS.md`: 14 failed the spec as it stood, 4 were choices where the spec was silent, 2 were missing parts, 1 were wrong statements in the spec. Rows 428, 442, 576 to 593, 833.

## Limits and open points

**Asked for by the earlier file and not here**

- question(aspect), with a type of foundational, structural, redundancy, missing or boundary and a depth of surface, deep or existential. The questions are about the whole system and have the five kinds above and a weight.
- simulate(hypothesis) with the actions split, add and restructure, parameters, side effects with a probability, orphaned primitives and a duration. There are three simulations: removal, merge, and restructure (a move to another level).
- A viability between 0 and 1, computed from broken dependencies and harmful side effects. The impact, one of five levels, is what the code has.
- Evidence records from an observer, `evidenceRequired`, and propose() refusing for want of evidence. A proposal's evidence is its simulations.
- `impactThreshold` and `questionBreadth` (the budget is `maxQuestions`).
- proposals() sorted by recommendation, questions() by depth, simulations() by viability. They come oldest first, and the questions heaviest first.
- `question:raised`, `simulation:started` and `insight:discovered` events.
- Promises: every call is synchronous.
- destroy() throwing on a philosopher already destroyed. It does nothing more the second time.
- Composition from `genesis` and `evolver`: no code used them.

## Spec

`specs/level-9/philosopher/SPEC.md`, `specs/level-9/philosopher/SCENARIOS.md`
