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
