# CONSTRAINTS: Level 0 (shared, language-agnostic)

All Level 0 amino acids share these constraints:

## Performance
- O(1) overhead beyond the wrapped operation
- No unnecessary object/allocation creation
- No hidden allocations

## Security
- No eval or dynamic code execution
- No prototype pollution / injection vectors
- Input never mutated

## Style
- Pure functions only, no classes
- Single module/file per primitive
- Documented public API (docstrings/JSDoc/rustdoc as appropriate)
- Zero external dependencies
- Async variants as separate named exports (not overloads)
- Idiomatic to the target language (don't write Python like TypeScript)

## Composability
- All return functions (curried/partial) for pipe compatibility
- Generic/parameterized types where the language supports it
- No side effects
- No implicit state
- Interface surface: minimal inputs, specific outputs

## Testing
- Each primitive includes tests
- Tests cover: happy path, edge cases, type correctness
- Tests must be runnable with the language's standard test framework
- Scenarios (holdout) are separate from internal tests

## Per-Language Notes
When implementing, follow:
- **TypeScript**: strict mode, no `any`, use generics
- **Python**: type hints, `typing` module, `pytest`
- **Rust**: traits, generics, `#[cfg(test)]`
- **Go**: interfaces, generics (1.18+), `testing` package
