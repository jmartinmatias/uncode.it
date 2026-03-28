---
type: operator
symbol: document
arity: 2
layer: 4
---

# document — Brewing Algebra Operator

## Signature
```
document(batch: production_event, resolution: detail_level) → derivation_record
```

## What It Does

Records a brewing event at a defined level of detail, creating a retrievable, analyzable record that can be queried in the future. The documentation is not a post-hoc summary — it is a contemporaneous record made at the moment of each process stage, with sufficient detail to reconstruct what happened, why, and what resulted.

`document` is the substrate operator: all other meta-operators depend on it. `model` requires historical records. `benchmark` requires prior batch data. `optimize` requires experimental results. `sense` produces data that requires documentation to be preserved. Without `document`, the brewery's accumulated experience exists only in human memory — where it is imprecise, incomplete, and at risk from staff turnover.

**Key question before applying:** What resolution is appropriate? Over-documentation produces records that are never reviewed. Under-documentation produces records too sparse to support learning. The right resolution is the minimum that enables the decisions the brewery needs to make.

---

## Parameters

| Parameter | What to specify |
|---|---|
| `batch` | The production event being documented |
| `resolution` | Which parameters are recorded and at what precision |
| `format` | The structure of the record (log sheet, database, brewing software, derivation log) |
| `retrieval` | How the record can be queried and analyzed later |

---

## What to Document

### Minimum viable documentation (process compliance)
Sufficient to demonstrate the batch was produced to specification; not sufficient for learning.

| Parameter | What to record |
|---|---|
| Recipe version | Recipe name and version number |
| Date | Brew date, package date |
| OG | Measured original gravity |
| FG | Measured final gravity |
| ABV | Calculated (derived from OG and FG) |
| Volume | Volume at each stage (wort volume, post-fermentation, packaged) |
| Yeast lot | Strain and lot number |
| Ingredients | Lot numbers for malt, hops, yeast, adjuncts |

### Standard documentation (production repeatability)
Sufficient to reproduce the batch and diagnose most issues.

| Parameter | What to record |
|---|---|
| Water profile | Pre-brew mineral additions; measured parameters |
| Mash | Temperature at rest start and end; duration; mash thickness; pH at rest end |
| Lauter | Volume and gravity of each runoff stage; sparge volume; pre-boil volume and gravity |
| Boil | Duration; additions with quantities and timing; evaporation rate; post-boil volume and gravity |
| Chilling | Time to pitch temperature; DO at pitch |
| Fermentation | Temperature profile (start, peak, finish); daily gravity readings; dry-hop additions with timing |
| Packaging | Priming rate or CO₂ target; DO at fill; fill volume |
| Sensory | Sensory evaluation at packaging: aroma, flavor, appearance notes; overall assessment |

### High-resolution documentation (learning and optimization)
Sufficient to support `model`, `optimize`, and `benchmark` operations.

| Parameter | What to record |
|---|---|
| Continuous fermentation curve | Gravity readings every 4–12 hours |
| pH at each stage | Mash pH, pre-boil pH, post-fermentation pH, packaging pH |
| DO at each transfer | ppb at every pump or gravity transfer |
| Temperature uniformity | Multiple-point thermocouples; record range |
| Sensory at multiple timepoints | At packaging; at 2 weeks; at 4 weeks; at 3 months |
| Panel scores if applicable | BJCP score or descriptive panel ratings on all evaluated dimensions |
| Instrument readings | IBU (measured), SRM (measured), turbidity (NTU), ABV (measured) |
| Operator notes | Open-field: anything unusual, any process deviation, any unexpected observation |
| Derivation reference | What operator (substitute, fix, cross, etc.) produced this batch; what it was testing |

---

## The Derivation Log

Every batch produced as part of an operator experiment should have a derivation log entry:

```
---
batch_id: [unique identifier]
recipe: [recipe name and version]
date: [YYYY-MM-DD]
operator: [which operator produced this batch: fix, substitute, cross, etc.]
base: [what this batch was derived from]
hypothesis: [what was predicted or intended]
parameters: [specific values for this batch]
result:
  OG: [measured]
  FG: [measured]
  IBU: [measured or calculated]
  SRM: [measured or calculated]
  sensory: [brief assessment]
  panel_score: [if applicable]
delta: [what was different from the base or from prediction]
assessment: [was the hypothesis confirmed? what was learned?]
next: [what the next batch in this series should change or test]
---
```

The derivation log is the Brewing Algebra's primary output. It is the accumulated knowledge of which operators applied to which recipes produced which results. It is the library the brewery builds over time.

---

## Documentation Systems

| System | Strengths | Limitations |
|---|---|---|
| Paper logbook | No technology dependency; direct; durable | Not searchable; not analyzable; lost if damaged |
| Spreadsheet (Excel/Sheets) | Simple; flexible; some analysis possible | Not structured; manual data entry; no real-time integration |
| Brewing software (Brewfather, BeerSmith) | Recipe design + batch tracking integrated; some analysis | Data locked in proprietary format; limited custom fields |
| Database (Airtable, Notion, custom) | Structured; queryable; relational | Setup complexity; maintenance required |
| Laboratory information management system (LIMS) | Full instrument integration; audit trail; compliance-ready | Expensive; complex; overkill for small operations |

The right system is the one that will actually be used consistently. An imperfect system used consistently is more valuable than a perfect system used intermittently.

---

## Document Resolution and Decision Type

| Decision type | Required documentation resolution |
|---|---|
| "Did this batch meet specification?" | Minimum viable (OG, FG, ABV, sensory pass/fail) |
| "Why did this batch differ from the last?" | Standard (full parameter set; deviation notes) |
| "Which hop variety produces more tropical character in this recipe?" | High-resolution sensory (panel scores on tropical dimension) |
| "What is the optimal dry-hop temperature for 3-MH expression?" | High-resolution instrument (GC-MS thiol measurements) |
| "Is this yeast strain drifting after 12 generations?" | High-resolution fermentation curve + cell count over generations |

Match documentation resolution to the decisions being made. Over-investing in resolution where simple decisions suffice is waste. Under-investing in resolution where complex decisions are needed makes learning impossible.

---

## Limits

**Documentation compliance requires discipline:** The moment when documentation is most tempting to skip (a rushed brew day, a late packaging session) is the moment when the information is most important to capture. An incomplete record of a problem batch is less useful than a complete record. The discipline must be institutional, not individual.

**Unstructured notes are not documentation:** A notebook full of unstructured observations cannot be analyzed, queried, or compared across batches. Structured fields (not free text for objective measurements) are required for the records to support learning. Free-text fields are for observations that do not fit predefined categories — not for replacing them.

**Retention and access:** Documentation that exists in a system no longer maintained, on hardware that fails, or only in the head of a brewer who has left the brewery is not documentation. The system must survive hardware failure and staff turnover. Backup and access policies are part of the documentation practice.

---

## Composes With

Every other operator composes with `document`:
- Every `fix` series requires a derivation log entry for each batch
- Every `sense` measurement requires logging to be retrievable
- Every `model` requires historical documentation as training data
- Every `benchmark` requires the prior batch documentation to compare against
- Every `iterate` generation requires its change rationale documented
- Every `optimize` experiment requires its parameter set and result documented

`document` is the infrastructure operator. The other meta-operators are only possible when `document` has been consistently applied.
