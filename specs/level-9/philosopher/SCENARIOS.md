# SCENARIOS: philosopher
# HOLDOUT

Rewritten on 8 Dec 2026 with the spec. `P(name, level, deps)` is a primitive, `R(name, appliesTo)` a rule. "The sample" is the system of P("identity", 0, []) marked essential, P("compose", 0, []), P("pipe", 1, ["identity","compose"]), P("map", 1, ["identity","compose"]), P("filter", 1, ["identity"]), P("router", 2, ["pipe"]), P("pipeline", 2, ["map"]), P("orphan", 3, []), with the rules R("no-orphans", ["orphan"]) and R("valid-deps", ["ghost"]).

## S1: Load a system
- phil.loadSystem(the sample): status() has loaded true, primitives 8, rules 2; `system:loaded` is emitted once

## S2: Nothing works before a system is loaded
- On a new philosopher generateQuestions(), simulateRemoval("a"), simulateMerge("a","b"), simulateRestructure("a",1) and propose("t",[removal of "a"]) all refuse; status().proposals is 0

## S3: What is no system is refused
- loadSystem refuses a name "" or "   ", a primitive named "", two primitives named "a", and a level of -1, 1.5 or NaN; after a refused load the system loaded before is still the one loaded

## S4: A reload replaces the system
- Load [P("a",0,[]), P("b",1,["a"])], then [P("c",0,[])]: simulateRemoval("a") refuses; simulateRemoval("c").affected is []

## S5: The philosopher keeps its own copy
- Load a system, then empty the caller's own list of primitives: simulateRemoval still answers from the system as it was loaded

## S6: A removal follows the dependents, nearest first
- The sample; simulateRemoval("identity"): affected ["pipe","map","filter","router","pipeline"], cascadeDepth 2, brokenDependencies 3, impact "critical" (5 of 8)

## S7: A leaf removal affects nothing
- The sample; simulateRemoval("orphan"): affected [], cascadeDepth 0, impact "none"

## S8: The cascade stops at the depth
- A chain n0, n1 depending on n0, n2 on n1, up to n29: simulateRemoval("n0").affected is ["n1","n2","n3","n4","n5"]; with maxSimulationDepth 2 it is ["n1","n2"]; with maxSimulationDepth 0 it is as with 5

## S9: The target is never among the affected
- [P("a",0,["b","a"]), P("b",0,["a"]), P("c",1,["b"])]: simulateRemoval("a").affected is ["b","c"]

## S10: The impact is the share of the system
- [P("a",0,[]), P("b",1,["a"])]: simulateRemoval("a").impact is "high" (1 of 2). Of 10 primitives, 1 or 2 affected is "medium", 3 to 5 "high", 6 or more "critical"; 1 of 11 is "low"

## S11: Unknown names are refused and nothing is kept
- The sample; simulateRemoval("ghost"), simulateMerge("pipe","ghost"), simulateRestructure("ghost",1) refuse; simulations() is []

## S12: A merge names who refers to the two
- The sample; simulateMerge("pipe","map"): affected ["router","pipeline"], dependsOn ["identity","compose"], eliminatedDependencies 0, mergedName "pipe-map", impact "medium" (2 of 8)

## S13: A merge touches no one further down
- [P("a",0,[]), P("b",1,["a"]), P("c",2,["b"]), P("d",3,["c"])]: simulateMerge("a","b") has affected ["c"], dependsOn [], eliminatedDependencies 1

## S14: A primitive is not merged with itself
- The sample; simulateMerge("pipe","pipe") refuses

## S15: A merge is the same either way round
- The sample plus P("x", 2, ["pipe","map","orphan"]): simulateMerge("pipe","x") and simulateMerge("x","pipe") have the same affected, the same names in dependsOn and the same eliminatedDependencies

## S16: A move below what it depends on
- The sample; simulateRestructure("router", 1): affected ["pipe"], impact "high", fromLevel 2, toLevel 1. simulateRestructure("pipe", 0).affected is ["identity","compose"]

## S17: A move above what depends on it
- The sample; simulateRestructure("pipe", 2).affected is ["router"]; simulateRestructure("pipe", 1).affected is []

## S18: A clean move is low, no move is none
- The sample; simulateRestructure("orphan", 0).impact is "low"; simulateRestructure("orphan", 3).impact is "none"

## S19: A move lists the rules about the primitive
- The sample; simulateRestructure("orphan", 1).rules is ["no-orphans"]

## S20: A level that is no whole number is refused
- The sample; simulateRestructure("pipe", -1), ("pipe", 1.5) and ("pipe", NaN) refuse

## S21: The five kinds of question
- The sample plus P("lost", 2, ["ghost"]), maxQuestions 50; generateQuestions() asks: foundation for identity (weight 5), compose (4), pipe (1), map (1); necessity for filter, router, pipeline, orphan, lost; redundancy for pipe with map (weight 2); missing for lost and "ghost"; coherence for valid-deps and "ghost"

## S22: An essential primitive is not asked whether it is necessary
- [P("a",0,[]) marked essential, P("b",0,[])]: the only question is necessity for "b"

## S23: The budget
- One primitive "r" and 40 that depend on it: generateQuestions() gives 10 questions, the first being foundation for "r" with weight 40; with maxQuestions 3 it gives 3

## S24: Heaviest first, one weight in order
- The sample with maxQuestions 4: foundation identity, foundation compose, redundancy pipe, foundation pipe

## S25: Asking twice does not pile the questions up
- generateQuestions() twice: questions() equals the answer of the second call, and a pair is asked about once

## S26: A missing dependency weighs what rests on it
- [P("a",0,["ghost","ghost"]), P("b",1,["a"]), P("c",2,["b"])]: the first question is missing for "a" and "ghost" with weight 3, the second foundation for "a" with weight 2

## S27: A proposal is as bad as its worst change
- The sample; propose("tidy", [removal of "orphan", merge of "pipe" and "map", restructure of "orphan" to 0]): id "proposal-1", simulations with impacts none, medium, low; impact "medium"; recommendation "defer"; simulations() has those three

## S28: The recommendation follows the impact
- One change each: removal of "orphan" gives "proceed"; restructure of "orphan" to 1 "proceed"; merge of "pipe" and "map" "defer"; restructure of "router" to 0 "reject"; removal of "identity" "reject"

## S29: A proposal that cannot be made keeps nothing
- propose("t", []) refuses; so do a list with a removal of "ghost" after a good change, a merge of "pipe" with "pipe", a restructure to -1, a change of unknown kind, and a title "" or "   ". Afterwards simulations() and proposals() are []

## S30: Proposals are numbered in each philosopher
- Two philosophers each make one proposal: both have id "proposal-1"

## S31: Events
- `question:generated` once for each question asked; `simulation:complete` once for each simulation, also those of a proposal; `proposal:created` after them

## S32: Listeners
- A listener that throws does not stop the next one or the call; one unsubscribe called twice leaves another subscription of the same function in place

## S33: destroy() forgets everything
- After questions, a simulation and a proposal, destroy(): status() is as new, simulateRemoval refuses, the listeners are gone; after a new loadSystem the next proposal is "proposal-2"
