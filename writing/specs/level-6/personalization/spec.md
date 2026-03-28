---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: template
---

# Personalization — L6 Copywriting Primitive

## Primitive
The system for inserting reader-specific data into copy to increase relevance and conversion by making the reader feel the message was written specifically for them.

## Role
Personalization is the operationalization of specificity at the system level. Instead of writing different copy for each reader, personalization inserts known attributes (name, company, behavior, location, stage) into templated copy, producing copy that feels personal at scale. The discipline: personalization that is shallow (using first names in subject lines) provides minimal lift. Personalization that is behavioral (sending the right content based on what the reader just did) provides substantial lift.

## Properties
- **Data-dependent** — the quality of personalization is limited by the quality of reader data
- **Behavioral > demographic** — personalization based on what readers have done converts better than based on who they are
- **Coherent** — personalization signals must be consistent; mixed signals create confusion

## Behavior
```
Collect: behavioral and situational reader data
Identify: the copy elements that benefit most from personalization
Template: copy with personalization slots
Insert: data and test for coherence
Send: to the reader at the right moment
```

## Interactions
- Composes with: `segmentation` — personalization extends segmentation from groups to individuals
- Composes with: `voice-of-customer` — VOC data feeds the most powerful personalization (using the reader's own language)
- Composes with: `empathy` — behavioral personalization is empathy made systematic

## Failure Modes
- **Superficial personalization** — first-name tokens that feel mechanical rather than personal
- **Wrong data** — personalization with incorrect data (wrong name, wrong company) destroys trust
- **Overpersonalization** — too many personal data points in one piece; feels surveillance-like

## Composes Into
- `email-campaign` — personalization is deployed at the campaign level
- `conversion-funnel` — personalized experiences at each stage improve conversion

## uncode.it Analog
**template** — Personalization is a template system: it defines the copy structure with placeholder slots, then fills the slots with reader-specific data at runtime. `template(copy_structure, reader_data)` → `personalized_copy`. The template is the general case; the output is the specific case.
