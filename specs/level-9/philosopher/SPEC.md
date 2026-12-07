# SPEC: philosopher

## Purpose
Questions the structure of a system and shows what a change to it would do. The philosopher is given a description of a system: its primitives, what each depends on, and its rules. It asks the questions that weigh most, simulates a removal, a merge or a move to another level without changing anything, and makes proposals that carry their simulations and a recommendation. Its output is understanding: who acts on a proposal is decided elsewhere.

Rewritten on 8 Dec 2026 to say what the code does. Until then the three languages held three different designs under this name, and this file described a fourth. The Python and TypeScript designs had one shape (load a system, generate questions, simulate a removal, a merge and a restructure, propose) and were the nearest to this file's purpose and to the reasoning pattern, so that shape, with the faults of each mended, is now the design in every language. What the earlier file asked for and is not here is listed at the end.

## Composed From (Level 8)
- `governor`: the rules of the system
- `observer`: what depends on what

## Interface (pseudocode)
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

## Behavior

### The system
- The graph is the `dependsOn` list of each primitive and nothing else. A primitive depends on a name when the name is in its list; a name listed twice counts once. The dependents of a primitive are the other primitives that depend on it.
- loadSystem refuses a system with no name or a blank one, a primitive with no name or a blank one, two primitives of one name, and a level that is not a whole number of 0 or more. A refused load changes nothing: the system loaded before stays.
- loadSystem replaces the system loaded before. The questions, simulations and proposals already made are kept as they are.
- The philosopher keeps its own copy of the system: what the caller does to its description afterwards changes nothing.
- A dependency on a name that is no primitive of the system is allowed. It is followed by no simulation, and a question is asked about it.
- A primitive that depends on itself, and primitives that depend on each other in a circle, are allowed. A primitive never counts as its own dependent.
- generateQuestions, the three simulations and propose refuse when no system is loaded.

### Removal
- simulateRemoval(name) follows the dependents of the primitive step by step. The first step is the primitives that depend on it; each next step is the primitives, not met before, that depend on one of the step before. It stops when a step is empty, or after `maxSimulationDepth` steps.
- `affected` is the steps one after the other, so nearest first, and within a step in the order of the system. The primitive removed is never in it, and no primitive is in it twice.
- `cascadeDepth` is the number of steps taken. `brokenDependencies` is the number of primitives of the first step, those that depend on the removed primitive itself.
- `impact` is the share of the system that is affected, with `a` affected of `n` primitives: none when a = 0; low when 10a < n; medium when 10a < 3n; high when 10a < 6n; critical from there. The lines are drawn in whole numbers so that every language draws them at the same place.
- It refuses a name that is no primitive of the system.
- A `maxSimulationDepth` that is not a whole number of 1 or more counts as 5.

### Merge
- simulateMerge(a, b) says what one primitive in place of the two would be. `affected` is the other primitives that depend on a or on b, in the order of the system: those are the ones that refer to the two and would have to be changed.
- `dependsOn` is what a depends on, then what b depends on, each name once, without a and b themselves.
- `eliminatedDependencies` counts the dependencies between the two: 1 when a depends on b, 1 more when b depends on a.
- `mergedName` is `a-b`. `impact` is drawn as for a removal, from the number affected.
- It refuses a name that is no primitive, and a primitive merged with itself.
- Naming the two the other way round gives the same affected, the same names depended on and the same count.

### Restructure
- simulateRestructure(name, toLevel) says what moving the primitive to that level would break. A primitive is taken to depend on lower levels only. `affected` is, in the order of the system: each other primitive it depends on whose level is `toLevel` or above, and each other primitive that depends on it whose level is `toLevel` or below.
- `impact` is high when `affected` is not empty; else low when `toLevel` is not the level it has; else none.
- `rules` is the names of the rules whose `appliesTo` has the primitive: the rules to read again before such a move.
- It refuses a name that is no primitive, and a level that is not a whole number of 0 or more.
- The level of every other primitive is the one loaded. A system that already has a primitive depending on one of its own level will see that named when the primitive is "moved" to the level it has.

### Questions
- The candidates are, in this order:
  - `foundation`, for each primitive whose removal would affect at least one other: weight, the number affected.
  - `necessity`, for each primitive that no other depends on and that is not marked `essential`: weight 1.
  - `redundancy`, for each two primitives of one level that share two dependencies or more, the earlier one as target and the later as `other`, once for the pair: weight, the number shared.
  - `missing`, for each dependency of a primitive that is no primitive of the system (`other` is the missing name): weight, 1 plus the number its removal would affect.
  - `coherence`, for each name in a rule's `appliesTo` that is no primitive (target the rule, `other` the name): weight 1.
- generateQuestions() asks the `maxQuestions` heaviest candidates, heaviest first, those of one weight in the order above. It emits `question:generated` for each.
- questions() is the questions of the last generateQuestions(). Asking again replaces them.
- A `maxQuestions` that is not a whole number of 1 or more counts as 10.
- `text` is the question in words, the same in every language.

### Proposals
- propose(title, changes) simulates each change on the system as it is loaded, each by itself and not one after the other, and keeps those simulations with the others.
- The proposal's `impact` is the worst impact among its simulations. Its `recommendation` is proceed when that is none or low, defer when it is medium, reject when it is high or critical.
- It refuses an empty or blank title, an empty list of changes, and any change that its own simulate call would refuse or whose kind is unknown. When it refuses, nothing is simulated or kept.
- The id is `proposal-N`, N counting from 1 in each philosopher, and a number is not used twice, also after destroy().
- A proposal is not changed after it is made. The philosopher does not accept or reject: it recommends.
- `simulation:complete` is emitted for each change, then `proposal:created`.

### Status, events, destroy
- status() says whether a system is loaded, its name, the number of its primitives and rules, and the number of questions of the last call, of simulations and of proposals.
- A listener that throws does not stop the others or the call. Each subscription is its own: its unsubscribe removes it and no other, and calling it twice does nothing more.
- destroy() forgets the system, the questions, the simulations, the proposals and the listeners. The philosopher can be loaded again afterwards.

### Limits
- In TypeScript and Python the simulations and proposals handed out are the philosopher's own objects. Python's are frozen. A TypeScript caller that writes into one changes it. Go hands out copies.
- In Go a level and a depth are `int`, so "not a whole number" cannot arise there, and an option below 1 is ignored.
- The depth default is 5, as the earlier file said. The reasoning pattern suggests 3; a caller who wants that sets `maxSimulationDepth`.
- All calls are synchronous.

## Rules proved (8 Dec 2026)
Proved in Lean on a small model (`proofs/lean/Uncode/Level9.lean`, section `philosopher`), where names are numbers and an impact is 0 (none) to 4 (critical). The code is tested against these rules and compared with the Lean definitions on random systems by `scripts/philosopher_diff.py`; it is not proved.

Removal
- `philosopher_cascade_depth_bounded`: a cascade takes no more steps than the depth.
- `philosopher_cascade_without_target`: the primitive removed is not among the affected.
- `philosopher_cascade_sound`: every affected primitive is in the system and depends on the target or on another affected one.
- `philosopher_cascade_direct`: with a depth of 1 or more, every primitive that depends on the target is affected.
- `philosopher_cascade_complete`: when the cascade ended before the depth ran out, nothing is missed: whatever depends on the target or on an affected primitive is the target or is affected.
- `philosopher_leaf_removal`: removing a primitive no other depends on affects nothing.
- `philosopher_impact_none_iff`, `philosopher_impact_monotone`, `philosopher_impact_bounded`: the impact is none exactly when nothing is affected, never goes down when more is affected, and is one of the five levels.

Merge
- `philosopher_merge_affected_exact`: a merge touches exactly the primitives, other than the two, that depend on one of the two.
- `philosopher_merge_deps_exact`: the merged primitive depends on exactly what one of the two depends on, the two left out.
- `philosopher_merge_symmetric`: the same primitives touched, the same names depended on and the same count, whichever is named first.

Restructure
- `philosopher_restructure_exact`: a move breaks the order with exactly the other primitives it depends on that would not be below it, and those depending on it that would not be above it.
- `philosopher_restructure_clean`: it breaks nothing exactly when every one of the first stays below the new level and every one of the second stays above.
- `philosopher_restructure_impact`: the impact is high exactly when something is broken, and none exactly when nothing is broken and the level is the one it has.

Questions
- `philosopher_questions_budget`, `philosopher_questions_count`: no more questions than the budget; as many as the budget, or all the candidates when they are fewer.
- `philosopher_questions_ranked`: the questions come heaviest first.
- `philosopher_questions_are_candidates`: every question asked is a candidate.
- `philosopher_questions_keep_heaviest`: a candidate left out weighs no more than any question asked.
- `philosopher_questions_all_when_room`: when the candidates fit in the budget, all are asked.
- `philosopher_candidates_weigh`: every candidate weighs 1 or more.
- `philosopher_foundation_weight`: a foundation question weighs as many primitives as the removal of its target affects.
- `philosopher_necessity_exact`: a primitive is asked whether it is necessary exactly when it is not marked essential and no other primitive depends on it.

Proposals
- `philosopher_worst_is_upper`, `philosopher_worst_is_one`: a proposal's impact is no lower than that of any of its changes, and is that of one of them.
- `philosopher_proceed_iff`: proceed, exactly when every change has an impact of none or low.
- `philosopher_reject_iff`: reject, exactly when some change has an impact of high or critical.
- `philosopher_more_changes_never_better`: adding changes never lowers the impact.

Not in the model: loading and what it refuses, the copy the philosopher keeps, events, ids, destroy, and time (the tests cover them; the comparison covers what is refused by a simulation and that a refused proposal keeps nothing).

## What has no rule clear enough to prove
- The weights of the questions. That a foundation question weighs its cascade is proved; that a missing dependency should weigh one more than the cascade of the primitive that has it, a redundant pair the number of dependencies it shares, and a leaf or a broken rule 1, is a choice. What is proved is that whatever the weights are, the heaviest are asked and in order.
- Which five kinds of question there are, and that two shared dependencies make a pair worth a question.
- The lines of the impact (a tenth, three tenths, six tenths) and the three recommendations drawn from them. The rules say only that the impact follows the number affected in order, and the recommendation the worst impact.
- The words of a question, of a description and the merged name.
- That a merge "touches" a primitive is only that the primitive refers to one of the two. Whether the merged primitive would make sense, or would sit in a circle of dependencies, is not looked at.
- That the changes of a proposal are simulated each by itself. What two changes would do together is not worked out.

## Asked for by the earlier file and not here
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
