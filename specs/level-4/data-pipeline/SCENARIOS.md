# SCENARIOS: data-pipeline
# ⚠️ HOLDOUT

## S1: Simple extract-transform-load
- const dp = dataPipeline({ sources: { csv: { type: "array", data: [1, 2, 3] } }, stages: [{ name: "double", fn: x => x * 2 }], destinations: { out: { type: "array" } } }); dp.start(); await dp.drain(); destination "out" → [2, 4, 6]

## S2: Multi-stage
- stages: [{ name: "filter", fn: x => x > 1 ? x : null }, { name: "transform", fn: x => x * 10 }]; input [1, 2, 3] → output [20, 30]

## S3: Error policy — skip
- stages with one that throws on record 2; errorPolicy: "skip"; output contains records 1 and 3

## S4: Error policy — dead-letter
- errorPolicy: "dead-letter"; failed record 2 appears in dead-letter queue

## S5: Error policy — stop
- errorPolicy: "stop"; pipeline stops at record 2, records 3+ not processed

## S6: Status tracking
- dp.start(); process 100 records; dp.status().processed → 100; dp.status().failed → 0

## S7: Throughput monitoring
- let throughput; dp.on("throughput", t => throughput = t); // after processing, throughput reflects records/second

## S8: Deduplication
- Source emits record A twice; with dedup enabled, destination receives A once

## S9: Parallel workers
- stages: [{ name: "slow", fn: async x => { await delay(100); return x }, workers: 4 }]; 8 records processed in ~200ms not ~800ms

## S10: Stop gracefully
- dp.start(); dp.stop(); // finishes current records, doesn't start new ones

## S11: Multiple destinations
- destinations: { db: {...}, log: {...} }; each processed record sent to both

## S12: Pipeline events
- let events = []; dp.on("record:processed", () => events.push("p")); process 3 records; events.length → 3
