# CONSTRAINTS: if-then

## Performance
- Zero overhead beyond the predicate and branch execution
- No object creation beyond the returned closure
- O(1) time, O(1) space

## Security
- No eval, no dynamic code execution
- Input must not be modified (pure function guarantee)

## Style
- TypeScript strict mode
- Pure functions only, no classes
- Single file export
- JSDoc on exported functions
- No dependencies

## Composability
- Must return a function (not a value) for pipe compatibility
- Generic type parameters must propagate correctly
- Sync and async variants as separate named exports
