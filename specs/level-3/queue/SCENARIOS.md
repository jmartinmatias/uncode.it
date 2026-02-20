# SCENARIOS: queue
# ⚠️ HOLDOUT

## S1: Push and consume
- const q = queue(); let received; q.consume(msg => received = msg); q.push("hello"); await delay(10); received → "hello"

## S2: FIFO order
- const q = queue(); let items = []; q.consume(msg => items.push(msg)); q.push("a"); q.push("b"); q.push("c"); await q.drain(); items → ["a", "b", "c"]

## S3: Retry on failure
- let attempts = 0; const q = queue({ maxRetries: 3, retryDelayMs: 50 }); q.consume(msg => { attempts++; if (attempts < 3) throw "fail" }); q.push("test"); await delay(200); attempts → 3

## S4: Dead letter after max retries
- const q = queue({ maxRetries: 2, retryDelayMs: 10 }); q.consume(msg => { throw "always fails" }); q.push("bad"); await delay(100); q.deadLetter() → ["bad"]

## S5: Size
- const q = queue(); q.push("a"); q.push("b"); q.size() → 2

## S6: Pause/resume
- const q = queue(); let items = []; q.consume(msg => items.push(msg)); q.pause(); q.push("a"); await delay(50); items → []; q.resume(); await delay(50); items → ["a"]

## S7: Multiple consumers round-robin
- const q = queue(); let a = [], b = []; q.consume(msg => a.push(msg)); q.consume(msg => b.push(msg)); q.push(1); q.push(2); q.push(3); q.push(4); await q.drain(); a.length + b.length → 4

## S8: Peek without consuming
- const q = queue(); q.push("test"); q.peek() → "test"; q.size() → 1

## S9: Clear
- const q = queue(); q.push("a"); q.push("b"); q.clear(); q.size() → 0

## S10: Drain resolves when empty
- const q = queue(); q.consume(async msg => delay(50)); q.push("a"); q.push("b"); await q.drain(); q.size() → 0

## S11: Events
- let events = []; const q = queue(); q.on("push", () => events.push("push")); q.on("consume", () => events.push("consume")); q.consume(msg => {}); q.push("test"); await delay(10); events → ["push", "consume"]

## S12: pushBatch
- const q = queue(); let items = []; q.consume(msg => items.push(msg)); q.pushBatch(["a", "b", "c"]); await q.drain(); items → ["a", "b", "c"]
