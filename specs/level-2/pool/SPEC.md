# pool — Resource Pooling

## Core Operations

#### `pool(create, options) → pool`
Create resource pool.
```
pool(() => createConnection(), { size: 10 })
```

#### `acquire(pool) → promise<resource>`
Get resource from pool or wait.
```
conn = await acquire(pool)
```

#### `release(pool, resource) → void`
Return resource to pool.
```
release(pool, conn)
```

#### Options
- `size: n` — pool size
- `timeout: ms` — acquisition timeout. **In Python this is seconds:** `timeout=30.0`; `max_idle_time` too

## Holdout Scenarios
1. Available resource
2. Wait when exhausted
3. Timeout on wait
4. Release reuses resource
5. Cleanup on error

## Rules proved in Lean, and what the code is held to (24 Nov 2026)
`proofs/lean/Uncode/Level2.lean`, section pool: 21 theorems about a model. The model counts resources and keeps the line of those waiting; a second, smaller model follows a pool to its closing and counts what becomes of every resource; one thing happens at a time. The code in each language is tested against the rules; it is not itself proved.
- **There are never more resources than the size**, through every acquire, release and give-up.
- **Nobody waits while a resource lies idle, or while there is room to make one.**
- **An idle resource is handed over at once, and none is made.** With nothing idle and room left, one is made and handed over at once.
- **A full pool makes nothing more:** the asker joins the end of the line.
- **A resource given back goes straight to the first in line.** With nobody waiting it lies idle for the next asker.
- **Giving back when nothing is out changes nothing:** extra releases cannot make a pool grow.
- **Whoever gives up waiting leaves the line, and everyone else keeps their place.**
- **Every resource ever made is in exactly one place: idle, handed out, or destroyed** (added 25 Nov 2026, with the four below). None is lost and none is destroyed twice, through every acquire, release and close.
- **Close destroys every idle resource.** A closed pool hands out nothing and makes nothing, and stays closed.
- **A resource given back after close is destroyed, not kept and not dropped.**
- **After close, once everything handed out has come back, every resource ever made has been destroyed.**
- Held to the closing rules: Python (both pools) and TypeScript. Go's pool has no close, so the rules say nothing about it. Rust holds the first model only; lunna holds both.

### The scenarios describe a different brick
This file describes a pool of resources: `acquire`, `release`, a size, a timeout. SCENARIOS.md describes a limiter for running tasks: `pool(2).map(fn, items)`, `run`, `drain`, `clear`. All three implementations built the resource pool described here; the task limiter is not built in any language. It could be built on this brick (acquire, run the task, release), and the first rule above would then give "never more than `size` tasks at once".

### Fixed
- **TypeScript made more resources than the size** when several callers asked at once: a pool of size 2 asked five times made five. Room was checked before the wait for the new resource and counted after it.
- **Python (both pools): the first in line could wait for ever.** A resource given back was put down and the first in line was woken to look for it. A caller that gave its resource back and asked again at once took it every time, and the one waiting ran into its limit. Now it is handed over directly, as in TypeScript and Go.
- **Python: a closed pool could make a resource, and those waiting were not told of the close.** They are now told at once. `acquire(timeout=0)` does not wait; it used to wait the pool's own limit.

### Choices made where this spec was silent
- **Go: a resource given back twice is ignored the second time.** Before, it went into the pool twice: two holders then got the same resource and another one was lost. A resource the pool never handed out is ignored too.
- **Python (async): no fixed delay before making a resource.** Before, every acquire that had to make one first waited 0.1 s for an idle one, and the limit ran 0.1 s long.
- **Python: a resource given back after close is destroyed** (`on_destroy` is called). Before, it was dropped.
- **Python: a resource is made outside the lock**, so the others can take, give back and run out of time meanwhile. The function that makes resources can therefore run in two threads at once. When making one fails, the next in line may try.
- **Python (async): a plain function that hands back something to wait for is waited for** when making a resource.
- **TypeScript: an infinite `timeout` is no limit**, and one longer than one timer can hold is kept. Before, it ran out after 1 ms.

### Still different between languages, not changed
- **Go makes every resource when the pool is created**; TypeScript and Python make them as they are asked for.
- **Go tells resources apart only if their type can be compared** (pointers, numbers, text). For other types it limits by count.
- **TypeScript and Python refuse a release of something not handed out with an error; Go ignores it.**
- **When making a resource fails in TypeScript, callers already waiting are not told**; they wait until a release or their timeout.

Rust and lunna hold the machine itself. In Rust a resource is moved to its holder and moved back, so giving the same one back twice cannot be written.
