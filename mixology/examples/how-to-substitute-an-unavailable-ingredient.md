# How to Substitute an Unavailable Ingredient

> Solved with `pipe(flavor-profile, substitute, ratio, taste, adjust, improvise)`

A key liqueur — Cointreau — runs out mid-service with 30 covers still to go and a Margarita on the menu that cannot be 86'd.

---

## Step 1: flavor-profile — Decompose what you've lost

Before reaching for anything, decompose the missing ingredient into its functional properties. You are not replacing a brand — you are replacing a flavor role. Cointreau's job in a Margarita is: dry orange sweetness, proof contribution (~40%), and aromatic lift. That is the spec you must match.

```
flavor-profile(cointreau)
→ { flavor: dry_orange_peel, sweetness: medium_dry, proof: 40pct, function: [sweetener, bridge, aromatic] }
```

---

## Step 2: substitute — Identify candidates from what's on hand

Search the back bar by flavor role, not by category. You need something with: orange character, sweetness, and enough proof to carry. Map candidates against the functional spec, not the label.

```
substitute(cointreau, candidates: [grand_marnier, combier, simple_syrup + orange_bitters, dry_curacao])
→ {
    grand_marnier:      { match: high, delta: [cognac_base_adds_weight, proof_matches] },
    combier:            { match: high, delta: [lighter_body, slightly_sweeter] },
    dry_curacao:        { match: medium, delta: [darker_color, stronger_bitter_edge] },
    syrup_plus_bitters: { match: low, delta: [no_proof_contribution, less_orange_intensity] }
  }
```

---

## Step 3: ratio — Adjust the ratio for the substitute's differences

A substitute that matches the flavor profile at 1:1 is rare. Grand Marnier has cognac weight — using it at the same volume as Cointreau will make the Margarita heavier and slightly richer. You may need to pull back by a quarter ounce to maintain balance.

```
ratio(margarita_standard: blanco_2oz : cointreau_1oz : lime_0.75oz)
→ ratio_adjusted: blanco_2oz : grand_marnier_0.75oz : lime_0.75oz
note: reduced by 0.25oz to compensate for cognac weight and added richness
```

---

## Step 4: taste — Build and test before returning to service

Do not send the adjusted version to a guest without tasting it first. Build one test drink using the new ratio. This takes 90 seconds and prevents sending a broken cocktail to 30 tables.

```
taste(margarita_grand_marnier_v1)
→ { orange: present, weight: slightly_richer, acid: balanced, finish: longer, verdict: serviceable }
```

---

## Step 5: adjust — Micro-correct for the delta

The substitute has cleared the taste test but it is not identical to the original. A small adjustment — a few extra drops of lime, a pinch of saline — can close the gap. You are not trying to fake Cointreau; you are trying to deliver a balanced Margarita.

```
adjust(lime_juice, +0.125oz)
→ final_ratio: blanco_2oz : grand_marnier_0.75oz : lime_0.875oz
→ { verdict: balanced, character: slightly_richer_than_standard, guest_detectable: unlikely }
```

---

## Step 6: improvise — Update the team and document the change

Improvisation under pressure is a system problem, not a hero moment. Tell the floor immediately: the Margarita is running with Grand Marnier tonight — it will be slightly richer. Write the adjusted ratio on the rail spec card so every bartender on the line is making the same drink, not six different guesses.

```
improvise(service_continuity: {
  notify_floor: "Margarita is Grand Marnier build tonight, slightly richer",
  update_rail_spec: write_new_ratio_on_card,
  order_cointreau: add_to_next_day_order,
  log_incident: note_for_par_review
})
→ service_continues: consistent, transparent, no_dropped_covers
```

---

A mid-service substitution is not a failure of preparation — it is a test of understanding. A bartender who knows what Cointreau does can find three things that do it differently. A bartender who only knows what Cointreau is will be stuck. The flavor profile is the invariant; the bottle is just one way to instantiate it. When the bottle runs out, the understanding stays behind — and that is what keeps service moving.
