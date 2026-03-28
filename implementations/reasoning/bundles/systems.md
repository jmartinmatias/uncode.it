# Reasoning Bundle: Systems
**Patterns:** 20 | **Token cost:** ~1906 | **Use when:** System patterns with I/O, state, and infrastructure.
**Invoke syntax:** `<pattern-id>(param=value, ...)` — returns Ok(result) | Err(reason)
---

## REASONING PRIMITIVE: api-client [L3, system]
**Invoke:** `api-client(A need to retrieve or send information to an external system with a defined interface)`
**Contract:** Establish a configured communication channel with auth, retry, timeout, serializ → Reliable external communication that never throws, always re.
**Composes:** fetcher, result, circuit breaker, middleware.
---

## REASONING PRIMITIVE: cache [L3, system]
**Invoke:** `cache(Reasoning tasks that recur with the same inputs, where re-derivation is expensive)`
**Contract:** Store conclusions keyed by their inputs; serve from cache on repeat queries; exp → Dramatically faster responses for repeated questions, with c.
**Composes:** option, fetcher, scheduler, emitter.
---

## REASONING PRIMITIVE: middleware [L3, system]
**Invoke:** `middleware(Core reasoning that needs to be augmented with logging, validation, authentication, or transformatio)`
**Contract:** Wrap the core in layers that can modify input before and output after, or short- → Clean separation between what you're reasoning about and the.
**Composes:** transformer, validator, result, emitter.
---

## REASONING PRIMITIVE: monitor [L3, system]
**Invoke:** `monitor(A system, process, or situation that needs ongoing observation)`
**Contract:** Poll periodically, check against thresholds, track trends, and alert on anomalie → Early warning when something is going wrong, with trend data.
**Composes:** stream, validator, emitter, circuit breaker.
---

## REASONING PRIMITIVE: pipeline [L3, system]
**Invoke:** `pipeline(A complex analysis that decomposes into ordered stages, each transforming the output of the previous)`
**Contract:** Chain stages with inter-stage validation, per-stage error handling, and rollback → A robust multi-step analysis where failures are localized, d.
**Composes:** transformer, result, validator, emitter.
---

## REASONING PRIMITIVE: queue [L3, system]
**Invoke:** `queue(Work items produced at a different rate than they can be consumed)`
**Contract:** Buffer them in a FIFO queue; producers add freely, consumers process at their ow → Smooth throughput despite bursty input, with guaranteed deli.
**Composes:** list, result, scheduler, circuit breaker.
---

## REASONING PRIMITIVE: router [L3, system]
**Invoke:** `router(An incoming question, request, or problem of unknown type)`
**Contract:** Match it against known patterns and dispatch to the appropriate specialized hand → The right reasoning strategy applied to the right problem, w.
**Composes:** matcher, result, validator, middleware.
---

## REASONING PRIMITIVE: state-machine [L3, system]
**Invoke:** `state-machine(A process that moves through distinct phases, where only certain transitions are valid)`
**Contract:** Define states, valid transitions, guard conditions, and effects on entry/exit → Disciplined progression that prevents impossible states and .
**Composes:** matcher, result, emitter, validator.
---

## REASONING PRIMITIVE: store [L3, system]
**Invoke:** `store(A body of knowledge or state that evolves over time and has multiple consumers)`
**Contract:** Centralize it in an immutable store with controlled updates, change notification → A consistent, auditable worldview that all reasoning can rel.
**Composes:** lens, emitter, stream, option.
---

## REASONING PRIMITIVE: worker [L3, system]
**Invoke:** `worker(Long-running or computationally expensive tasks that shouldn't block the main flow)`
**Contract:** Delegate to a managed worker with lifecycle controls, progress reporting, and fa → Background processing with full visibility and graceful shut.
**Composes:** queue, stream, result, circuit breaker.
---

## REASONING PRIMITIVE: api-gateway [L4, system]
**Invoke:** `api-gateway(a complex or ambiguous input requiring different types of analysis)`
**Contract:** classify the input and dispatch it to the right reasoning strategy → the output from the matched reasoning pathway, or a rejectio.
**Composes:** auth-system, event-bus, notification-system. **Antidote:** identity.
---

## REASONING PRIMITIVE: auth-system [L4, system]
**Invoke:** `auth-system(a claim, argument, or proposed action with an implicit authority)`
**Contract:** verify the source, check the credentials, validate the right to proceed → authenticated reasoning that can be trusted, or a rejection .
**Composes:** api-gateway, task-engine, bug-detector. **Antidote:** tap.
---

## REASONING PRIMITIVE: bug-detector [L4, system]
**Invoke:** `bug-detector(an active reasoning process producing intermediate results)`
**Contract:** check each result against known error patterns and health rules → an alert if a flaw is detected, or a clean signal if reasoni.
**Composes:** data-pipeline, event-bus, auth-system. **Antidote:** guard.
---

## REASONING PRIMITIVE: data-pipeline [L4, system]
**Invoke:** `data-pipeline(a collection of raw observations, facts, or data points)`
**Contract:** pass each through ordered stages of filtering, transformation, and synthesis → refined, structured output ready for use in decisions.
**Composes:** bug-detector, event-bus, task-engine. **Antidote:** identity.
---

## REASONING PRIMITIVE: event-bus [L4, system]
**Invoke:** `event-bus(a significant development, conclusion, or change in one reasoning process)`
**Contract:** publish it as an event that any interested process can subscribe to → decoupled coordination — each subscriber reacts in its own w.
**Composes:** api-gateway, notification-system, bug-detector. **Antidote:** pipe.
---

## REASONING PRIMITIVE: notification-system [L4, system]
**Invoke:** `notification-system(an important finding, conclusion, or alert that others need to know)`
**Contract:** format it for the audience, choose the delivery channel, respect timing and urge → the recipient receives and can act on the insight appropriat.
**Composes:** event-bus, auth-system, data-pipeline. **Antidote:** select.
---

## REASONING PRIMITIVE: task-engine [L4, system]
**Invoke:** `task-engine(a complex goal that requires multiple dependent reasoning steps)`
**Contract:** decompose into tasks, resolve dependencies, execute in order, pause when human i → the final result, assembled from the outputs of all complete.
**Composes:** data-pipeline, auth-system, bug-detector. **Antidote:** reduce.
---

## REASONING PRIMITIVE: agent [L5, system]
**Invoke:** `agent(a goal stated in natural terms, plus a set of available reasoning tools)`
**Contract:** plan an approach, execute steps using tools, self-correct on failure, remember a → a goal accomplished through autonomous multi-step reasoning.
**Composes:** cli-tool, web-service, task-engine. **Antidote:** cli-tool.
---

## REASONING PRIMITIVE: cli-tool [L5, system]
**Invoke:** `cli-tool(a named reasoning command with explicit arguments)`
**Contract:** parse the command, validate inputs, execute the specific thinking operation → a determinate result, or clear error with usage guidance.
**Composes:** web-service, task-engine, api-gateway. **Antidote:** agent.
---

## REASONING PRIMITIVE: web-service [L5, system]
**Invoke:** `web-service(a domain requiring persistent, multi-capability reasoning available on demand)`
**Contract:** integrate authentication, routing, workflows, events, and monitoring into a unif → a reasoning system that handles diverse requests reliably an.
**Composes:** api-gateway, auth-system, task-engine, event-bus. **Antidote:** split.
---
