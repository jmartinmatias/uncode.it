# Go Implementation Plan

*Building uncode.it primitives in idiomatic Go*

## Philosophy

Go is systems-first, not functional-first. The factory approach means:
- Respect Go idioms: interfaces, error returns, struct methods
- No forced lambdas — leverage Go's compositional design
- Explicit > implicit (Go's way)
- Type safety via interfaces, not generics (pre-Go 1.18)
- Concurrency-first where applicable

## Language Constraints & Strengths

**Constraints:**
- No built-in generics (pre-1.18) or limited generics (post-1.18)
- Callbacks are verbose (no first-class functions as naturally as JS/Python)
- Pattern matching requires switch/type assertions
- Functional composition less natural

**Strengths:**
- Lightweight goroutines → concurrency primitives cheap
- Interface-based design → composable
- Explicit error handling → result type aligns perfectly
- Fast compilation and execution

## Go Builder Strategy

**Approach:** Build for Go 1.20+ to leverage generics. This enables:
- `Option[T]` and `Result[T, E]` as proper generic types
- Composable functional patterns with type safety
- Modern Go idioms

**Interface-based composition:**
```go
// Instead of curried functions, use interfaces
type Transform interface {
  Apply(ctx context.Context, input interface{}) (interface{}, error)
}

// Compose via method chaining
pipeline := NewPipe(
  ValidatorTransform{...},
  MapperTransform{...},
  FilterTransform{...},
)
```

## Implementation Phases

### Phase 1 (Level 0): Axioms
- identity, constant, compose, apply, partial
- flip, tap, memoize, curry, noop
- not, and, or
- equals, compare, clone, is_type
- pair, nothing

**Go peculiarity:** Composition achieved via function returns and interface satisfaction, not partial application

### Phase 2 (Level 1): Control Flow
- if_then, pipe, guard, select
- loop, retry, timeout
- filter, map, reduce
- merge, split, tap
- fallback, race, join
- memo, debounce, throttle, defer
- try_catch

**Go strength:** Goroutines for retry/timeout/race via channels

### Phase 3+ (Level 2+): Data & Patterns
- option, result, list, iterator
- validator, transformer, matcher
- fetcher, stream, emitter
- circuit-breaker, scheduler, pool
- lens, batch

## Builder Prompt Template

```
You are building the `{primitive}` primitive for uncode.it in idiomatic Go.

READ ONLY:
1. specs/level-{X}/{primitive}/SPEC.md

CONSTRAINTS:
- Go 1.20+ with generics
- Respect Go conventions: CamelCase, error returns, interfaces
- No forced functional style — leverage interfaces and composition
- Explicit error handling (no exceptions, no panics)
- Concurrency safe (goroutine ready)
- No external dependencies beyond stdlib

ARCHITECTURE:
- Single-responsibility interfaces where applicable
- Method receivers for related operations
- Channel-based primitives for async/concurrency
- Clear error types (wrap with fmt.Errorf)

TESTING:
- Use stdlib testing package
- Table-driven tests for scenarios
- Concurrency tests with sync.WaitGroup
- No external test libraries
```

## Language-Specific Notes

### Type System
- Use generics `[T any]` for type parameters (Go 1.18+)
- Interface{} only where necessary (rare)
- Error as first return value is idiomatic

### Concurrency
- Goroutines for parallelism (loop, retry, race, timeout)
- Channels for synchronization
- context.Context for cancellation

### Testing
- `func TestName(t *testing.T)` pattern
- Subtest loops: `t.Run(name, func(t *testing.T) { ... })`
- No assertions library — use if/t.Fatal()

### Composition
```go
// Functional composition via interfaces
type Transformer interface {
  Transform(input interface{}) (interface{}, error)
}

// Chaining
func Pipe(transforms ...Transformer) Transformer {
  return &pipeTransform{transforms}
}

// Type-specific variants with generics
func PipeTyped[T any](transforms ...Func[T, T]) Func[T, T] {
  return func(x T) T {
    result := x
    for _, t := range transforms {
      result = t(result)
    }
    return result
  }
}
```

## Timeline

- **Week 1:** Level 0 (19 primitives) — foundation
- **Week 2:** Level 1 (21 primitives) — control flow
- **Week 3+:** Level 2+ — data & patterns

Parallel with TS/Python builds.

## Success Criteria

1. All specs correctly implemented in Go
2. All holdout scenarios pass
3. Idiomatic Go (use `gofmt`, `go vet`, `golangci-lint`)
4. Composable — primitives chain naturally
5. Performance comparable to hand-written Go
6. No runtime panics (fail via error returns)
7. Concurrency-safe by default
