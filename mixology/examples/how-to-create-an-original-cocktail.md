# How to Create an Original Cocktail

> Solved with `pipe(base, flavor-profile, ratio, modifier, taste, iterate, garnish, name)`

A bar program needs a signature cocktail that expresses its identity — something original, repeatable, and worth putting on a permanent menu.

---

## Step 1: base — Choose your anchor spirit

Every original cocktail begins with a base decision: what spirit will define the drink's character and determine everything that follows. The base is not just an ingredient — it is a commitment. It sets the proof window, the flavor vocabulary, and the structural weight class.

```
base(mezcal_espadin_46pct)
→ { character: [smoke, agave, mineral, citrus_peel], proof: 46, weight: medium }
```

---

## Step 2: flavor-profile — Define the target before building

Specify what the finished drink should feel like before selecting any supporting ingredients. A flavor profile is a constraint, not a description — it narrows the solution space so every subsequent decision has a clear test.

```
flavor-profile({
  primary: smoke_and_stone_fruit,
  secondary: floral_bitterness,
  finish: dry_and_long,
  avoid: [tropical, overly_sweet, creamy]
})
```

---

## Step 3: ratio — Start with a known structure

Don't build from scratch. Start with a proven structural ratio and adapt it. The sour template (2:¾:¾) handles spirit-forward drinks with acid balance. The equal-weight template handles bitter-aperitivo builds. Pick the closest fit and modify from there.

```
ratio(sour_template, spirit:modifier:sweet:sour, 2oz : 0.5oz : 0.5oz : 0.75oz)
→ starting scaffold: mezcal 2oz, modifier TBD, sweet TBD, acid 0.75oz
```

---

## Step 4: modifier — Select the supporting layer

The modifier is where the original character of the drink lives. The base is a category; the modifier is a point of view. It should reinforce the flavor profile without doubling the base — it adds a dimension the base alone cannot provide.

```
modifier(aperol, 0.5oz)
→ { adds: [bitter_orange, rhubarb, florals], bridges: [mezcal_smoke → citrus_finish] }
```

---

## Step 5: taste — Test the working draft

Build and taste the draft before finalizing anything. The flavor profile you specified in Step 2 is the acceptance test. Does the smoke come through? Does the Aperol integrate or fight? Is the finish what you intended?

```
taste(draft_v1: mezcal + aperol + honey_syrup + grapefruit_juice)
→ { smoke: present, bitter: low, sweet: high, finish: short, verdict: needs_iteration }
```

---

## Step 6: iterate — Adjust and rebuild until the profile is met

Iteration is not failure — it is method. Change one variable per pass. Reduce the honey. Try lime instead of grapefruit. Add a half-dash of orange bitters. Each change is a hypothesis; each taste is a test result.

```
iterate([
  swap(honey_syrup → agave_syrup, 0.5oz),
  swap(grapefruit_juice → lime_juice, 0.75oz),
  add(orange_bitters, 1_dash)
])
→ draft_v3: { smoke: forward, bitter: resolved, finish: dry_and_long, verdict: profile_met }
```

---

## Step 7: garnish — Choose a garnish that serves the drink

A garnish is not decoration. It is the first aromatic the guest encounters — it sets expectation and primes the palate. The garnish should either amplify the drink's primary character or signal its mood.

```
garnish(grapefruit_peel, expressed_and_discarded)
→ { delivers: citrus_oil_aroma, primes: [bright, bitter, smoky], method: express_twist_discard }
```

---

## Step 8: name — Name the drink last

The name should come from what the drink actually is, not from what you hoped it would be. Taste the final version. What does it evoke? Where does it live? The right name is usually already in the ingredients, the technique, or the feeling.

```
name(cocktail_v3)
→ "Stone Signal"
  { rationale: stone_fruit_from_agave + smoke_signal_of_mezcal, two_words, easy_to_order }
```

---

An original cocktail is not a new arrangement of random ingredients — it is the application of structure to intention. The flavor profile is the spec. The ratio is the scaffold. The modifier is the editorial voice. If the drink cannot be described by its structure, it cannot be replicated by the next bartender. If it cannot be replicated, it does not belong on a permanent menu.
