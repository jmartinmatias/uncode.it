# How to Scale a Recipe

> Solved with `pipe(ratio, volume, gravity, hops, heat, yeast, time, adjust)`

A homebrewer's award-winning 5-gallon pale ale is being picked up by a regional brewery — and the head brewer needs to scale it to a 10-barrel (310-gallon) production batch without losing what made it great.

---

## Step 1: ratio — Establish what scales linearly and what doesn't

Not everything in a recipe scales by the same multiplier. Grain bill, water volume, and fermentables scale linearly by volume ratio (62x). Hop utilization does not: larger boil volumes have higher utilization efficiency, so raw hop weight must be adjusted downward. Yeast pitch rate scales by gravity and volume, not by a simple ratio. Write these down before touching anything.

```
ratio(
  scale_factor: 310_gallons / 5_gallons = 62x,
  linear:    [grain_weight, water_volume, adjuncts, priming_sugar],
  non_linear: [hops(utilization_correction), yeast(pitch_rate_recalc), heat(thermal_mass)]
)
→ scaling_map
```

---

## Step 2: volume — Scale the grain bill and water volumes

Apply the linear multiplier first to establish the base quantities. The 5-gallon recipe uses 10 lbs grain; the 10-barrel batch needs 620 lbs. Strike water scales from 3.75 gallons to 232 gallons. These are the easy numbers — verify them against the brewhouse efficiency spec, which may differ from your homebrew system.

```
volume(
  grain_bill:     10lb × 62 = 620lb,
  strike_water:   3.75_gallons × 62 = 232_gallons,
  sparge_water:   3.75_gallons × 62 = 232_gallons,
  target_batch:   310_gallons(post_boil)
)
→ scaled_volumes
```

---

## Step 3: gravity — Verify target OG is achievable at scale

Gravity is a density measure that should be scale-invariant if your efficiency holds. But commercial systems have different lauter tun geometry and pump speeds that change extraction efficiency. Run a test mash or use the brewery's historical efficiency number. If their efficiency is 78% vs your homebrew 72%, you need less grain than the raw multiplier suggests.

```
gravity(
  target_OG: 1.052,
  homebrew_efficiency:   72%,
  commercial_efficiency: 78%,
  grain_adjustment: 620lb × (72/78) = 573lb
)
→ OG_calibrated_grain_bill: 573lb
```

---

## Step 4: hops — Correct for utilization at commercial scale

Hop utilization — the percentage of alpha acids that isomerize into bitterness — increases with boil volume due to wort pH and surface area dynamics. A 5-gallon batch at 70% utilization needs more hops to hit the same IBU as a 310-gallon batch at 82% utilization. Apply the Tinseth or Rager formula to recalculate all hop additions.

```
hops(
  target_IBU:          45,
  homebrew_utilization: 70%,
  commercial_utilization: 82%,
  bittering_raw:        2oz × 62 = 124oz,
  bittering_adjusted:  124oz × (70/82) = 106oz,
  late_hops:           scale_linearly(aroma_additions_unchanged)
)
→ commercial_hop_schedule
```

---

## Step 5: heat — Account for thermal mass differences

A 5-gallon kettle reaches boiling in 20 minutes on a propane burner. A 10-barrel steam-fired kettle takes 45 minutes to reach boil and holds heat differently during mashing. Mash temperature stability is harder to achieve at scale. The mash target is the same (152°F) but the process to hit and hold it is different — jacket heating, recirculation pumps, insulated vessels.

```
heat(
  mash_target: 152°F,
  homebrew_method:    direct_fire(responsive, easy_to_overshoot),
  commercial_method:  steam_jacket(slower_response, better_stability),
  boil_duration:      60_minutes(same),
  evaporation_rate:   recalculate(commercial_rate_differs_from_homebrew)
)
→ commercial_heat_protocol
```

---

## Step 6: yeast — Recalculate pitch rate from first principles

Never scale yeast by the multiplier. Calculate pitch rate from target cell count: 0.75 million cells per mL per degree Plato. At 310 gallons and OG 1.052 (13°P), you need 886 billion cells — approximately 17.5 liters of active commercial yeast slurry or a custom propagation run started 48 hours prior.

```
yeast(
  pitch_rate:   0.75M_cells × (310_gallons_in_mL) × 13°P,
  cell_count:   886_billion_cells,
  slurry_volume: 17.5_liters(at_1.5B_cells_per_mL),
  source:        propagation_run_or_fresh_commercial_pitch
)
→ yeast_order_spec
```

---

## Step 7: time — Fermentation time is not linear with scale

Larger fermentation vessels have higher hydrostatic pressure at the cone bottom, which stresses yeast. Commercial cylindroconical tanks also have slower heat dissipation — the center of a 310-gallon fermentation runs warmer than a 5-gallon carboy. Fermentation may complete faster due to greater yeast mass, or slower due to pressure. Monitor gravity, not the clock.

```
time(
  fermentation_monitoring: gravity_driven(not_time_driven),
  expected_duration: 7–10_days(longer_than_homebrew_due_to_pressure),
  diacetyl_rest: 68°F_for_48_hours(mandatory_at_commercial_scale),
  conditioning:  14_days_minimum
)
→ fermentation_schedule
```

---

## Step 8: adjust — Run a pilot batch and close the loop

Before committing to full production, brew a 1-barrel pilot on the commercial system. Compare OG, FG, IBU (via lab), and sensory panel against the original homebrew. Close the gap with targeted adjustments to efficiency, hop schedule, or process timing. Do not trust the math alone — the system will surprise you.

```
adjust(
  pilot_batch: 1_barrel(31_gallons),
  compare: [OG, FG, IBU, flavor_panel],
  delta: { OG: -0.002 → add_4lb_grain, IBU: +3 → reduce_bittering_by_2oz },
  iteration: repeat_until_sensory_match
)
→ validated_commercial_recipe
```

---

Scaling a recipe is a humility exercise disguised as arithmetic. The math is the easy part. The hard part is accepting that the same recipe on a different system is, in practice, a different recipe — and the only way to know how different is to brew it, taste it, and close the loop. The homebrewer who scales to production without a pilot batch is betting on the math. The one who runs a pilot is betting on the beer.
