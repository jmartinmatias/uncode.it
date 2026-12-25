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
- `timeout: ms` — acquisition timeout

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

Found on 25 Dec 2026, while running the two Lean machines beside the code (`scripts/pool_diff.py`):
- **Python (both pools): a resource given back went to whoever asked first, not to the first in line.** Whoever gave back and asked again at once got it back, and those in line waited until their limit ran out. Now it is handed to the first in line, as in TypeScript and Go.
- **Python (both pools): a closed pool made a resource and handed it out** to someone who was in line at the closing.
- **Python: whoever had come to the pool's lock before the closing was served after it.** Both pools made a resource for an asker; the thread pool also kept one given back, and never destroyed it.
- **Python (threads): `acquire(timeout=0)` waited the pool's own limit** (30 s by default). It now gives up at once, as in the async pool.
- **Python (threads): when making a resource failed, the next in line was not told that there was room**: neither when the first in line had to make it, nor when a release made one in place of one too old.
- **Python (async) and TypeScript: at the closing, the first resource that failed to go kept the others from being destroyed.** Now every idle one is destroyed, and the first error comes at the end.

### Choices made where this spec was silent
- **Go: a resource given back twice is ignored the second time.** Before, it went into the pool twice: two holders then got the same resource and another one was lost. A resource the pool never handed out is ignored too.
- **Python (async): no fixed delay before making a resource.** Before, every acquire that had to make one first waited 0.1 s for an idle one, and the limit ran 0.1 s long.
- **Python: a resource given back after close is destroyed** (`on_destroy` is called). Before, it was dropped.
- **Python (async): a plain function that hands back something to wait for is waited for** when making a resource.

### Still different between languages, not changed
- **Go makes every resource when the pool is created**; TypeScript and Python make them as they are asked for.
- **Go tells resources apart only if their type can be compared** (pointers, numbers, text). For other types it limits by count.
- **TypeScript and Python refuse a release of something not handed out with an error; Go ignores it.** After close Python ignores it too.
- **When a pool closes, TypeScript tells those in line at once; Python leaves them waiting until their limit runs out.** Neither serves them.
- **Go and Rust take a size below 1 as 1**; in TypeScript and Python a pool of size 0 serves nobody.
- **When making a resource fails in TypeScript, callers already waiting are not told**; they wait until a release or their timeout.
- **Python makes a resource with the pool's lock held.** While one is being made, nobody else is served or gives back, and the limit of whoever asks does not run out. TypeScript goes on meanwhile; one that was being made at the closing is still handed over.
- **A limit too long for a timer.** TypeScript gives up after 1 ms when the timeout is above 2^31 - 1 ms (24.8 days) or infinite. Python (threads) raises OverflowError when the limit is infinite and the pool is full.
- **When a resource given back after close fails to go**, the async pool's `release` raises the error and the thread pool logs it. TypeScript's `release` returns, and the unhandled rejection ends a Node program.
- **`min_size` and `max_idle_time` are options of Python's thread pool only.** The async pool takes them and does nothing with them.
- **Go says of a cancelled context that the limit ran out** (`ErrAcquireTimeout`) when the pool has a limit of its own. Whoever asks with a context already cancelled while a resource lies idle is served or refused by chance.
- **No pool can tell who holds a resource.** One given back a second time, after it went to someone else, is taken back, and two may then share it.

Rust and lunna hold the machine itself. In Rust a resource is moved to its holder and moved back, so giving the same one back twice cannot be written.
