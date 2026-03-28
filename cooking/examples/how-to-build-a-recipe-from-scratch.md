# How to Build a Recipe from Scratch

> Solved with `pipe(ingredient, ratio, technique, balance, salt, acid, heat, rest, taste)`

You have a market haul of late-summer produce — corn, tomatoes, basil, stone fruit — and no dish in mind yet.

---

## Step 1: ingredient — Inventory what you actually have

Before ratios or technique, read the ingredients on their own terms. What is their dominant flavor character? What is their texture? What cooking state are they in — raw, ripe, overripe? Let the ingredients propose what they want to become.

```
ingredient([corn, heirloom_tomatoes, basil, peaches, burrata])
→ {
    corn: { character: "sweet, starchy", state: "just-picked, milky" },
    tomatoes: { character: "acid, umami", state: "peak-ripe" },
    basil: { character: "aromatic, volatile", state: "fresh" },
    peaches: { character: "sweet, tart", state: "just-ripe" },
    burrata: { character: "fat, creamy, mild", state: "fresh" }
  }
```

---

## Step 2: ratio — Sketch the structural proportions

A dish needs a center of gravity. Decide what is primary (most volume), what is secondary (accent), and what is finishing (small quantities, high impact). This is not a recipe yet — it is a proportion sketch.

```
ratio(
  primary: [corn, tomatoes],    // ~70% of plate
  secondary: [peaches, burrata], // ~25% of plate
  finishing: [basil]             // ~5%, high aromatic load
)
→ structure_sketch
```

---

## Step 3: technique — Choose the transformation for each component

Each ingredient needs a technique that reveals rather than obscures its character. Corn at peak sweetness benefits from char — high dry heat caramelizes its sugars. Tomatoes want no heat at all — raw acid is their strength. Burrata is destroyed by heat; it finishes cold.

```
technique({
  corn: char(cast_iron, dry_heat),       // caramelization of natural sugars
  tomatoes: macerate(salt + time),       // draw out juice, concentrate flavor
  peaches: halve_and_sear(brief),        // add depth without losing brightness
  burrata: none,                          // preserve raw character
  basil: tear_by_hand                    // not cut; cutting bruises and blackens
})
→ transformed_components
```

---

## Step 4: heat — Sequence the cooking

Timing is the hidden architecture of a dish. Char the corn first — it takes longest and should rest. Sear the peaches next. Macerate the tomatoes last so they retain texture. Burrata and basil never touch heat.

```
heat(
  sequence: [corn(char, 8min), peaches(sear, 3min), tomatoes(macerate, 15min)],
  burrata: defer_to_plate,
  basil: defer_to_plate
)
→ cooked_components + macerated_tomatoes
```

---

## Step 5: balance — Check the tension map

Before plating, map the flavors against each other. Sweet (corn, peach) must be countered by acid (tomato, possible lemon). Fat (burrata) must be cut by something. Aromatic (basil) must not be buried. If everything reads sweet, the dish is flat.

```
balance(
  sweet: [corn, peach],
  acid: [tomatoes, pending],
  fat: [burrata],
  aromatic: [basil],
  tension_check: { sweet_vs_acid: "needs more acid" }
)
→ balance_gap: { acid: "insufficient" }
```

---

## Step 6: acid — Close the balance gap

The balance check flagged insufficient acid. A squeeze of lemon over the charred corn and a few drops of good red wine vinegar into the tomato macerating liquid close the gap. Acid is not an afterthought — it is structural.

```
acid(
  corn: lemon_juice(5ml),
  tomato_liquid: red_wine_vinegar(3ml)
)
→ components_with_acid_corrected
```

---

## Step 7: salt — Season each component individually

Season each component before assembly, not after. Salt applied to the finished plate sits on top; salt applied to each component integrates.

```
salt([corn, tomatoes, peaches], flaky_sea_salt, timing: before_plating)
→ individually_seasoned_components
```

---

## Step 8: rest — Let the flavors marry

After cooking and seasoning, let the components rest together for five minutes before plating. This is not idle time — it is integration time. The tomato juices will pool and become a dressing. The corn's residual heat will warm the peaches slightly.

```
rest(assembled_components, duration: 5min)
→ integrated_flavor_system
```

---

## Step 9: taste — Final read before the plate leaves the kitchen

Taste the full assembled dish — not a single component, but a forkful of everything together. Adjust if anything stands out as isolated.

```
taste(integrated_flavor_system)
→ Ok("charred corn and summer tomato salad, service-ready")
```

---

Building a recipe from scratch is not invention — it is listening. The ingredients already carry their flavor, their texture, their preferred state. Your job is to compose the ratios, choose the techniques, and close the balance gaps. The dish exists in the ingredients before you touch them; cooking is the process of letting it emerge.
