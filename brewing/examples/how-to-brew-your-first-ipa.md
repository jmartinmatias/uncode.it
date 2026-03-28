# How to Brew Your First IPA

> Solved with `pipe(water, malt, heat, hops, gravity, yeast, fermentation, time)`

A homebrewer attempts their first 5-gallon IPA — grain to glass — on a Saturday brew day with a 6.2% target and no idea what they're getting into.

---

## Step 1: water — Build your liquor profile

Water is not neutral. Before anything else, treat your strike water to match IPA brewing profiles: sulfate-forward to sharpen hop bitterness, low bicarbonate to let malt sweetness stay clean.

```
water(
  volume: 7.5_gallons,
  profile: { sulfate: 150ppm, chloride: 75ppm, bicarbonate: 50ppm },
  treatment: [gypsum(2g), calcium_chloride(1g), lactic_acid(1ml)]
)
→ brewing_liquor
```

---

## Step 2: malt — Mill and mash the grain bill

The malt is the skeleton. For a West Coast IPA, mash 10 lbs of American 2-row as base, 1 lb crystal 20L for body, 0.5 lb Munich for depth. Mill to expose the endosperm, then mash at 152°F for 60 minutes to convert starch to fermentable sugars.

```
malt(
  grain_bill: [american_2row(10lb), crystal_20L(1lb), munich(0.5lb)],
  mill: crush_to_0.045_inch_gap,
  mash: { temperature: 152°F, duration: 60_minutes, water: 3.75_gallons }
)
→ mash
```

---

## Step 3: heat — Boil and drive out unwanted volatiles

Lauter the mash, collect 6.5 gallons of wort, and bring it to a rolling boil. The boil does four things: sterilizes, concentrates, isomerizes hop alpha acids into bitterness, and drives off DMS precursors. Sixty minutes minimum.

```
heat(
  wort: lautered_wort(6.5_gallons),
  target: rolling_boil(212°F),
  duration: 60_minutes
)
→ boiling_wort
```

---

## Step 4: hops — Add bitterness, flavor, and aroma in sequence

Hops are time-sensitive. Bittering hops go in at 60 minutes (alpha acids need time to isomerize). Flavor hops at 15 minutes. Aroma hops at flameout when the heat is off and oils don't volatilize away.

```
hops(
  bittering: centennial(1oz, at: 60_min),
  flavor:    cascade(0.5oz, at: 15_min),
  aroma:     citra(1oz, at: 0_min) + mosaic(1oz, at: 0_min)
)
→ hopped_wort
```

---

## Step 5: gravity — Take your original gravity reading

Before pitching yeast, measure original gravity. This is your baseline: how much sugar is available for fermentation. Target OG for this recipe is 1.062. If low, you under-extracted; if high, you need to dilute with water.

```
gravity(
  sample: wort_at_68°F,
  instrument: refractometer,
  target: OG(1.062)
)
→ Ok(OG: 1.062) | Err(adjust: dilute_or_add_DME)
```

---

## Step 6: yeast — Pitch at the right rate and temperature

Chill wort to 68°F and pitch US-05 dry ale yeast. Underpitching produces stressed yeast and off-flavors; overpitching can suppress ester character. One packet of US-05 is calibrated for exactly this gravity and volume.

```
yeast(
  strain: US-05(dry, 11g),
  pitch_temperature: 68°F,
  pitch_rate: 0.75M_cells_per_mL_per_degree_plato,
  wort_volume: 5.25_gallons
)
→ pitched_fermenter
```

---

## Step 7: fermentation — Hold temperature and let biology work

Fermentation is not passive waiting — it is an active process you manage by holding temperature. 68°F for 7 days. Don't open the fermenter. Don't rush it. Gravity will drop from 1.062 to around 1.012 as yeast convert sugars to alcohol and CO2.

```
fermentation(
  vessel: sealed_fermenter,
  temperature: 68°F,
  duration: 7_days,
  loop: { check_gravity: every_2_days, stop_condition: gravity_stable }
)
→ green_beer(FG: ~1.012, ABV: ~6.5%)
```

---

## Step 8: time — Dry-hop, condition, and package

Add 2 oz of Citra dry hops for 3 days at 68°F to load aroma without bitterness. Then cold crash to 35°F for 48 hours to drop yeast. Keg or bottle-condition with priming sugar. Wait 2 more weeks before drinking.

```
time(
  dry_hop:    [citra(2oz), duration: 3_days, temperature: 68°F],
  cold_crash: [temperature: 35°F, duration: 48_hours],
  package:    keg_or_bottle(CO2_volumes: 2.5),
  condition:  14_days
)
→ finished_IPA
```

---

The brew day revealed the real lesson: every step is a measurement point. You can't fix what you don't measure. OG tells you if the mash worked. FG tells you if fermentation finished. Temperature tells you if the yeast are happy. The brewer who takes notes has a system; the brewer who doesn't is just hoping. IPA is not a forgiving style — but it is a clear one. The hops will tell you everything you did wrong and everything you did right.
