# SPEC: data-pipeline

## Purpose
End-to-end data processing system: extract from sources, transform, load to destinations. The "ETL engine" organ: orchestrates multiple pipelines with monitoring and error recovery.

## Composed From (Level 3)
- `pipeline`: individual processing stages
- `queue`: buffering between stages
- `worker`: parallel stage execution
- `monitor`: health and throughput tracking
- `cache`: deduplication and lookup tables

## Interface (pseudocode)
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

## Behavior
- Sources produce records (polling, streaming, or batch)
- Each record flows through stages in order
- Stages can filter, transform, enrich, or validate records
- Failed records handled per errorPolicy: stop pipeline, skip record, or send to dead-letter
- Workers enable parallel processing within a stage
- Queues buffer between stages for backpressure management
- Monitor tracks throughput, latency, error rates per stage
- Deduplication: cache prevents processing same record twice
- Deduplication remembers every record that went in (25 Dec 2026; before, the last 10,000, in Go the last 100,000 and each for an hour, and nothing said so). For a pipeline that lives long and must not grow, `dedupSize` (Python `dedup_size`, Go `WithDedupSize`) keeps only the last n: a record seen longer ago is then processed again.
- What makes two records the same: TypeScript, the `dedupKey` given; Go, the record's ID; Python, the `dedup_key` given, else the record's repr, or its pickle when the repr only shows an address. A key function that fails is a failure of that record; in TypeScript, where a source may give its whole batch on every call, that record is then remembered by its text and told once.
- A source, a stage, a filter or a destination that throws, rejects or panics is an error of that part, told as `stage:error`, and never ends the program or leaves the run without an end. In Python each may be sync or async.
- A replay during a run is refused in TypeScript and Go. Python's replay is handed its records and may run beside a run.
- Replay: reprocess the records at positions `from` (included) to `to` (not included) of the source's output, counted from 0, whether or not deduplication has seen them; they are remembered as seen. (Decided 30 Nov 2026. The spec said "a time range", but a record carries no time and no source could be asked for one: TypeScript ignored both arguments, Python took a list, Go had no replay. Now TypeScript `replay(from, to)`, Go `Replay(ctx, from, to)`, and Python, whose pipeline is handed its records, `replay(records, start, end)`.)
- Composable: data pipelines can feed into other data pipelines

## Rules proved (29 Nov 2026)
Proved in Lean (`dp_*` in `proofs/lean/Uncode/Level4.lean`) on a model: a record is a number; a
stage adds a number, drops the record (a filter) or fails on it; the stages run in order and the
first that drops or fails ends the record there; a record that came through every stage is
loaded, and the load may fail. On a failure, `stop` ends the run, `skip` goes on, `dead-letter`
goes on and keeps the record. With deduplication a record counts as gone in when it enters,
whatever happens to it then, and one that already went in is skipped. Records are handled one at
a time; parallel workers, buffering, replay and metrics are outside the model. The code is tested
against these rules.
- **The stages run in order:** running one row of stages after another is running the two rows.
- **Every record is accounted for:** until the run stops, each one is processed, failed or skipped, exactly one of the three.
- **Stop is final:** under `stop` the first failure ends the run; nothing after it is looked at, so a run fails at most once.
- **Skip and dead-letter never stop:** every record is counted.
- **The dead letter holds exactly the failed records** under `dead-letter`, and nothing under the other policies.
- **No record goes in twice** with deduplication on.
- **A loaded value came out of the stages** from one of the records, and its load did not fail; a record a stage drops is not loaded and is not a failure.

### The code against the definition itself (29 Nov 2026)
`scripts/data_pipeline_diff.py` runs the definition, through Lean's interpreter
(`proofs/lean/diff/DataPipelineDiff.lean`), beside the data pipeline in Python, TypeScript and Go:
up to four stages that add, filter or fail, a load that fails on some values, up to fourteen
records with repeats, each policy, deduplication on or off. What was loaded and in what order, the
dead letter, and the processed, failed and skipped counts must agree (TypeScript keeps no skipped
count). In the test suite: 800 cases (919 failed records), all three agree; Go, which runs its
stages as goroutines, also on four more seeds. The check found one fault of the new Go code before
it was committed: under `stop`, duplicates after the failure were counted as skipped. Ten planted
faults were caught on 300 cases: in Python `stop` not stopping (50 disagreed), a failed load
counted as processed (71), no dead letter (48), deduplication off (61), the filter ignored (84),
the stages in reverse order (83); in TypeScript a filtered record passed on (49) and a failed load
counted (71); in Go `stop` not stopping (50) and no deduplication under `stop` (10).

### Fixed (29 Nov 2026, each shown by a test that fails on the old code)
- **Python: `stop` did not stop the run.**
- **All three: a failed load escaped the error policy.**
- **TypeScript: a filtered record went on to the next stage, and could be loaded.**
- **Go: with deduplication and two stages, nothing was loaded.**
- **Python: a filter that raised let the record through.**
- **Python and Go: a run that had ended still said it was running.**
- **TypeScript: a batch source with deduplication never ended, and held the event loop.**
- **Go: a stage could not filter (now `ErrDrop`); TypeScript: the dead letter could not be read (now `deadLetters()`).**
