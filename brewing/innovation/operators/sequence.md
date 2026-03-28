---
type: operator
symbol: sequence
arity: 2
layer: 1
---

# sequence — Brewing Algebra Operator

## Signature
```
sequence(additions: [element], order: [process_stage]) → order_defined_recipe
```

## What It Does

Holds the ingredient list constant and varies the order of additions as the primary design variable. The same elements in different sequences produce different beers because each element acts on a different substrate state, temperature, pH, or organism environment depending on when it is introduced.

`sequence` recognizes that timing is an ingredient. A recipe is not just a list of what goes in — it is a schedule of when and in what order each element encounters the evolving wort or beer. Two recipes with identical ingredient lists but different addition sequences are different recipes.

**Key question before applying:** What is the relevant mechanism that makes order matter for this element? If the order of two additions is genuinely irrelevant to the final product (because both happen at the same temperature, same substrate state, and with no interaction between them), `sequence` produces no innovation. Order matters when it changes what the element encounters.

---

## Parameters

| Parameter | What to specify |
|---|---|
| `additions` | The elements whose order is being varied |
| `order` | The sequence of process stages at which each element is added |
| `mechanism` | Why order changes the outcome for this element |

---

## Documented Sequences

### Hop addition sequencing

**First wort hopping (FWH)**
Add hops to the kettle as wort is being collected, before boil begins. The hops steep in hot wort during collection (60–80°C, 30–45 min), then boil with the wort.
- Result: smoother bitterness (different iso-alpha acid profile from gradual heat exposure), more integrated hop flavor
- vs. standard: same hops added at boil start produce sharper bitterness, less integration

**Whirlpool / flameout sequencing**
- Hops added at flameout, before whirlpool: maximum isomerization temperature exposure during whirlpool stand
- Hops added after whirlpool (dry-hop warm): no additional isomerization; extraction is oil-solvent-only

**Biotransformation sequence**
- Dry-hop before fermentation is complete → yeast enzymatically converts thiols from precursors during active fermentation
- Dry-hop after fermentation → no biotransformation; direct volatile extraction only
- The same hop variety produces different flavor compounds depending on this sequence

### Mash step sequencing

**Standard infusion → mash-out**
- Protein rest (50°C, 20 min) → saccharification (67°C, 60 min) → mash-out (76°C, 10 min)
- Each step acts on enzymes that are progressively denatured by higher temperatures

**Decoction sequence**
- Thick decoction pulled at saccharification → boiled → returned → raises to mash-out
- The sequence matters: pulling before vs. after saccharification completes changes the fermentability of the decoction contribution

**Step mash for adjuncts**
- Raw wheat or oats require gelatinization (65–70°C) before beta-glucanase (40°C) can act on their beta-glucans
- The correct sequence is gelatinize → rest → enzyme activity; reversal produces a stuck lauter

### Yeast and organism sequencing

**Saccharomyces → Brett (standard wild ale)**
- Pitch Saccharomyces first; ferment to terminal gravity; add Brett in secondary
- Brett encounters only complex dextrins and residual fermentables; Saccharomyces character is established

**Brett → Saccharomyces (inverted)**
- Pitch Brett first; ferment slowly for 4–6 weeks; add Saccharomyces
- Saccharomyces encounters a Brett-modified environment; Brett ester/phenol character is set before clean fermentation
- Rarely practiced; produces different ester/phenol balance than standard sequence

**LAB → Saccharomyces (kettle sour)**
- Lacto acidifies wort to target pH (3.5) before Saccharomyces pitch
- Saccharomyces ferments an already-acidified substrate; does not need to compete with LAB
- If reversed (co-pitch Saccharomyces + LAB), Saccharomyces dominates; souring is minimal

### Fining and clarification sequencing

**Kettle finings before whirlpool**
- Irish moss / Whirlfloc added 10–15 min before flameout → hot break precipitation during whirlpool
- If added at flameout: insufficient time to form large flocs; less effective

**Cold-side fining sequence**
- Gelatin → then Biofine → then centrifuge: each fining targets a different particle size
- Sequencing matters: gelatin (coarse yeast) must settle before Biofine (fine haze) is effective

---

## Sequence Notation

Sequences can be expressed as ordered lists:

```
hop_addition_sequence:
  [first_wort, boil_60min, flameout, biotransformation_dryhop, cold_dryhop]

organism_sequence:
  [saccharomyces@pitch, brett@terminal_gravity, lactobacillus@packaging]

mash_sequence:
  [acid_rest_40°C_20min, protein_rest_52°C_15min, sacc_rest_67°C_60min, mashout_76°C_10min]
```

The sequence is as much a part of the recipe as the ingredient list.

---

## Limits

**Sequence interactions are difficult to isolate:** Changing the sequence of two additions changes both their individual contributions and their interaction. A `partition` or `fix` series is required to isolate which change in the sequence produced which outcome.

**Process temperature constraints:** Some sequence choices are mechanistically impossible. You cannot add a cold-side dry-hop before fermentation because the dry-hop vessel requires cold temperatures the fermenter cannot achieve mid-fermentation. The process constrains the available sequences.

**Combinatorial explosion:** A recipe with 10 additions has 10! = 3,628,800 possible sequences. In practice, most additions have a fixed, non-negotiable position (bittering hops must be in the boil; yeast must be pitched after chilling); the productive sequence space is much smaller. Identify which additions have flexible positioning before applying `sequence`.

---

## Composes With

- `fix` — hold the ingredient list fixed; vary only one addition's timing across a `partition` series to isolate the effect of that sequence change
- `stack` — `stack` is a specific case of `sequence` where the same element appears multiple times at different positions; the positions define a sequence
- `scale` — after identifying the optimal addition point, `scale` the quantity at that point to find the optimal rate
