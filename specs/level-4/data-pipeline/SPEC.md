# SPEC: data-pipeline

## Purpose
End-to-end data processing system: extract from sources, transform, load to destinations. The "ETL engine" organ — orchestrates multiple pipelines with monitoring and error recovery.

## Composed From (Level 3)
- `pipeline` — individual processing stages
- `queue` — buffering between stages
- `worker` — parallel stage execution
- `monitor` — health and throughput tracking
- `cache` — deduplication and lookup tables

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
- Replay: reprocess records from a time range (requires source support)
- Composable: data pipelines can feed into other data pipelines
