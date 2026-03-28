---
reviewed: 2026-03-28
---

# How to Adapt a Recipe

> Solved with `pipe(flavor-profile, substitute, substitute, season, ratio, result)`

You want to make classic French onion soup. The recipe calls for beef stock, Gruyère, and a long caramelized onion base. But: you only have chicken stock, you have cheddar instead of Gruyère, and one of your guests is vegetarian — meaning the beef stock issue isn't just a preference, it's a hard constraint for half the table.

Adapting a recipe isn't one substitution. It's a cascade. Change one thing and it shifts the profile, which shifts the balance, which may shift the ratios. The reasoning chain makes that cascade explicit.

---

## Step 1: flavor-profile — Understand the original before changing anything

Before substituting anything, profile the original dish. Substitution without understanding what you're replacing produces a dish that's technically "adapted" but doesn't hold together.

```
flavor-profile(
  ingredients: [beef_stock, caramelized_onions, dry_sherry, gruyere, baguette_crouton, butter, thyme],
  techniques: [long_caramelization(onions, 45min), reduce_with_sherry, bake_with_cheese_gratin]
)
→ {
    dominant: deep_umami (beef stock + Maillard from onions),
    supporting: sweetness (caramelized onion), sharpness + nuttiness (Gruyère melt),
    texture: silky_broth + chewy_crouton + pulled_cheese_gratin,
    acid: sherry (low, backs sweetness),
    fat: butter + cheese,
    verdict: umami-forward, rich, sweet-savory — Gruyère's melt behavior is structural (it pulls, browns, seals)
  }
```

The profile reveals two critical facts: (1) beef stock isn't just flavor, it's umami backbone — chicken stock alone will produce a noticeably lighter, less complex result. (2) Gruyère's role is partially structural — it melts into long pulls and forms a crust. Cheddar melts differently. Both substitutions require compensation, not just swapping.

---

## Step 2: substitute(beef stock → chicken stock)

```
substitute(
  missing: beef_stock,
  role: "umami backbone + gelatin body + deep Maillard depth",
  pantry: [chicken_stock, miso_paste, soy_sauce, tomato_paste],
  fallback_chain: [beef_stock → chicken_stock + umami_boost → vegetable_stock + umami_boost]
)
```

Chicken stock is lighter and has less gelatin — the soup will be thinner and less complex. Compensate:
- Reduce the chicken stock by 20% before using (concentrates flavor and increases body)
- Add 1 tsp white miso paste (umami depth without beef flavor)
- Add a small splash of soy sauce (umami + salt + color)

Note on the vegetarian constraint: chicken stock fails for vegetarians. If the dish must serve all guests, use vegetable stock + umami boost. However, vegetable stock has no gelatin — the body difference is significant. Add a small amount of agar or rely on a longer reduction.

```
substitute(beef_stock) → Ok(chicken_stock_reduced + miso + soy,
  note="reduces by 20% first; miso adds umami without beefiness; expect lighter body than original")
```

---

## Step 3: substitute(Gruyère → cheddar)

```
substitute(
  missing: gruyere,
  role: "nutty-savory flavor + melt behavior (long pulls + browning crust) + salt contribution",
  pantry: [cheddar],
  fallback_chain: [gruyere → aged_cheddar → younger_cheddar]
)
```

Cheddar melts differently than Gruyère — it breaks rather than pulling, and its sharpness can dominate the dish. Compensate:
- Use aged cheddar (12+ months) — better melt behavior and more complex flavor
- Use slightly less than the recipe calls for — cheddar's sharpness is more assertive than Gruyère's nuttiness
- Mix with a small amount of mozzarella if available — improves melt behavior

```
substitute(gruyere) → Ok(aged_cheddar_reduced_quantity,
  note="aged cheddar melts acceptably but is sharper — use 20% less; sharpness will forward")
```

---

## Step 4: season — The substitutions shift the balance; correct it

Each substitution changed the dish's flavor profile. The chicken stock + miso combination is now saltier than the original beef stock. The reduced Gruyère quantity means less fat and salt from the gratin layer. Taste and adjust.

```
season(
  dish: french_onion_soup_adapted,
  current_profile: "lighter umami, miso-forward, less body than original",
  target: "deep savory, sweet from onions, acid from sherry, rich from cheese gratin"
)
→ retry(
    taste: "miso/soy combination is slightly forward and salty relative to lighter stock",
    adjust: "reduce miso by 1/4 tsp; add a small splash of dry sherry to brighten and balance the umami",
    taste_again: "sherry brightens without overwhelming — balance achieved",
    verdict: balanced
  )
```

Season after the substitutions are in, not before — the substitutions change what needs correcting.

---

## Step 5: ratio — Chicken stock is less gelatinous; check the liquid ratio

Beef stock has natural gelatin from collagen-rich bones. Chicken stock has less. The dish may be too thin.

```
ratio(
  dish_type: broth_soup,
  original: beef_stock_gelatin_body,
  current: chicken_stock_reduced_20pct,
  check: is_body_adequate?
)
→ {
    finding: "chicken stock even when reduced lacks gelatin body of beef stock",
    adjustment: "reduce stock by 25% instead of 20% to compensate; OR add 1 sheet bloomed gelatin per 2 cups stock",
    note: "for vegetarian version, gelatin is not an option — rely on additional reduction only"
  }
```

The ratio check catches a structural issue that flavor substitution can't address: gelatin is about body, not taste.

---

## Step 6: result — Document the adapted recipe with full cascade

```
result(adapted_french_onion_soup)
→ Ok({
    verdict: "different but coherent — the umami backbone is rebuilt with miso+soy; body is compensated with deeper reduction; cheese gratin works with aged cheddar at reduced quantity",
    key_changes: [
      "chicken stock reduced 25% + 1 tsp white miso + splash soy sauce",
      "aged cheddar at 80% of original Gruyère quantity",
      "splash of dry sherry added at season step to balance miso-forward profile",
      "for vegetarian: use vegetable stock — accept lighter body or add 1 sheet gelatin per 2 cups"
    ],
    what_changed_in_the_dish: "lighter body, slightly sharper cheese finish, miso adds depth differently than beef — still a great soup, not a replica"
  })
```

---

## Key Insight

Substitution isn't one step — it cascades. Changing beef stock to chicken stock shifted the umami profile, which meant the miso compensation added salt, which meant the seasoning step needed to rebalance, which revealed the body issue that the ratio step caught.

The mistake is treating substitution as atomic: "swap X for Y and proceed." In reality, each substitution is a perturbation that propagates through the dish's flavor system. The reasoning chain — profile first, then substitute, then season, then check ratios — makes the cascade explicit and catches the downstream effects before they ruin the dish.

Adapt by understanding what you're changing, then reason through what that change breaks, then fix what's broken. In that order.
