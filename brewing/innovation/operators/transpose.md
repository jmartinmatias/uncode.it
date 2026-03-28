---
type: operator
symbol: trans
layer: 1
arity: 3
---

# transpose — Brewing Algebra Operator

## Signature
```
trans(technique: spec, source_domain: spec, target_domain: spec) → hybrid_technique
```

## What It Does

Lifts a technique from the domain where it evolved and applies it to a different domain where it has never been used (or rarely used). The technique's underlying mechanism — what problem it solves, what biological or chemical process it exploits — is preserved; the domain changes.

**Key question before applying:** What problem does this technique solve in its native domain? Does that same problem exist in the target domain? If yes, the transposition is likely productive. If no, the technique may be inapplicable, or may solve a problem in the target domain that nobody knew existed.

This is the most generative operator. Every tradition contains techniques that have never been systematically applied to other traditions' substrates. The unexplored combinations are the open frontier.

---

## Parameters

| Parameter | What to specify |
|---|---|
| `technique` | The spec being lifted (typically L3 or L4) |
| `source_domain` | The family or tradition where the technique is native (L5 or L7) |
| `target_domain` | The family or tradition to which the technique is being applied |

---

## Documented Transpositions

### From wine to beer

| Technique | Source | Target | Result | Status |
|---|---|---|---|---|
| Malolactic fermentation | Wine | Beer | Malic acid → lactic; softer, rounder acidity | Emerging; used in some sour beers |
| Carbonic maceration | Wine (Beaujolais) | Beer | Whole-berry fermentation of grain; fruit esters | Experimental |
| Extended skin contact | Orange wine | Wheat beer | Tannin from grain husks; color extraction | Experimental |
| Barrel aging in wine barrels | Wine | Beer | Previous-occupant wine character in beer | Established (Rodenbach, many others) |
| Grape variety selection | Wine | Grape ale | Varietal grape character as primary flavor dimension | IGA tradition |

### From sake to beer

| Technique | Source | Target | Result | Status |
|---|---|---|---|---|
| Koji saccharification | Sake | Beer | Aspergillus oryzae enzymes converting barley starch | Experimental; growing craft interest |
| Sandan shikomi (step addition) | Sake | High-gravity beer | Progressive wort additions to scale fermentation | Experimental |
| Ginjo cold fermentation | Sake | IPA | Cold-fermented ale at 8–12°C with ale yeast for cleaner aroma | Experimental |

### From cider to beer

| Technique | Source | Target | Result | Status |
|---|---|---|---|---|
| Wild apple-skin fermentation | Cider | Grain beer | Lachancea thermotolerans from apple skins in beer must | Experimental |
| Keeving | Cider (Norman) | Beer | Pectin gel cap formation to reduce fermentables and produce sweet still product | Experimental |
| Co-fermentation with apple juice | Cider | Farmhouse ale | Apple juice added at primary; cyser-beer hybrid | Established (some American craft) |

### From Belgian to American

| Technique | Source | Target | Result | Status |
|---|---|---|---|---|
| Coolship inoculation | Belgian lambic | American spontaneous | Local microflora inoculation in American climates | Established (Jester King, Allagash, etc.) |
| Decoction | German lager | American craft lager | Melanoidin development in American craft production | Growing |
| Turbid mash | Belgian lambic | American mixed fermentation | Starchy wort for long-term Brett nutrition | Established in serious wild programs |

### From Nordic to commercial

| Technique | Source | Target | Result | Status |
|---|---|---|---|---|
| Kveik high-temperature fermentation | Nordic farmhouse | Commercial ale | 35–40°C fermentation with commercial kveik strains | Established (2017+) |
| Juniper infusion | Nordic farmhouse | Gruit revival | Juniper as primary botanical in commercial production | Growing |
| Raw ale (no-boil) | Nordic farmhouse | American craft | Wort not boiled; enzymes and raw grain character preserved | Experimental |

### Cross-tradition (beer techniques applied elsewhere)

| Technique | Source | Target | Result | Status |
|---|---|---|---|---|
| Dry-hopping | IPA | Cider | Hop aroma without bitterness in cider | Established |
| Dry-hopping | IPA | Mead | Hop aroma in melomel and traditional mead | Growing |
| Dry-hopping | IPA | Kombucha | Hop character in second fermentation kombucha | Established |
| Spunding | German lager | Ale | Natural carbonation capture in closed ale vessels | Established |
| Parti-gyle | English tradition | Mead | Multiple-strength meads from single honey dissolution | Experimental |

---

## Limits

**Mechanism incompatibility:** Some techniques depend on properties specific to their native domain that do not exist in the target. Keeving (cider clarification via pectin gel) depends on the pectins naturally present in apple juice; this mechanism has no equivalent in grain wort. The transposition would require adding pectin to wort — a valid hypothesis but a structural modification, not a clean transposition.

**Regulatory constraint:** Some transpositions are legally blocked. Transposing wine production techniques to beer may violate beer definition laws in regulated markets (EU beer regulations, German Reinheitsgebot). The technique may be valid but commercially non-viable in constrained markets.

**Organism environment mismatch:** Malolactic fermentation (MLF) bacteria (Oenococcus oeni) are highly hop-sensitive; MLF cannot be applied to high-IBU wort post-boil. The transposition requires modification: apply MLF pre-boil, or select hop-tolerant LAB strains. Transposition often requires a concurrent `substitute` to address environment incompatibility.

---

## Composes With

- `substitute(organism)` — often required concurrently to make the transposed technique viable in the new domain
- `scale(time)` — the transposed technique may need time scaling to match the target domain's production timeline
- `cross` — transpose is one-directional; when techniques from both domains are retained simultaneously, `cross` is the appropriate operator
