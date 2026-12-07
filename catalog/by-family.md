# By family

If you know the job you need done and not the name of the brick, start here. A family is the kind of job a brick does, across levels. The table is `catalog/data/families.json`. Written by `scripts/build_catalog.py`.

## Functions

- level 0, [apply](bricks/002-apply.md) (002): Function application. The most fundamental operation: give a value to a function. Everything else is sugar on top of apply.
- level 0, [compose](bricks/005-compose.md) (005): Function composition. The most fundamental combinator. Takes two functions and returns a new function that applies them in sequence. Everything else is built from this.
- level 0, [constant](bricks/006-constant.md) (006): Creates a function that always returns the same value, ignoring its input. The factory of fixed values.
- level 0, [converge](bricks/089-converge.md) (089): Give one input to two functions and combine their answers. With identity and constant, it is the third of the three combinators (I, K, S) that every other function can be built from. Added 22 Nov 2026: level 0 had I (identity) and K (constant) but not S.
- level 0, [curry](bricks/007-curry.md) (007): Transform a multi-argument function into a chain of single-argument functions. The structural version of partial: where partial fixes specific arguments, curry transforms the entire calling convention.
- level 0, [flip](bricks/009-flip.md) (009): Reverse the argument order of a two-argument function. Tiny but essential for composability: lets you reuse functions in contexts where the argument order is wrong.
- level 0, [identity](bricks/010-identity.md) (010): The simplest possible function. Returns its input unchanged. The zero element of function composition.
- level 0, [noop](bricks/012-noop.md) (012): The "do nothing" function. The identity element for side effects. Where identity preserves a value, noop preserves absence: it accepts anything and returns nothing.
- level 0, [partial](bricks/017-partial.md) (017): Partial application. Fix some arguments of a function, return a new function that takes the rest. The mechanism that makes all curried APIs possible.

## Logic and comparison

- level 0, [and](bricks/001-and.md) (001): Logical conjunction. Both conditions must be true. Also: combines predicates.
- level 0, [compare](bricks/004-compare.md) (004): Ordering comparison. Determines the relative order of two values.
- level 0, [equals](bricks/008-equals.md) (008): Structural equality comparison. Determines if two values are equivalent.
- level 0, [is-type](bricks/011-is-type.md) (011): Type inspection. Determine what kind of value something is. The primitive that enables runtime dispatch and validation.
- level 0, [not](bricks/013-not.md) (013): Logical negation. Inverts a boolean value. Also: wraps a predicate to invert its result.
- level 0, [or](bricks/015-or.md) (015): Logical disjunction. At least one condition must be true. Also: combines predicates.

## Values

- level 0, [clone](bricks/003-clone.md) (003): Create an independent deep copy of a value. The "isolation" primitive: ensures downstream mutations cannot affect the original. Without clone, composition with impure functions is unsafe.
- level 0, [nothing](bricks/014-nothing.md) (014): The absence of a value. The zero of data. Every type system needs a way to represent "there is no value here" without crashing.
- level 0, [pair](bricks/016-pair.md) (016): The simplest possible container. Two values, together. Everything more complex (lists, maps, trees) can be built from pairs. This is the atom of data structures.
- level 2, [option](bricks/047-option.md) (047): Eliminates null pointer exceptions by encoding "nothing" as a first-class value type.
- level 2, [result](bricks/049-result.md) (049): Represent computation outcomes (success or failure) as first-class values, eliminating try/catch and enabling composable error handling.

## Control flow

- level 1, [guard](bricks/022-guard.md) (022): Precondition validation primitive. Validates input against a set of conditions before allowing execution. The gatekeeper pattern.
- level 1, [if-then](bricks/023-if-then.md) (023): A composable conditional execution primitive. Takes a predicate and two branches (then/else). Returns the result of the executed branch.
- level 1, [loop](bricks/025-loop.md) (025): Composable iteration primitives. Functional wrappers for transform, filter, accumulate, and iterate-until patterns.
- level 1, [pipe](bricks/029-pipe.md) (029): Function composition primitive. Chains functions left-to-right so the output of each becomes the input of the next. The backbone of data flow.
- level 1, [select](bricks/033-select.md) (033): Pattern matching primitive. Maps an input to one of N branches based on matching conditions. The functional equivalent of switch/case but composable and type-safe.

## Failure handling

- level 1, [fallback](bricks/020-fallback.md) (020): Try the primary function; if it fails, try alternatives in order. Unlike retry (which repeats the same function), fallback tries different functions. The first one that succeeds wins.
- level 1, [race](bricks/030-race.md) (030): Run multiple async functions concurrently: first one to complete wins. The "competitive execution" primitive. Useful for timeouts, fallbacks, and redundant calls.
- level 1, [retry](bricks/032-retry.md) (032): Fault-tolerant execution primitive. Wraps an operation and retries on failure with configurable strategy.
- level 1, [timeout](bricks/037-timeout.md) (037): Bounded execution primitive. Wraps an async operation with a time limit. If the operation doesn't complete within the limit, it fails.
- level 1, [try-catch](bricks/038-try-catch.md) (038): Structured error capture and recovery. Wraps a function so that failures are caught and transformed rather than propagated. Unlike retry (which repeats), try-catch transforms the failure into a recoverable value or alternative path.
- level 2, [circuit-breaker](bricks/040-circuit-breaker.md) (040): (the spec gives no purpose)

## Collections

- level 1, [filter](bricks/021-filter.md) (021): Keep only elements that satisfy a predicate. The fundamental "select subset" primitive. Preserves element values, reduces collection size.
- level 1, [join](bricks/024-join.md) (024): Fan-in: combine multiple values (typically from a split) into one result using a joiner function. The "merge point" primitive. Inverse of split.
- level 1, [map](bricks/026-map.md) (026): Apply a transformation function to each element in a collection. The fundamental "transform all" primitive. Preserves collection structure, changes element values.
- level 1, [merge](bricks/028-merge.md) (028): Combine two or more values into one. Deep merge for objects, concatenation for arrays, composition for functions. The fundamental "combine" primitive.
- level 1, [reduce](bricks/031-reduce.md) (031): Accumulate a collection into a single value. The fundamental "aggregate" primitive. Collapses N elements into 1 result through successive application of a reducer function.
- level 1, [split](bricks/034-split.md) (034): Fan-out: send one input to multiple functions in parallel. Each function receives the same input independently. The "broadcast" primitive.
- level 2, [batch](bricks/039-batch.md) (039): (the spec gives no purpose)
- level 2, [iterator](bricks/043-iterator.md) (043): Unified interface for iterating over any collection or sequence, enabling composable iteration patterns.
- level 2, [lens](bricks/044-lens.md) (044): (the spec gives no purpose)
- level 2, [list](bricks/045-list.md) (045): Immutable singly-linked list with structural sharing for memory-efficient operations and predictable functional composition.
- level 2, [stream](bricks/051-stream.md) (051): (the spec gives no purpose)

## Time

- level 1, [debounce](bricks/018-debounce.md) (018): Delay execution until input settles. If called again before the delay expires, reset the timer. Only the last call within a burst fires. The "wait for calm" primitive.
- level 1, [defer](bricks/019-defer.md) (019): Schedule a function for later execution. The "do this next" primitive: defers work to the next tick, a specific delay, or an idle period.
- level 1, [throttle](bricks/036-throttle.md) (036): Limit execution frequency. Guarantees fn runs at most once per interval, no matter how often called. The "rate limiter" primitive.
- level 2, [scheduler](bricks/050-scheduler.md) (050): (the spec gives no purpose)

## Observation

- level 1, [memo](bricks/027-memo.md) (027): Cache results of expensive function calls. Given the same input, return the cached result instead of recomputing. The fundamental "remember" primitive.
- level 1, [tap](bricks/035-tap.md) (035): Execute a side-effect function without altering the data flow. The "peek" primitive: observe, log, debug, or trigger effects while the value passes through unchanged.
- level 2, [emitter](bricks/041-emitter.md) (041): (the spec gives no purpose)
- level 3, [monitor](bricks/057-monitor.md) (057): Observe a system or value over time, detect anomalies, and trigger alerts. The "watchdog" cell: polls, compares, and acts when thresholds are breached.

## Text and shape

- level 2, [matcher](bricks/046-matcher.md) (046): Readable case expressions for matching on values, types, and predicates without if/else chains.
- level 2, [transformer](bricks/052-transformer.md) (052): Composable data transformers that chain naturally via pipe, enabling readable ETL and data processing.
- level 2, [validator](bricks/053-validator.md) (053): Composable validators that return result<value, error>, enabling declarative validation pipelines.

## State

- level 3, [cache](bricks/055-cache.md) (055): Key-value store with TTL, eviction, and invalidation. The "remember with expiry" cell: sits between fetcher and consumer, reducing load on external systems.
- level 3, [state-machine](bricks/061-state-machine.md) (061): Manage explicit state transitions with guards and effects. The "workflow engine" cell: ensures only valid transitions happen, with side effects on entry/exit.
- level 3, [store](bricks/062-store.md) (062): Immutable state container with subscriptions and computed values. The "single source of truth" cell: holds application state, notifies on changes, supports derived state.

## Flow of work

- level 2, [pool](bricks/048-pool.md) (048): (the spec gives no purpose)
- level 3, [middleware](bricks/056-middleware.md) (056): Composable request/response interceptor chain. The "onion" cell: each layer wraps the next, can modify input before and output after. Express/Koa-style but functional.
- level 3, [pipeline](bricks/058-pipeline.md) (058): Multi-stage data processing with error handling, logging, and rollback. The "assembly line" cell: each stage transforms data, with full observability and failure recovery.
- level 3, [queue](bricks/059-queue.md) (059): Persistent async message queue with consumers and dead-letter handling. The "work buffer" cell: decouples producers from consumers with guaranteed delivery.
- level 3, [router](bricks/060-router.md) (060): Route inputs to handlers based on patterns. The "dispatcher" cell: matches incoming requests/messages/events to the right handler with parameter extraction.
- level 3, [worker](bricks/063-worker.md) (063): Long-running async task processor with lifecycle management. The "background job" cell: starts, runs, reports progress, and can be stopped gracefully.

## Outside world

- level 2, [fetcher](bricks/042-fetcher.md) (042): HTTP/data fetching with built-in retry, timeout, error handling: no try/catch needed.
- level 3, [api-client](bricks/054-api-client.md) (054): A complete HTTP client with resilience, serialization, and auth. The "talk to external services" cell.

## Audit trail

- level 0, [hash](bricks/090-hash.md) (090): A fingerprint of a value: a short text that is the same for equal values, the same in every language, and different for different values in practice. Added 22 Nov 2026 as the base of the governance column: a log entry is sealed by the hash of the entry before it.
- level 0, [valid-text](bricks/098-valid-text.md) (098): Says whether a text is valid Unicode, and repairs a text that is not, in one way that is the same in every language. A JSON escape such as `"\ud800"` gives a lone surrogate: half of a pair, which is not a character and has no UTF-8 form. A Go string can hold bytes that are not UTF-8. A brick that hashes, stores or compares text has to decide what such text is. Until 7 Dec 2026 three bricks decided it each in their own code (level 0 `hash`, level 2 `record`, level 4 `keeper`), and those three copies gave three recorded faults (BUGS.md, 29 Nov, 30 Nov and 6 Dec 2026). This brick is that decision, written once and proved.
- level 1, [chain](bricks/091-chain.md) (091): A log you can only add to, where any later change to a past entry can be found. The fundamental "this is what happened, in this order, and nobody edited it" primitive: the base for audit trails, decision records and approvals.
- level 1, [signature](bricks/092-signature.md) (092): Prove who stands behind a value. The holder of a secret key signs; anyone with the matching public key can check the signature, and nobody without the secret key can make one.
- level 2, [record](bricks/093-record.md) (093): A decision record: who did what, under which rule, and when, kept in a level 1 chain. The log an auditor reads to answer "what did the agent do, what allowed it, and has anyone changed the answer since".
- level 3, [gate](bricks/094-gate.md) (094): An action runs only when its rule allows it. A rule may demand an approval from someone other than the requester ("four eyes"). Every request, approval, denial and completion is a level 2 record, so the log alone shows that each action was allowed when it ran.
- level 4, [keeper](bricks/095-keeper.md) (095): Keep a gate's log in a file, so that programs and people can share one gate across runs and machines. The gate (level 3) decides; the keeper remembers, lets one writer in at a time, supplies the clock and the key, and carries the pattern for acting on the outside world at most once.
- level 5, [kept-machine](bricks/096-kept-machine.md) (096): A state machine that is where it was after a restart. Every accepted event is recorded in a keeper log, with the state and the context it led to. Nothing else holds the machine's state: a new process that opens the same log finds the machine where the last one left it.
- level 5, [toolbox](bricks/097-toolbox.md) (097): An agent's tools, reachable only through the gate. A toolbox holds a set of tools for one asker on one keeper log. Every use of a tool is a request in that log, and the tool runs only inside the keeper's `act`: only when the gate allows it, and at most once. On top of the keeper (level 4) it adds the things two outside users each had to write by hand.

## Systems

- level 4, [api-gateway](bricks/064-api-gateway.md) (064): External-facing HTTP service layer. Routes requests, applies auth, rate limits, and forwards to internal handlers. The "front door" organ.
- level 4, [auth-system](bricks/065-auth-system.md) (065): Complete authentication and authorization system. Identity verification, token management, and permission checking. Composed entirely from Level 3 cells.
- level 4, [bug-detector](bricks/066-bug-detector.md) (066): Observe a running process in real-time, detect anomalous behavior (bugs, crashes, degradation), and immediately flash an alert. The "immune system" of a software organism: it doesn't fix the bug, it detects it and screams.
- level 4, [data-pipeline](bricks/067-data-pipeline.md) (067): End-to-end data processing system: extract from sources, transform, load to destinations. The "ETL engine" organ: orchestrates multiple pipelines with monitoring and error recovery.
- level 4, [event-bus](bricks/068-event-bus.md) (068): Application-wide event system with routing, persistence, and replay. The "nervous system" organ: connects all cells and organs via events, with guaranteed delivery and ordering.
- level 4, [notification-system](bricks/069-notification-system.md) (069): Multi-channel notification delivery with templates, preferences, and batching. The "voice" organ: sends the right message to the right person via the right channel at the right time.
- level 4, [task-engine](bricks/070-task-engine.md) (070): Orchestrate complex multi-step workflows with dependencies, retries, and human-in-the-loop. The "brain" organ: manages task graphs where steps depend on each other's outputs.

## Programs

- level 5, [agent](bricks/071-agent.md) (071): An autonomous AI agent. Receives instructions, plans, executes tools, and delivers results. The most complex organism, and the one that builds all the others in the dark factory.
- level 5, [cli-tool](bricks/072-cli-tool.md) (072): A complete command-line application. Parses arguments, routes to commands, executes workflows, and reports results. Composed entirely from lower levels.
- level 5, [web-service](bricks/073-web-service.md) (073): A complete web application. Zero new code: pure composition of Level 4 organs. The proof that the stack works: from axioms to production service through locked, tested layers.

## Self-building

- level 6, [council](bricks/074-council.md) (074): The 5-agent evaluation engine. Each council member is an L5 agent with a specialized lens (correctness, style, completeness, performance, composability). Reads code + spec + language, produces per-lens scores, and synthesizes actionable feedback for retry.
- level 6, [evolver](bricks/075-evolver.md) (075): The self-improvement engine. Optimizes the factory itself by forking build strategies, running A/B experiments (control vs variant), measuring compound effects, detecting regressions, selecting winners, and returning applicable strategy configs.
- level 6, [factory](bricks/076-factory.md) (076): The dark factory runtime. The autonomous build system that reads specs, invokes builders (L5 agents), runs council evaluation, retries on failure, locks on success, and progresses through levels. The ouroboros -- it composes ALL lower levels to produce ALL lower levels.
- level 7, [federation](bricks/077-federation.md) (077): Multi-factory coordinator. Manages a pool of L6 factories, each potentially specialized by domain, language, or workload. Routes build requests to the best-fit factory, cascades updates across all members, and tracks cross-factory health.
- level 7, [genesis](bricks/078-genesis.md) (078): Factory-of-factories. Takes a domain specification and produces a specialized L6 factory. Decomposes the domain into subsystems, maps subsystems to existing primitives via known primitives list, identifies gaps (subsystems with no matching primitives), and spawns a new factory with domain-specific primitives pre-loaded.
- level 7, [registry](bricks/079-registry.md) (079): Semantic primitive marketplace. Stores all locked primitives with their composition graphs, metadata, and lineage. Supports semantic search (e.g. "validator for financial compliance" finds best-fit L2 variant), tracks which projects depend on which primitives, and detects breaking changes before they propagate.

## Reflection

- level 8, [discoverer](bricks/080-discoverer.md) (080): Finds primitives that are missing. A gap is two primitives that are often composed together while no primitive is dedicated to the pair. The discoverer finds the gaps in the registries it is given, makes one proposal for each gap, and has a council decide each proposal.
- level 8, [governor](bricks/081-governor.md) (081): Governance above the ecosystems. A governor keeps rules that primitives must respect, keeps the conflicts between primitives, audits primitives against the rules that are active, and says what a change to one primitive can break.
- level 8, [observer](bricks/082-observer.md) (082): Meta-analysis across ecosystems. Watches all factories and ecosystems, detects composition patterns, identifies merge and deprecation candidates, and surfaces actionable insights about code quality trends across the entire system.
- level 9, [philosopher](bricks/083-philosopher.md) (083): Questions the structure of a system and shows what a change to it would do. The philosopher is given a description of a system: its primitives, what each depends on, and its rules. It asks the questions that weigh most, simulates a removal, a merge or a move to another level without changing anything, and makes proposals that carry their simulations and a recommendation. Its output is understanding: who acts on a proposal is decided elsewhere.
- level 9, [synthesizer](bricks/084-synthesizer.md) (084): Works between domains. A domain is a set of primitives, each with properties, and the relationships between them. For every two domains the synthesizer maps primitives of the first to primitives of the second by how alike they are, says what each domain has that the other lacks, and proposes abstractions that neither domain has: a fusion or a bridge for two primitives that correspond, a transposition for a primitive with no counterpart.
- level 9, [transcender](bricks/085-transcender.md) (085): Applies the layered model to a domain that need not be software. Given the concepts of a domain and what each builds on, the transcender puts the concepts in layers, each layer building only on the layers below it; names the concepts that can have no layer, because they build on each other in a circle; finds for each concept the software primitive nearest to it; and gives one spec item for each layered concept.
- level 10, [empathy](bricks/086-empathy.md) (086): A model of each user, built from what the user was seen to do and from nothing else. The empathy observes interactions (queries, navigations, errors, feedback) and keeps the newest of each user. From those it reads a profile: the user's expertise, preferences, goals and frustrations. From the profile it reads the needs the user is likely to have, most certain first, and gives one recommendation for each of the most certain needs.
- level 10, [mirror](bricks/087-mirror.md) (087): Lets a system see how it decides. A mirror watches one system. Each decision the system traces is kept as it was given: what was decided, the chain of reasoning behind it, and what else could have been decided. From the decisions the mirror finds biases (the same preference again and again) and blind spots (what was never chosen, never tested, or dropped), and it writes journal entries of what it had found at that moment.
- level 10, [narrative](bricks/088-narrative.md) (088): Keeps the story of a system across time. The events of the system are chronicled, each with its time. The narrative puts them in chapters, a chapter ending where the story turns to something else. An arc says where a part of the system started, where it is heading now and where it means to go; the narrative names the arcs whose heading has left that mission (drift), with where they are heading instead and since which events. A report says how much of a period fits an arc, which events fit none, and whether the period was of value.
