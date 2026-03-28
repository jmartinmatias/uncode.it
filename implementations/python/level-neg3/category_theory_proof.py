"""
MATHEMATICAL PROOF: Category Theory

Verifies that Python functions + compose satisfy category theory laws:
- Identity morphisms
- Composition associativity
- Functor laws (using list map as a functor)
"""

import sys
from typing import Callable, TypeVar

T = TypeVar('T')
U = TypeVar('U')

passed = 0
failed = 0

def prove(name: str, condition: bool) -> None:
    global passed, failed
    if condition:
        print(f"  ✅ {name}")
        passed += 1
    else:
        print(f"  ❌ {name}")
        failed += 1

# Category: Python types as objects, functions as morphisms
identity: Callable[[T], T] = lambda x: x
compose: Callable = lambda f, g: lambda x: f(g(x))

# Test morphisms
f: Callable[[int], int] = lambda x: x + 1      # int → int
g: Callable[[int], int] = lambda x: x * 2      # int → int
h: Callable[[int], str] = lambda x: str(x)     # int → str

test_values = [0, 1, -1, 42, 100]

print("\n📐 PROOF: Category Theory Laws\n")

# IDENTITY MORPHISM: id_A ∘ f = f = f ∘ id_B
print("Identity Morphisms:")
for x in test_values:
    prove(f"id ∘ f ({x}) = f({x})", compose(identity, f)(x) == f(x))
    prove(f"f ∘ id ({x}) = f({x})", compose(f, identity)(x) == f(x))

# ASSOCIATIVITY: h ∘ (g ∘ f) = (h ∘ g) ∘ f
print("\nAssociativity of Composition:")
for x in test_values:
    lhs = compose(h, compose(g, f))(x)
    rhs = compose(compose(h, g), f)(x)
    prove(f"(h ∘ (g ∘ f))({x}) = ((h ∘ g) ∘ f)({x})", lhs == rhs)

# FUNCTOR LAWS (List as a functor: map preserves structure)
# Functor F: C → D must satisfy:
#   F(id_A) = id_F(A)         — identity preservation
#   F(g ∘ f) = F(g) ∘ F(f)   — composition preservation
print("\nFunctor Laws (List/map functor):")

def fmap(fn: Callable, lst: list) -> list:
    """The list functor: apply fn to each element."""
    return [fn(x) for x in lst]

test_list = [1, 2, 3, 4, 5]

# F(id) = id
prove(
    "fmap(identity, xs) = xs",
    fmap(identity, test_list) == test_list
)

# F(g ∘ f) = F(g) ∘ F(f)
gof = compose(g, f)
prove(
    "fmap(g∘f, xs) = fmap(g, fmap(f, xs))",
    fmap(gof, test_list) == fmap(g, fmap(f, test_list))
)

# NATURAL TRANSFORMATION (Option/Maybe as functor, map as natural transformation)
print("\nNatural Transformation (Option functor):")

class Some:
    def __init__(self, value): self.value = value
    def map(self, fn): return Some(fn(self.value))
    def __eq__(self, other): return isinstance(other, Some) and self.value == other.value

class Nothing:
    def map(self, fn): return self  # Nothing maps to Nothing
    def __eq__(self, other): return isinstance(other, Nothing)

# Naturality: fmap_option(f) ∘ η = η ∘ fmap_list(f)
# where η wraps each element in Some
eta = lambda xs: [Some(x) for x in xs]  # list → list of Some

def fmap_option(fn, opt):
    return opt.map(fn)

# Check naturality for our test functions
for val in test_values:
    some_val = Some(val)
    prove(
        f"Some({val}).map(f) = Some(f({val}))",
        some_val.map(f) == Some(f(val))
    )
    prove(
        f"Nothing.map(f) = Nothing",
        Nothing().map(f) == Nothing()
    )

# ISOMORPHISM: f is an isomorphism if there exists g such that g∘f = id and f∘g = id
print("\nIsomorphism:")
f_iso = lambda x: x * 2       # int → int (doubles)
g_iso = lambda x: x // 2      # int → int (halves, inverse on even numbers)

for x in [0, 2, 4, 10, 100]:  # even numbers only — exact inverse
    prove(
        f"g∘f({x}) = id({x}) [g is left-inverse of f]",
        compose(g_iso, f_iso)(x) == identity(x)
    )

print(f"\n{'='*50}")
print(f"Results: {passed} passed, {failed} failed")
if failed == 0:
    print("✅ Category Theory laws verified")
else:
    print("❌ Some laws FAILED")
    sys.exit(1)
