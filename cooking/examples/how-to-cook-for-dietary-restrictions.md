# How to Cook for Dietary Restrictions

> Solved with `pipe(substitute, texture, fat, acid, flavor, balance, technique)`

A guest has dairy and gluten restrictions; the planned dish is cacio e pepe — a pasta whose identity is built entirely on gluten and dairy.

---

## Step 1: flavor — Map what you are actually protecting

Before substituting anything, identify what makes the dish itself. Cacio e pepe is not pasta and cheese — it is: (1) the starchy, silky emulsion the pasta water creates; (2) the sharp, funky depth of aged pecorino; (3) the heat and perfume of cracked black pepper. These are the flavor targets. Everything else is negotiable.

```
flavor(cacio_e_pepe)
→ {
    core: ["starchy_emulsion", "sharp_aged_umami", "pepper_heat"],
    carrier: ["wheat_pasta", "pecorino_romano", "pasta_water"],
    targets: ["starchy_emulsion", "sharp_aged_umami", "pepper_heat"]
  }
```

---

## Step 2: substitute — Find structural replacements for each restricted element

Replace each restricted element with the closest structural analog — not the closest ingredient.

- Wheat pasta → gluten-free rice pasta (similar starch release, weaker structure)
- Pecorino Romano → nutritional yeast + cashew cream (fermented umami + fat carrier)

```
substitute({
  wheat_pasta: rice_pasta,                      // structural analog: starch release
  pecorino_romano: nutritional_yeast + cashew_cream  // structural analog: umami + fat
})
→ restricted_safe_components
```

---

## Step 3: texture — Compensate for what the substitution loses

Gluten-free pasta is more fragile and releases starch differently. It will go from al dente to mushy faster than wheat pasta. Cook it 90 seconds less than the package instructs and pull it while it still has resistance — it will continue cooking in the sauce.

```
texture(
  rice_pasta,
  target: al_dente,
  adjustment: undercook_by(90_seconds),
  rationale: "carries_forward_cooking_in_sauce"
)
→ pasta_with_managed_texture
```

---

## Step 4: fat — Rebuild the emulsion carrier

Pecorino's fat is what allows the sauce to emulsify. Cashew cream provides a similar fat structure but is less stable under heat. Use it off the heat — add it to the pan only after removing from the flame, exactly as you would a butter mount.

```
fat(
  source: cashew_cream,
  application: off_heat_mount,
  rationale: "emulsion_stability_requires_no_direct_heat"
)
→ emulsion_base_established
```

---

## Step 5: technique — Recreate the starchy emulsion

The signature texture of cacio e pepe comes from the pasta water — starch suspended in hot water acts as an emulsifier. Reserve a full cup of pasta cooking water and add it to the pan aggressively before adding the cashew cream. The starch does the structural work that gluten would have done.

```
technique(
  pasta_water: reserve(250ml),
  method: deglaze_pan(pasta_water) → reduce(50%) → add(pasta) → mount(cashew_cream),
  result: starchy_emulsion_sauce
)
→ sauce_with_restored_emulsion_structure
```

---

## Step 6: acid — Add what was lost with the cheese

Aged pecorino carries significant acid. Nutritional yeast does not. Without acid, the dish reads as flat and heavy. A few drops of lemon juice added with the cashew cream restore the sharp brightness that the cheese would have provided.

```
acid(
  source: lemon_juice,
  amount: 8ml,
  timing: with_fat_mount,
  rationale: "replaces_lactic_acid_from_pecorino"
)
→ sauce_with_acid_restored
```

---

## Step 7: balance — Verify the flavor targets are met

Run the dish against the original flavor targets defined in Step 1. The emulsion should be present (starchy pasta water + cashew fat). The sharp umami should be present (nutritional yeast + lemon acid). The pepper heat should be present — it was never restricted.

```
balance(
  check_against: ["starchy_emulsion", "sharp_aged_umami", "pepper_heat"],
  results: {
    starchy_emulsion: "Ok — pasta water + cashew cream",
    sharp_aged_umami: "Ok — nutritional yeast + acid",
    pepper_heat: "Ok — pepper was never restricted"
  }
)
→ Ok("dairy-free, gluten-free cacio e pepe, flavor targets met")
```

---

Dietary restrictions are not dish-killers — they are structure problems. The question is never "can I make this dish without X?" but rather "what structural role does X play, and what can perform the same role?" When you answer that question for each restricted element separately, the dish survives. It will not be identical to the original — but it will be honest about what it is.
