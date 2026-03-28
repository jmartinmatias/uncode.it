---
type: operator
symbol: license
arity: 2
layer: 3
---

# license — Brewing Algebra Operator

## Signature
```
license(recipe: spec, licensee: institution) → licensed_production
```

## What It Does

Allows another brewery to produce a recipe under a formal or informal license arrangement. The brand and recipe are separated from the production facility. The licensor owns the recipe and the brand; the licensee provides the production infrastructure. The consumer encounters the brand, not the production origin.

`license` inverts the standard assumption that a brewery's identity is inseparable from its production location. It allows brands to scale geographically, to access markets where building a facility is uneconomical, and to maintain quality standards through recipe specification rather than physical presence.

**Key question before applying:** What is the licensor selling? If the value is the brand and recipe precision, licensing is productive — the consumer gets consistent access to the brand regardless of where it is produced. If the value is the specific production environment (the local water, the house character of the tanks, the specific yeast management), licensing may produce a beer that doesn't deliver the brand's actual value.

---

## Parameters

| Parameter | What to specify |
|---|---|
| `recipe` | The specification being licensed (completeness determines quality control capability) |
| `licensee` | The producing institution |
| `quality_standard` | What the licensor specifies and audits |
| `market_territory` | Geographic scope of the license |
| `transparency` | Whether the production origin is disclosed to the consumer |

---

## License Types

### Contract brewing (production license)
The licensor owns the brand and recipe. A contract brewery produces to the specification. The product is sold under the licensor's brand without disclosure of the producing brewery.

Used when:
- The brand lacks its own production facility (startup phase)
- Demand exceeds capacity (growth phase)
- A geographic market is too small to justify local infrastructure

Risk: quality control is exercised through specification and audit, not direct production control. A specification gap produces a beer that meets the technical spec but not the brand's actual character.

### Geographic license
A brewery in another region or country is licensed to produce a recipe for local distribution. The brand is the same; the production is local.

Used when:
- Fresh beer is important (IPAs; live beers) and shipping from origin is too slow
- Import costs or taxes make the imported product uncompetitive
- Local market preferences or regulations favor domestic production

Example: Heineken's global licensing network. Budweiser produced under license in markets worldwide. The brand is identical; the production is local; the water and sometimes the yeast are locally adapted within specified tolerances.

### Alumni licensing
A brewer who leaves a brewery to start their own operation is licensed to produce the original brewery's recipe. The original brand gets new geographic reach; the new brewery gets an established recipe to launch with.

### Open license (creative commons analog)
The recipe is published with a license that allows commercial production but requires attribution and/or prevents modification. A beer commons — anyone can brew it, but the original recipe must be credited. Rarely formalized in brewing; implicit in some open-recipe publications.

---

## Documented License Arrangements

### Samuel Adams (early history)
Boston Beer Company (Samuel Adams) contracted production to Pittsburgh Brewing Company in the 1980s, before building its own facility. The brand was established before the infrastructure. Contract production allowed the brand to scale before capital was available for a facility.

### Mikkeller (gypsy model)
Mikkeller has no permanent production facility. Every batch is brewed under a de facto license at host breweries around the world. The "license" is informal — a production agreement — but the structure is identical: Mikkeller provides the recipe and brand; the host brewery provides the facility.

### Heineken / InBev global networks
Formal international licensing agreements with local breweries in dozens of markets. The licensor provides the recipe, the quality specifications, the yeast (in some cases the proprietary yeast is shipped), and the brand. The licensee provides production, distribution, and local market access. Annual quality audits by the licensor.

### Japanese licensed imports (historical)
Several European lager brands were licensed to Japanese breweries in the 1980s–90s for domestic production. The Japanese consumer got the brand without import cost; the European brand got market access without local investment.

---

## Quality Control Under License

The license is only as good as the specification:

```
Weak specification: "brew a pale ale, approximately 5% ABV, hop-forward, pale color"
→ The licensee can brew anything that meets these broad parameters; the brand character is uncontrolled

Strong specification: full recipe (grain bill to ppm water chemistry), process parameters (mash temperature ±1°C, fermentation temperature ±0.5°C, dry-hop rate ±5%), sensory acceptance criteria, QC test requirements (FAN, attenuation, DO at packaging)
→ The licensee must produce the beer within defined tolerances; the licensor audits against them
```

The specification document is the license's operative content. Investing in it is investing in the brand.

---

## Limits

**Yeast character is difficult to license:** If the licensor's house character is driven by a proprietary yeast strain, shipping the yeast or maintaining the strain at a licensee introduces generation tracking, contamination risk, and drift. Many licensed beers use a commercial strain analog because the proprietary yeast cannot be practically transferred.

**Consumer transparency:** Some jurisdictions require disclosure of production origin on labeling. If the consumer expects a beer brewed at the brand's home city and it was produced at a contract brewery, the disclosure can damage brand trust. The license structure must account for regulatory transparency requirements.

**Quality divergence:** Over time, a licensee's production may drift from the specification as staff changes, equipment changes, and ingredient sources change. License agreements must include audit rights and termination provisions for sustained quality divergence.

---

## Composes With

- `restrict` — the license specification is a `restrict` applied to the licensee's production options; it constrains what they can do within the licensed recipe
- `open` — a published open recipe is a form of unlimited license; `open` is `license(recipe, all)` with no quality control
- `collab` — a collaboration can evolve into a licensing arrangement; the collab proves the relationship works; the license formalizes it
- `narrate` — the licensing origin story (gypsy brewing, startup contract production) is a product narrative
