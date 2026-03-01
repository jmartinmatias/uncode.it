# Python Builder Template — Idiomatic Dark Factory

## Core Philosophy
**Don't translate TypeScript → Python. Build Python from the spec.**

The spec defines WHAT. Python idioms define HOW.

## Python-First Prompt Template

```
You are building the `{primitive}` primitive for uncode.it — idiomatic Python implementation.

READ ONLY:
1. specs/level-{X}/{primitive}/SPEC.md — your behavioral contract
DO NOT read TypeScript implementations, SCENARIOS.md, or other language versions.

Your mission: Build the most Pythonic version of this spec.

## Python Style Guide
- **Type hints**: Use `typing` module properly (`Callable`, `TypeVar`, `Protocol`, `Union`)
- **Functions**: Prefer built-ins (`all()`, `any()`, `map()`, `filter()`) over manual loops
- **Composition**: Use `functools` (`partial`, `reduce`, `wraps`) not raw lambdas
- **Collections**: List comprehensions, generator expressions when natural
- **Errors**: Raise exceptions with clear messages, don't return error objects
- **Documentation**: Proper docstrings with Args/Returns/Raises sections
- **Naming**: snake_case, avoid reserved words with trailing underscore
- **Testing**: pytest style with fixtures, parametrized tests, clear assertions

## Build Structure
1. **implementations/python/level-{X}/{primitive}/__init__.py**
   - Main implementation with proper docstrings
   - Type hints on all functions
   - Follow PEP 8 strictly
   
2. **implementations/python/level-{X}/{primitive}/test_{primitive}.py**
   - pytest-based tests  
   - Test the spec behavior, not implementation details
   - Use `@pytest.mark.parametrize` for data-driven tests
   - Clear test names: `test_should_do_something_when_condition`

## What Makes It Pythonic?
- Use Python's built-in functions when they fit
- Leverage the standard library (`itertools`, `functools`, `operator`)
- Write code that Python developers would naturally write
- If something feels forced or weird in Python, rethink the approach

## Verify & Ship
- Run: `pytest implementations/python/level-{X}/{primitive}/test_{primitive}.py -v`
- All tests must pass
- Code must feel natural to Python developers
- Then: commit "impl: Level {X} {primitive} (Python) ✅" and push

When done: openclaw system event --text "Done: {primitive} (Python) built and pushed" --mode now
```

## Examples of Pythonic vs Un-Pythonic

### ❌ Un-Pythonic (TypeScript port)
```python
def and_fn(pred1, pred2):
    return lambda x: pred1(x) and pred2(x)

def and_all(*predicates):
    def combined(x):
        for pred in predicates:
            if not pred(x):
                return False
        return True
    return combined
```

### ✅ Pythonic (native approach)
```python
from typing import Callable, TypeVar
from functools import reduce
from operator import and_

T = TypeVar('T')

def combine_predicates(*predicates: Callable[[T], bool]) -> Callable[[T], bool]:
    """Combine predicates using logical AND with short-circuit evaluation."""
    def combined_predicate(value: T) -> bool:
        return all(predicate(value) for predicate in predicates)
    return combined_predicate

# Or even simpler for some cases:
def all_match(value: T, *predicates: Callable[[T], bool]) -> bool:
    """Check if value matches all predicates."""
    return all(predicate(value) for predicate in predicates)
```

The key: **Python has `all()` and `any()` built-ins. Use them.**

## Testing Philosophy
```python
# ❌ Mimicking TypeScript tests
def test_and_fn_basic():
    fn = and_fn(lambda x: x > 0, lambda x: x < 10)
    assert fn(5) == True

# ✅ Pythonic testing
@pytest.mark.parametrize("value,expected", [
    (5, True),   # in range
    (-1, False), # below range  
    (15, False), # above range
])
def test_combined_predicates_range_check(value, expected):
    is_positive = lambda x: x > 0
    is_single_digit = lambda x: x < 10
    combined = combine_predicates(is_positive, is_single_digit)
    assert combined(value) == expected
```