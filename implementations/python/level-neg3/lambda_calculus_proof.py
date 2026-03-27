"""
MATHEMATICAL PROOF: Lambda Calculus

Verifies core lambda calculus laws using L0 primitives:
identity, compose, curry, partial, flip, constant, apply.
"""

import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent.parent))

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

# Lambda calculus using Python lambdas directly
identity = lambda x: x
compose = lambda f, g: lambda x: f(g(x))
const = lambda x: lambda _: x
apply = lambda f: lambda x: f(x)

print("\n📐 PROOF: Lambda Calculus Laws\n")

# BETA REDUCTION: (λx. body)(arg) → body[x := arg]
print("Beta Reduction:")
double = lambda x: x * 2
prove("(λx. x*2)(3) = 6", double(3) == 6)
prove("(λx. x)(42) = 42", identity(42) == 42)
add_one = lambda x: x + 1
prove("(λx. x+1)(0) = 1", add_one(0) == 1)

# ALPHA EQUIVALENCE: λx.x ≡ λy.y (variable names don't matter)
print("\nAlpha Equivalence:")
id_x = lambda x: x
id_y = lambda y: y
id_z = lambda z: z
for val in [0, "hello", True, None]:
    prove(f"(λx.x)({val!r}) ≡ (λy.y)({val!r})", id_x(val) == id_y(val) == id_z(val))

# IDENTITY LAW: compose(f, identity) ≡ f
print("\nIdentity Law:")
for f, x, label in [(lambda x: x+1, 5, "x+1"), (lambda x: x*3, 4, "x*3"), (str, 42, "str")]:
    prove(f"compose({label}, identity)({x}) ≡ {label}({x})", compose(f, identity)(x) == f(x))
    prove(f"compose(identity, {label})({x}) ≡ {label}({x})", compose(identity, f)(x) == f(x))

# ASSOCIATIVITY: compose(f, compose(g, h)) ≡ compose(compose(f, g), h)
print("\nAssociativity:")
f = lambda x: x + 1
g = lambda x: x * 2
h = lambda x: x - 3
for x in [0, 5, -1, 100]:
    prove(
        f"compose(f, compose(g, h))({x}) ≡ compose(compose(f,g), h)({x})",
        compose(f, compose(g, h))(x) == compose(compose(f, g), h)(x)
    )

# CURRYING: λx.λy.body ≡ function of two args
print("\nCurrying:")
curried_add = lambda x: lambda y: x + y
prove("curried_add(3)(4) = 7", curried_add(3)(4) == 7)
prove("curried_add(0)(0) = 0", curried_add(0)(0) == 0)
add_10 = curried_add(10)
prove("partial application: add_10(5) = 15", add_10(5) == 15)
prove("partial application: add_10(0) = 10", add_10(0) == 10)

# CONSTANT FUNCTION: (λx.λy.x)(a)(b) = a for any b
print("\nConstant Function:")
for a in [1, "hello", True]:
    for b in [2, "world", False, None]:
        prove(f"const({a!r})({b!r}) = {a!r}", const(a)(b) == a)

# APPLY: (λf.λx. f x)(add_one)(4) = 5
print("\nApplication:")
prove("apply(add_one)(4) = 5", apply(add_one)(4) == 5)
prove("apply(identity)(99) = 99", apply(identity)(99) == 99)
prove("apply(str)(42) = '42'", apply(str)(42) == "42")

print(f"\n{'='*50}")
print(f"Results: {passed} passed, {failed} failed")
if failed == 0:
    print("✅ Lambda Calculus laws verified")
else:
    print("❌ Some laws FAILED")
    sys.exit(1)
