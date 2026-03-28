---
type: operator
symbol: reclaim
arity: 1
layer: 1
---

# reclaim — Brewing Algebra Operator

## Signature
```
reclaim(extinct_style: historical_record | archaeological_evidence | oral_tradition) → reconstructed_recipe
```

## What It Does

Resurrects a beer style, ingredient, or technique that has gone extinct or been commercially dormant for a generation or more. `reclaim` works from primary sources — historical records, recipe manuscripts, tax ledgers, archaeological residue analysis, oral tradition — to reconstruct what was once brewed and return it to active practice.

`reclaim` is distinct from `transpose` (which moves a living technique between domains) and from `substitute` (which replaces one element in an active recipe). Reclaim operates on the archive, not on the current state of practice. The source material is not brewed anywhere today — it must be recovered.

**Key question before applying:** What is the primary evidence base? Historical recipes with precise measurements are rare; most reclaims involve reconstruction from partial evidence (ingredient lists without quantities, contemporary descriptions of flavor without process detail, tax records that list ingredients but not ratios). The quality of the reclaim is bounded by the quality of the evidence.

---

## Parameters

| Parameter | What to specify |
|---|---|
| `extinct_style` | The historical beer being recovered |
| `evidence_type` | Recipe manuscript / tax records / contemporary accounts / archaeological analysis / oral tradition |
| `fidelity_target` | Archaeological accuracy vs. spirit-true vs. market-adapted |
| `gap_filling_method` | How underdetermined parameters are resolved (experimental, period-analogous, best-guess) |

---

## Documented Reclaims

### Style reclaims

| Extinct style | Evidence base | Reclaimer | Result |
|---|---|---|---|
| California Common (pre-Prohibition) | Newspaper accounts, contemporary descriptions | Anchor Brewing (1971) | Anchor Steam Beer; defined the reclaimed style |
| Gose (Leipzig sour wheat) | Brewing records, 1900s accounts | Döllnitzer Rittergutsbrauerei (1986 revival); American craft (2010s) | Gose revived as style category |
| Lichtenhainer (smoked sour wheat) | Ron Pattinson's historical research | Craft brewers (2010s) | Rare; academic reconstruction |
| Grätzer / Grodziskie (smoked wheat lager) | Pattinson; Polish brewing records | Żywiec (partial); craft (full) | Smoked wheat style recovered |
| Burton ale (pre-IPA sweet strong ale) | Pattinson; brewery records | UK craft revival | Historical precursor to IPA reconstructed |
| Finnish sahti | Oral tradition; farmhouse practice | Preserved in Finland; craft adoption | Living tradition documented and extended |

### Ingredient reclaims

| Extinct ingredient | Evidence base | Reclaimer | Result |
|---|---|---|---|
| Gruit (herbal bittering blend: bog myrtle, yarrow, wild rosemary) | Medieval tax records; herb records | American craft gruit brewers (2000s) | Gruit revival; diverse botanical approaches |
| Chevallier barley (heritage malt variety, extinct by 1950s) | Seed bank recovery; Pattinson research | Crisp Malt / craft maltsters (2010s) | Heritage malt variety commercially available |
| Emmer wheat (farro; pre-modern grain) | Archaeological grain records | Modern maltsters; craft brewers | Ancient grain beer series |
| Spelt (dinkel wheat) | Historical records | German and craft revival | Spelt wheat beer (Dinkelweizen) |
| Chicha corn (Andean fermentation) | Archaeological evidence; living Andean tradition | Dogfish Head Ancient Ales; craft | Corn-chewed chicha; masa-based beer |

### Process reclaims

| Extinct process | Evidence base | Reclaimer | Result |
|---|---|---|---|
| Stone brewing (Steinbier) | Historical accounts; Bavarian records | Rauchenfels (1987); craft revival | Heated stones in wort; caramelized crust character |
| Open coolship fermentation | Lambic tradition (continuous); historical practice broadly | American wild ale brewers (2010s) | Coolship wild ale outside Belgium |
| Farmhouse open fermentation (kveik vessels) | Lars Garshol fieldwork 2010s | Norwegian farmhouse; craft adoption | Kveik strains recovered and distributed |
| Freeze distillation (Eisbock) | Historical German practice | Craft revival; Kulmbacher Reichelbrau | Concentrated by ice removal |

---

## Fidelity Spectrum

Reclaims exist on a spectrum from archaeological accuracy to spirit-true adaptation:

```
Archaeological: reproduce exactly what the evidence describes, including period ingredients, processes, and vessel materials
               (Dogfish Head Midas Touch: specific grape variety, honey, saffron from chemical analysis of a 2700-year-old drinking vessel)

Period-analogous: use ingredients that perform the function of the historical ingredient, using period-appropriate logic
               (Bog myrtle as gruit bittering agent, grown to period standards, used at period-analogous rates)

Spirit-true: capture the character of the historical style using modern equivalents
               (Gose brewed with coriander and salt per historical tradition, but with modern lactic acid instead of spontaneous souring)

Market-adapted: take historical inspiration but adapt for modern palatability and commercial viability
               (Burton ale profile used as inspiration for a modern strong bitter; no attempt at exact replication)
```

The fidelity target must be declared. Archaeological reclaims are fragile (evidence gaps produce guesswork) but historically significant. Market-adapted reclaims are commercially viable but drift far from the source.

---

## Limits

**Evidence gaps are unavoidable:** Pre-modern recipes lack precise measurements. A recipe that specifies "a bushel of malt, some hops, brewed in the usual manner" requires extensive gap-filling. Every gap-fill is a hypothesis, not a reclaim. Document which elements are evidence-based and which are reconstructed.

**Ingredient extinction:** Some reclaim targets require ingredients that are also extinct. Reclaiming a 15th-century gruit requires sourcing bog myrtle and yarrow — which exist but are not commercially grown for brewing. The ingredient reclaim may be a prerequisite for the style reclaim.

**Yeast uncertainty:** Pre-pure-culture brewing used whatever wild organisms were present in the local environment and equipment. Reclaiming a pre-1880 beer without its specific yeast produces a beer with different fermentation character from whatever was originally brewed. The yeast dimension is almost always a gap in historical reclaims.

**Living tradition vs. dead archive:** A style that survives in continuous practice in one region (sahti, lambic, chicha) is a different reclaim target from a style known only from records. The living tradition can be studied directly; the archive must be interpreted.

---

## Composes With

- `fix` — after establishing the base reclaim recipe, `fix` each gap-fill parameter to understand what each reconstruction choice contributes
- `substitute` — where historical ingredients are unavailable, `substitute` with period-analogous alternatives; document each substitution
- `transpose` — a reclaimed technique can be transposed to a modern style (stone brewing applied to a modern IPA, not just a historical Steinbier)
- `cross` — reclaimed historical styles can be crossed with modern style families (historical Burton ale × American hop varieties)
