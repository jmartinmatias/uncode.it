# Reasoning Bundle: Autonomous
**Patterns:** 15 | **Token cost:** ~1472 | **Use when:** Self-modifying and meta-reasoning patterns with safety bounds.
**Invoke syntax:** `<pattern-id>(param=value, ...)` — returns Ok(result) | Err(reason)
---

## REASONING PRIMITIVE: council [L6, autonomous]
**Invoke:** `council(a reasoning output that needs quality assessment)`
**Contract:** evaluate through multiple independent lenses, weight and aggregate their scores → a multi-dimensional quality verdict with per-lens feedback a.
**Composes:** factory, evolver, bug-detector. **Antidote:** guard.
---

## REASONING PRIMITIVE: evolver [L6, autonomous]
**Invoke:** `evolver(a current reasoning approach and a hypothesis for improving it)`
**Contract:** run a controlled experiment comparing the current approach against the variant → evidence-based adoption of the better approach, with regress.
**Composes:** council, factory, data-pipeline. **Antidote:** constant.
---

## REASONING PRIMITIVE: factory [L6, autonomous]
**Invoke:** `factory(a specification for a reasoning capability that doesn't yet exist)`
**Contract:** generate candidate approaches, evaluate each against quality thresholds, iterate → a validated, locked reasoning capability ready for use.
**Composes:** council, evolver, agent. **Antidote:** identity.
---

## REASONING PRIMITIVE: federation [L7, autonomous]
**Invoke:** `federation(a problem that could be addressed by multiple specialized reasoning systems)`
**Contract:** identify which system's capabilities match the problem, route to it, manage the  → a solution from the best-matched system, with federation-lev.
**Composes:** registry, genesis, governor. **Antidote:** agent.
---

## REASONING PRIMITIVE: genesis [L7, autonomous]
**Invoke:** `genesis(a domain description that requires reasoning capabilities not yet available)`
**Contract:** analyze what's needed, map against what exists, generate new capabilities for th → newly spawned reasoning systems tailored to the domain.
**Composes:** registry, federation, factory. **Antidote:** select.
---

## REASONING PRIMITIVE: registry [L7, autonomous]
**Invoke:** `registry(a growing collection of reasoning capabilities that need to be organized and discoverable)`
**Contract:** catalog each capability with metadata, track dependencies, enable search and imp → a living map of your reasoning toolkit — what exists, what c.
**Composes:** federation, genesis, discoverer. **Antidote:** compose.
---

## REASONING PRIMITIVE: discoverer [L8, autonomous]
**Invoke:** `discoverer(a registry of existing reasoning capabilities and their composition patterns)`
**Contract:** scan for missing links, frequent compositions that lack a named capability, and  → high-confidence gap identification with proposed specificati.
**Composes:** observer, genesis, registry. **Antidote:** factory.
---

## REASONING PRIMITIVE: governor [L8, autonomous]
**Invoke:** `governor(a federation of reasoning systems operating under a set of governing rules, plus accumulated evidenc)`
**Contract:** analyze evidence, propose rule changes, validate them, apply with bounded adjust → evolved governance rules that better serve the federation's .
**Composes:** federation, observer, council. **Antidote:** evolver.
---

## REASONING PRIMITIVE: observer [L8, autonomous]
**Invoke:** `observer(multiple reasoning ecosystems operating over time)`
**Contract:** monitor usage patterns, detect recurring compositions, identify deprecation cand → structural insights about how reasoning capabilities are act.
**Composes:** discoverer, governor, registry. **Antidote:** philosopher.
---

## REASONING PRIMITIVE: philosopher [L9, meta]
**Invoke:** `philosopher(a complete reasoning system with levels, primitives, rules, and dependencies)`
**Contract:** question its foundations, probe its assumptions, simulate what happens if core e → deep understanding of why the system works the way it does, .
**Composes:** synthesizer, transcender, governor. **Antidote:** factory.
---

## REASONING PRIMITIVE: synthesizer [L9, meta]
**Invoke:** `synthesizer(two or more distinct knowledge domains with their own primitives, relationships, and axioms)`
**Contract:** map structures across domains, find isomorphisms, generate cross-domain insights → novel understanding that transcends any single domain — idea.
**Composes:** philosopher, transcender, registry. **Antidote:** guard.
---

## REASONING PRIMITIVE: transcender [L9, meta]
**Invoke:** `transcender(a knowledge domain described by its concepts, relationships, constraints, and examples)`
**Contract:** identify universal patterns (composition, recursion, emergence), compute complex → a structural map of the domain that reveals its deep archite.
**Composes:** synthesizer, philosopher, genesis. **Antidote:** identity.
---

## REASONING PRIMITIVE: empathy [L10, meta]
**Invoke:** `empathy(a series of interactions with another reasoning agent over time)`
**Contract:** observe patterns, infer expertise level, detect preferences, project goals from  → a living model of another mind that enables you to reason on.
**Composes:** mirror, narrative, notification-system. **Antidote:** identity.
---

## REASONING PRIMITIVE: mirror [L10, meta]
**Invoke:** `mirror(any reasoning system that makes decisions)`
**Contract:** intercept each decision, record its full context, trace the decision-making proc → a reasoning system that can see itself think — a journal of .
**Composes:** empathy, narrative, philosopher. **Antidote:** agent.
---

## REASONING PRIMITIVE: narrative [L10, meta]
**Invoke:** `narrative(a chronological sequence of significant reasoning events — decisions, milestones, failures, discover)`
**Contract:** organize into chapters by thematic coherence, construct the narrative arc, asses → a meaningful story that makes sense of the past, illuminates.
**Composes:** mirror, empathy, philosopher. **Antidote:** data-pipeline.
---
