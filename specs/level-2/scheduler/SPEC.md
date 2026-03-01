# scheduler — Task Scheduling

## Core Operations

#### `schedule(task, delayMs) → promise<result>`
Run task after delay.
```
schedule(() => console.log('fired'), 5000) → runs after 5s
```

#### `scheduleRepeating(task, intervalMs) → unsubscribe`
Run task repeatedly.
```
scheduleRepeating(() => tick(), 1000) → runs every 1s, returns unsubscribe()
```

#### `delay(ms) → promise`
Pure delay.
```
await delay(1000)
```

## Holdout Scenarios
1. One-time schedule
2. Repeating schedule
3. Early cancellation
4. Accurate timing
5. Error handling
