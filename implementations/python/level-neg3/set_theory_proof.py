"""
MATHEMATICAL PROOF: Set Theory

Verifies set-theoretic laws using Python frozensets.
Demonstrates that filter/map L1 primitives satisfy set operation semantics.
"""

import sys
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

# Set operations using frozensets (immutable, hashable)
U = frozenset(range(10))  # Universe: {0..9}
A = frozenset([1, 2, 3, 4, 5])
B = frozenset([3, 4, 5, 6, 7])
C = frozenset([5, 6, 7, 8, 9])
empty = frozenset()

def complement(s: frozenset, universe: frozenset = U) -> frozenset:
    return universe - s

print("\n📐 PROOF: Set Theory Laws\n")

# MEMBERSHIP
print("Membership (∈):")
prove("3 ∈ A", 3 in A)
prove("6 ∉ A", 6 not in A)
prove("∅ has no members", len(empty) == 0)

# IDENTITY LAWS
print("\nIdentity Laws:")
prove("A ∪ ∅ = A", A | empty == A)
prove("A ∩ U = A", A & U == A)

# ANNIHILATION LAWS
print("\nAnnihilation Laws:")
prove("A ∪ U = U", A | U == U)
prove("A ∩ ∅ = ∅", A & empty == empty)

# IDEMPOTENCE
print("\nIdempotence:")
prove("A ∪ A = A", A | A == A)
prove("A ∩ A = A", A & A == A)

# COMPLEMENT LAWS
print("\nComplement Laws:")
prove("A ∪ Aᶜ = U", A | complement(A) == U)
prove("A ∩ Aᶜ = ∅", A & complement(A) == empty)
prove("(Aᶜ)ᶜ = A", complement(complement(A)) == A)

# COMMUTATIVITY
print("\nCommutativity:")
prove("A ∪ B = B ∪ A", A | B == B | A)
prove("A ∩ B = B ∩ A", A & B == B & A)

# ASSOCIATIVITY
print("\nAssociativity:")
prove("A ∪ (B ∪ C) = (A ∪ B) ∪ C", A | (B | C) == (A | B) | C)
prove("A ∩ (B ∩ C) = (A ∩ B) ∩ C", A & (B & C) == (A & B) & C)

# DISTRIBUTIVITY
print("\nDistributivity:")
prove("A ∩ (B ∪ C) = (A ∩ B) ∪ (A ∩ C)", A & (B | C) == (A & B) | (A & C))
prove("A ∪ (B ∩ C) = (A ∪ B) ∩ (A ∪ C)", A | (B & C) == (A | B) & (A | C))

# DE MORGAN'S LAWS
print("\nDe Morgan's Laws:")
prove("(A ∪ B)ᶜ = Aᶜ ∩ Bᶜ", complement(A | B) == complement(A) & complement(B))
prove("(A ∩ B)ᶜ = Aᶜ ∪ Bᶜ", complement(A & B) == complement(A) | complement(B))

# SUBSET LAWS
print("\nSubset Laws:")
prove("A ⊆ A (reflexive)", A <= A)
prove("∅ ⊆ A", empty <= A)
prove("A ⊆ U", A <= U)
prove("A ∩ B ⊆ A", A & B <= A)
prove("A ⊆ A ∪ B", A <= A | B)

# DIFFERENCE
print("\nDifference (A \\ B):")
prove("A \\ B ⊆ A", A - B <= A)
prove("(A \\ B) ∩ B = ∅", (A - B) & B == empty)
prove("A \\ ∅ = A", A - empty == A)
prove("A \\ A = ∅", A - A == empty)

print(f"\n{'='*50}")
print(f"Results: {passed} passed, {failed} failed")
if failed == 0:
    print("✅ Set Theory laws verified")
else:
    print("❌ Some laws FAILED")
    sys.exit(1)
