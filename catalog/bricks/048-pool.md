# 048 · pool

Level 2 (Compounds) · family: Flow of work · introduced 2026-03-03

## What it is

(the spec gives no purpose)

## Interface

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

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

21 theorems in `proofs/lean/Uncode/Level2.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `pool_starts_sound`: A fresh pool is sound.
- `pool_acquire_keeps_it_sound`: Asking never breaks the promise: still at most `size` resources, and nobody waits needlessly.
- `pool_release_keeps_it_sound`: Giving back never breaks the promise either.
- `pool_give_up_keeps_it_sound`: Giving up a place in line never breaks it.
- `pool_idle_resource_is_reused`: An idle resource is handed over at once, and none is made.
- `pool_makes_one_while_there_is_room`: With nothing idle and room left, a new one is made and handed over at once.
- `pool_full_means_wait`: A full pool makes nothing more: the asker joins the end of the line and the counts do not move.
- `pool_release_serves_the_first_in_line`: A resource given back goes straight to the first in line: it never lies idle while someone waits.
- `pool_release_with_no_line_goes_idle`: With nobody waiting, a resource given back lies idle for the next asker.
- `pool_release_of_nothing_changes_nothing`: Giving back when nothing is out changes nothing: a pool cannot be made to grow by extra releases.
- `pool_release_then_acquire_makes_nothing`: Giving a resource back and asking for one again leaves the counts where they were: nothing new is made.
- `pool_give_up_keeps_the_order`: Whoever gives up leaves the line, and the order of everyone else is kept: stated here for the second in line.
- `pool_life_starts_accounted`: A fresh pool has every resource accounted for.
- `pool_life_acquire_keeps_account`: Asking loses no resource and destroys none twice.
- `pool_life_release_keeps_account`: Giving back loses no resource, before or after close.
- `pool_life_close_keeps_account`: Closing loses no resource.
- `pool_closed_refuses`: A closed pool hands out nothing and makes nothing.
- `pool_closed_keeps_nothing`: Once closed, a pool stays closed and keeps nothing idle, whatever is given back.
- `pool_release_after_close_destroys`: A resource given back after close is destroyed, not dropped.
- `pool_close_destroys_the_idle`: Close destroys every idle resource.
- `pool_closed_and_all_back_destroys_everything`: Once nothing is idle and nothing is handed out, as after close when everything has come back, every resource ever made was destroyed.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-2/pool` |
| Python | `implementations/python/level-2/pool` |
| Go | `implementations/go/level-2/pool` |
| Rust | `implementations/rust/level-2/src/pool.rs` |
| lunna | `implementations/lunna/level-2/pool.lunna` |
| Reasoning pattern | `implementations/reasoning/level-2/pool` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pool_diff.py`, 300 cases.

## Faults found

9 rows in `BUGS.md`: 4 failed the spec as it stood, 3 were choices where the spec was silent, 0 were missing parts, 2 were wrong statements in the spec. Rows 94 to 98, 715, 717, 744, 804.

## Spec

`specs/level-2/pool/SPEC.md`, `specs/level-2/pool/SCENARIOS.md`
