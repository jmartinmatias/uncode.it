---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: i18n
---

# Localization — L6 Copywriting Primitive

## Primitive
The system for adapting copy to specific language, cultural, and regional contexts so that it reads as native rather than translated.

## Role
Localization is the recognition that copy is not language-neutral or culture-neutral. The idioms, references, humor, formality norms, and even persuasion patterns that work in one language and culture do not translate directly to another. Localization is not translation: translation converts words; localization converts meaning. The goal is copy that reads as if it was originally written for the target culture, not copy that reads as originally written for a different culture and then rendered into local words.

## Properties
- **Culture-sensitive** — localization requires cultural knowledge, not just linguistic knowledge
- **Persuasion-pattern-aware** — what constitutes a compelling argument, credible proof, or appropriate urgency differs by culture
- **Idiomatic** — localized copy uses the idioms and constructions of the target culture

## Behavior
```
Translate: the literal meaning
Adapt: idioms, references, and culturally specific examples
Calibrate: formality, humor, and persuasion patterns to the target culture
Verify: with native speakers who understand the business context
Maintain: brand voice within the cultural adaptation
```

## Interactions
- Composes with: `brand-voice` — brand voice must be expressed within cultural constraints
- Composes with: `voice-of-customer` — localized VOC data is essential for authentic localization
- Composes with: `tone` — appropriate tone varies significantly by culture

## Failure Modes
- **Translation without adaptation** — word-for-word translation that reads as foreign
- **Cultural imposition** — American direct-response patterns applied unchanged to cultures with different persuasion norms
- **Ignoring voice-of-customer** — assuming the target language VOC is just a translation of the source language VOC

## Composes Into
- `brand-voice` — localized brand voice for each market
- `email-campaign` — campaigns must be localized for each market
- `conversion-funnel` — localized funnels for each market

## uncode.it Analog
**i18n** — Localization is internationalization: it's the system for adapting code (copy) to run correctly in different locales, where "correctly" means both linguistically accurate and culturally appropriate, just as i18n ensures a UI renders correctly in different languages and reading directions.
