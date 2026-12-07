# 067 · data-pipeline

Level 4 (Systems) · family: Systems · introduced 2026-03-03

## What it is

End-to-end data processing system: extract from sources, transform, load to destinations. The "ETL engine" organ — orchestrates multiple pipelines with monitoring and error recovery.

## Interface

```
dataPipeline(config) → DataPipeline

Config:
  sources: { [name]: SourceConfig }     (where data comes from)
  stages: StageConfig[]                  (ordered processing steps)
  destinations: { [name]: DestConfig }   (where results go)
  errorPolicy: 'stop' | 'skip' | 'dead-letter'

dp.start()              → void
dp.stop()               → Promise<void>
dp.status()             → { running, processed, failed, throughput }
dp.replay(from, to)     → void  (reprocess historical data)
dp.on(event, fn)        → unsubscribe

Events: 'record:processed', 'record:failed', 'stage:error', 'pipeline:complete', 'throughput'
```

## Built from

Imports, in the TypeScript code: [emitter](041-emitter.md) (level 2), [result](049-result.md) (level 2), [cache](055-cache.md) (level 3), [pipeline](058-pipeline.md) (level 3).

## Used by

[web-service](073-web-service.md) (level 5).

## Rules proved

12 theorems in `proofs/lean/Uncode/Level4.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `dp_stages_in_order`: The stages run in order: running a row of stages after another is running the two rows.
- `dp_stopped_is_final`: A stopped run looks at nothing more.
- `dp_every_record_counted`: Every record is accounted for: until the run stops, each one is processed, failed or skipped, exactly one of the three.
- `dp_skip_counts_all`: Under `skip` and `dead` the run never stops, so every record is counted.
- `dp_stop_fails_once`: Under `stop` a run fails at most once: the first failure ends it.
- `dp_dead_letter_is_the_failures`: The dead letter holds exactly the failed records: under `dead` one entry per failure, under the other policies none.
- `dp_no_record_twice`: With deduplication no record goes in twice: the records that went in have no repeat.
- `dp_loaded_came_through`: A loaded value came out of the stages from one of the records, and its load did not fail.
- `dp_dropped_not_loaded`: A record a stage drops is not loaded, and nothing is counted as failed for it.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-4/data-pipeline` |
| Python | `implementations/python/level-4/data-pipeline` |
| Go | `implementations/go/level-4/data-pipeline` |
| Rust | `implementations/rust/level-4/src/data_pipeline.rs` |
| lunna | `implementations/lunna/level-4/data_pipeline.lunna` |
| Reasoning pattern | `implementations/reasoning/level-4/data-pipeline` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/data_pipeline_diff.py`, 800 cases.

## Faults found

12 rows in `BUGS.md`: 6 failed the spec as it stood, 4 were choices where the spec was silent, 2 were missing parts, 0 were wrong statements in the spec. Rows 288 to 296, 412 to 413, 498.

## Spec

`specs/level-4/data-pipeline/SPEC.md`, `specs/level-4/data-pipeline/SCENARIOS.md`
