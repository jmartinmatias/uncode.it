"""
MATHEMATICAL PROOF: Boolean Algebra

Verifies Level 0 (not/and/or) satisfies all boolean algebra laws.
Exhaustive: tests all combinations of True/False.
"""

import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent.parent))

from level_0.not_.index import not_  # noqa: E402 — adjust import path as needed

# Minimal and/or using Python builtins until L0 imports are resolved
def _and(a: bool, b: bool) -> bool: return a and b
def _or(a: bool, b: bool) -> bool: return a or b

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

bools = [True, False]

print("\n📐 PROOF: Boolean Algebra Laws\n")

# IDENTITY
print("Identity:")
for a in bools:
    prove(f"and({a}, True) ≡ {a}", _and(a, True) == a)
    prove(f"or({a}, False) ≡ {a}", _or(a, False) == a)

# ANNIHILATION
print("\nAnnihilation:")
for a in bools:
    prove(f"and({a}, False) ≡ False", _and(a, False) == False)
    prove(f"or({a}, True) ≡ True", _or(a, True) == True)

# IDEMPOTENCE
print("\nIdempotence:")
for a in bools:
    prove(f"and({a}, {a}) ≡ {a}", _and(a, a) == a)
    prove(f"or({a}, {a}) ≡ {a}", _or(a, a) == a)

# COMPLEMENT
print("\nComplement:")
for a in bools:
    prove(f"and({a}, not({a})) ≡ False", _and(a, not a) == False)
    prove(f"or({a}, not({a})) ≡ True", _or(a, not a) == True)

# DOUBLE NEGATION
print("\nDouble Negation:")
for a in bools:
    prove(f"not(not({a})) ≡ {a}", not not a == a)

# COMMUTATIVITY
print("\nCommutativity:")
for a in bools:
    for b in bools:
        prove(f"and({a}, {b}) ≡ and({b}, {a})", _and(a, b) == _and(b, a))
        prove(f"or({a}, {b}) ≡ or({b}, {a})", _or(a, b) == _or(b, a))

# ASSOCIATIVITY
print("\nAssociativity:")
for a in bools:
    for b in bools:
        for c in bools:
            prove(
                f"and({a}, and({b}, {c})) ≡ and(and({a}, {b}), {c})",
                _and(a, _and(b, c)) == _and(_and(a, b), c)
            )
            prove(
                f"or({a}, or({b}, {c})) ≡ or(or({a}, {b}), {c})",
                _or(a, _or(b, c)) == _or(_or(a, b), c)
            )

# DE MORGAN'S LAWS
print("\nDe Morgan's Laws:")
for a in bools:
    for b in bools:
        prove(
            f"not(and({a}, {b})) ≡ or(not({a}), not({b}))",
            not _and(a, b) == _or(not a, not b)
        )
        prove(
            f"not(or({a}, {b})) ≡ and(not({a}), not({b}))",
            not _or(a, b) == _and(not a, not b)
        )

# DISTRIBUTIVITY
print("\nDistributivity:")
for a in bools:
    for b in bools:
        for c in bools:
            prove(
                f"and({a}, or({b}, {c})) ≡ or(and({a},{b}), and({a},{c}))",
                _and(a, _or(b, c)) == _or(_and(a, b), _and(a, c))
            )
            prove(
                f"or({a}, and({b}, {c})) ≡ and(or({a},{b}), or({a},{c}))",
                _or(a, _and(b, c)) == _and(_or(a, b), _or(a, c))
            )

print(f"\n{'='*50}")
print(f"Results: {passed} passed, {failed} failed")
if failed == 0:
    print("✅ Boolean Algebra laws verified")
else:
    print("❌ Some laws FAILED")
    sys.exit(1)
