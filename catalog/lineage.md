# Lineage

Change one brick, and which others might notice? This page answers that: what each brick imports and what imports it, read from the TypeScript code (the spec's own list can be older). Most used first. Written by `scripts/build_catalog.py`.

| Brick | Level | Imports | Imported by |
|---|---|---|---|
| [result](bricks/049-result.md) | 2 | none | api-client, middleware, monitor, pipeline, router, state-machine, worker, api-gateway, auth-system, bug-detector, data-pipeline, notification-system, task-engine, kept-machine |
| [emitter](bricks/041-emitter.md) | 2 | none | cache, monitor, pipeline, queue, state-machine, worker, api-gateway, auth-system, bug-detector, data-pipeline, event-bus, notification-system, task-engine |
| [hash](bricks/090-hash.md) | 0 | none | chain, signature, record, gate, keeper, kept-machine, toolbox |
| [store](bricks/062-store.md) | 3 | lens | auth-system, event-bus, notification-system, task-engine, agent, cli-tool |
| [chain](bricks/091-chain.md) | 1 | hash | record, gate, keeper, kept-machine, toolbox |
| [cache](bricks/055-cache.md) | 3 | emitter, option | api-gateway, auth-system, data-pipeline, notification-system, agent |
| [state-machine](bricks/061-state-machine.md) | 3 | emitter, result | api-gateway, bug-detector, task-engine, agent, kept-machine |
| [event-bus](bricks/068-event-bus.md) | 4 | emitter, queue, store | agent, cli-tool, web-service, council, factory |
| [task-engine](bricks/070-task-engine.md) | 4 | emitter, result, state-machine, store | agent, web-service, council, evolver, factory |
| [retry](bricks/032-retry.md) | 1 | none | fetcher, api-client, pipeline, worker |
| [signature](bricks/092-signature.md) | 1 | hash | gate, keeper, kept-machine, toolbox |
| [timeout](bricks/037-timeout.md) | 1 | none | fetcher, api-client, pipeline, worker |
| [middleware](bricks/056-middleware.md) | 3 | result | api-gateway, auth-system, agent, cli-tool |
| [gate](bricks/094-gate.md) | 3 | hash, chain, signature, record | keeper, kept-machine, toolbox |
| [agent](bricks/071-agent.md) | 5 | cache, middleware, state-machine, store, event-bus, notification-system, task-engine | council, evolver, factory |
| [valid-text](bricks/098-valid-text.md) | 0 | none | record, keeper |
| [record](bricks/093-record.md) | 2 | hash, valid-text, chain | gate, keeper |
| [monitor](bricks/057-monitor.md) | 3 | emitter, result | api-gateway, bug-detector |
| [keeper](bricks/095-keeper.md) | 4 | hash, valid-text, chain, signature, record, gate | kept-machine, toolbox |
| [notification-system](bricks/069-notification-system.md) | 4 | emitter, result, cache, store | agent, web-service |
| [factory](bricks/076-factory.md) | 6 | event-bus, task-engine, agent | federation, genesis |
| [circuit-breaker](bricks/040-circuit-breaker.md) | 2 | none | api-client |
| [fetcher](bricks/042-fetcher.md) | 2 | retry, timeout | api-client |
| [lens](bricks/044-lens.md) | 2 | none | store |
| [option](bricks/047-option.md) | 2 | none | cache |
| [validator](bricks/053-validator.md) | 2 | none | pipeline |
| [pipeline](bricks/058-pipeline.md) | 3 | retry, timeout, emitter, result, validator | data-pipeline |
| [queue](bricks/059-queue.md) | 3 | emitter | event-bus |
| [router](bricks/060-router.md) | 3 | result | api-gateway |
| [api-gateway](bricks/064-api-gateway.md) | 4 | emitter, result, cache, middleware, monitor, router, state-machine | web-service |
| [auth-system](bricks/065-auth-system.md) | 4 | emitter, result, cache, middleware, store | web-service |
| [data-pipeline](bricks/067-data-pipeline.md) | 4 | emitter, result, cache, pipeline | web-service |
| [and](bricks/001-and.md) | 0 | none | none |
| [apply](bricks/002-apply.md) | 0 | none | none |
| [clone](bricks/003-clone.md) | 0 | none | none |
| [compare](bricks/004-compare.md) | 0 | none | none |
| [compose](bricks/005-compose.md) | 0 | none | none |
| [constant](bricks/006-constant.md) | 0 | none | none |
| [converge](bricks/089-converge.md) | 0 | none | none |
| [curry](bricks/007-curry.md) | 0 | none | none |
| [equals](bricks/008-equals.md) | 0 | none | none |
| [flip](bricks/009-flip.md) | 0 | none | none |
| [identity](bricks/010-identity.md) | 0 | none | none |
| [is-type](bricks/011-is-type.md) | 0 | none | none |
| [noop](bricks/012-noop.md) | 0 | none | none |
| [not](bricks/013-not.md) | 0 | none | none |
| [nothing](bricks/014-nothing.md) | 0 | none | none |
| [or](bricks/015-or.md) | 0 | none | none |
| [pair](bricks/016-pair.md) | 0 | none | none |
| [partial](bricks/017-partial.md) | 0 | none | none |
| [debounce](bricks/018-debounce.md) | 1 | none | none |
| [defer](bricks/019-defer.md) | 1 | none | none |
| [fallback](bricks/020-fallback.md) | 1 | none | none |
| [filter](bricks/021-filter.md) | 1 | none | none |
| [guard](bricks/022-guard.md) | 1 | none | none |
| [if-then](bricks/023-if-then.md) | 1 | none | none |
| [join](bricks/024-join.md) | 1 | none | none |
| [loop](bricks/025-loop.md) | 1 | none | none |
| [map](bricks/026-map.md) | 1 | none | none |
| [memo](bricks/027-memo.md) | 1 | none | none |
| [merge](bricks/028-merge.md) | 1 | none | none |
| [pipe](bricks/029-pipe.md) | 1 | none | none |
| [race](bricks/030-race.md) | 1 | none | none |
| [reduce](bricks/031-reduce.md) | 1 | none | none |
| [select](bricks/033-select.md) | 1 | none | none |
| [split](bricks/034-split.md) | 1 | none | none |
| [tap](bricks/035-tap.md) | 1 | none | none |
| [throttle](bricks/036-throttle.md) | 1 | none | none |
| [try-catch](bricks/038-try-catch.md) | 1 | none | none |
| [batch](bricks/039-batch.md) | 2 | none | none |
| [iterator](bricks/043-iterator.md) | 2 | none | none |
| [list](bricks/045-list.md) | 2 | none | none |
| [matcher](bricks/046-matcher.md) | 2 | none | none |
| [pool](bricks/048-pool.md) | 2 | none | none |
| [scheduler](bricks/050-scheduler.md) | 2 | none | none |
| [stream](bricks/051-stream.md) | 2 | none | none |
| [transformer](bricks/052-transformer.md) | 2 | none | none |
| [api-client](bricks/054-api-client.md) | 3 | retry, timeout, circuit-breaker, fetcher, result | none |
| [worker](bricks/063-worker.md) | 3 | retry, timeout, emitter, result | none |
| [bug-detector](bricks/066-bug-detector.md) | 4 | emitter, result, monitor, state-machine | none |
| [cli-tool](bricks/072-cli-tool.md) | 5 | middleware, store, event-bus | none |
| [kept-machine](bricks/096-kept-machine.md) | 5 | hash, chain, signature, result, gate, state-machine, keeper | none |
| [toolbox](bricks/097-toolbox.md) | 5 | hash, chain, signature, gate, keeper | none |
| [web-service](bricks/073-web-service.md) | 5 | api-gateway, auth-system, data-pipeline, event-bus, notification-system, task-engine | none |
| [council](bricks/074-council.md) | 6 | event-bus, task-engine, agent | none |
| [evolver](bricks/075-evolver.md) | 6 | task-engine, agent | none |
| [federation](bricks/077-federation.md) | 7 | factory | none |
| [genesis](bricks/078-genesis.md) | 7 | factory | none |
| [registry](bricks/079-registry.md) | 7 | none | none |
| [discoverer](bricks/080-discoverer.md) | 8 | none | none |
| [governor](bricks/081-governor.md) | 8 | none | none |
| [observer](bricks/082-observer.md) | 8 | none | none |
| [philosopher](bricks/083-philosopher.md) | 9 | none | none |
| [synthesizer](bricks/084-synthesizer.md) | 9 | none | none |
| [transcender](bricks/085-transcender.md) | 9 | none | none |
| [empathy](bricks/086-empathy.md) | 10 | none | none |
| [mirror](bricks/087-mirror.md) | 10 | none | none |
| [narrative](bricks/088-narrative.md) | 10 | none | none |
