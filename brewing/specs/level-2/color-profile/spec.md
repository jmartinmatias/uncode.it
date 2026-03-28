---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: theme
---

# Color Profile — L2 Brewing Structure

## Primitive
The target specification for a beer's visual appearance: SRM range, hue character, clarity expectation, and the grain bill segments responsible for producing them; the structure that links color targets to their causes.

## Role
SRM is a number; color profile is a specification. A brewer who targets "SRM 20" has a number. A brewer who targets "SRM 18–22, deep ruby with red highlights when held to light, clear to brilliant, from 15% Crystal 80 and 5% Chocolate Malt, no roast contribution" has a profile — a specification that links the desired visual outcome to the variables that produce it and the range within which it is acceptable.

Color matters for different reasons at different levels. At the consumer level, color signals style and sets expectation: a black beer promises roast; a pale straw beer promises delicacy; an amber beer promises caramel. At the brewer level, color is diagnostic — a batch that misses SRM target tells you something about malt, mash efficiency, or grain bill execution. At the recipe level, color is compositional — each grain bill component contributes a predictable color increment, and the brewer assembles them deliberately.

Hue is not captured by SRM. Two beers at SRM 20 can be ruby red (predominantly Crystal malt) or dull brown (predominantly Black Patent malt). A complete color profile specifies both the number and the hue character that the grain bill is intended to produce, so that deviations in either dimension are diagnosable.

Clarity is the third dimension: a hazy NEIPA at SRM 5 and a clear pilsner at SRM 3 have similar numbers but opposite clarity specifications. Clarity expectations are also style-dependent and must be part of the specification.

## Properties
- **Target SRM range** — the acceptable range for style compliance; narrow for style-critical beers (Czech pilsner: 2–4 SRM), wide for styles tolerant of batch variation
- **Hue character** — the visual impression at target SRM: straw, gold, copper, amber, red, brown, ruby, black; two beers can share an SRM value with different hue character depending on which malts produce that color
- **Clarity specification** — brilliant (filtered or cold-conditioned), clear (unfiltered but still), hazy (intentional, NEIPA, wheat beer), opaque (stout, robust porter); style-defined
- **Color contribution by component** — each grain at each percentage contributes a calculable SRM increment; Morey formula: SRM = 1.4922 × (MCU)^0.6859 where MCU = (grain weight lbs × grain color °L) / batch volume gallons; color is compositionally predictable
- **Lovibond vs. SRM vs. EBC** — three scales for the same measurement; Lovibond (°L) is the malt measure; SRM (Standard Reference Method) is the beer measure; EBC (European Brewery Convention) ≈ 1.97 × SRM; all three appear in recipes and specifications

## Behavior
```
Given: target beer style with defined color expectation
Apply: select grain bill components with known color contributions
       → calculate predicted SRM using Morey formula
       → specify acceptable range and hue character
Yield: color profile with target SRM range, hue description, clarity standard,
       and the grain bill segments responsible; diagnostic framework for color deviation
```

## Interactions
- **malt** — the primary color determinant; kilning temperature and duration determine each malt's color contribution; roasted malts dominate at small percentages
- **grain-bill** — the color profile is computed from the grain bill; each component contributes proportionally to its weight and color
- **srm** — the measured value that the color profile defines a target for; SRM is the measurement; color-profile is the specification
- **mash** — mash temperature and duration have minor color effects through melanoidin production; decoction mashing produces deeper color than equivalent infusion mash at the same grain bill
- **wort** — color develops further during boil; caramelization and Maillard reaction add color; longer, more vigorous boils deepen color

## Failure Modes
- **Grain bill execution error** — wrong malt substituted; color contribution different from expected; SRM miss on batch
- **Efficiency variation** — lower-than-expected mash efficiency means higher actual grain bill percentage for the same OG; color overshoots if dark malts are proportionally higher
- **Decoction unplanned** — partial decoction or boil addition adds color not in the recipe calculation
- **SRM without hue** — hitting the target number but with wrong hue; example: Crystal 120 and Chocolate Malt at different percentages can both reach SRM 20 with dramatically different hue

## Composes Into
- **recipe** — color profile is a first-class specification component of any recipe alongside IBU and gravity
- **style-execution** — color profile is part of the complete sensory specification for any style; alongside foam-profile and bitterness-profile
- **quality-control** — SRM measurement at packaging is a standard QC checkpoint; color profile defines what to measure against

## uncode.it Analog
**theme** — Color profile is `theme`: it defines the visual system that all components of the design (grain bill) must express. Like a `theme` in UI development that specifies a consistent visual language — primary colors, typography scale, surface treatments — that every component implements, the color profile specifies the visual character the beer must achieve and assigns responsibility to specific grain bill components for producing it. A theme deviation (wrong color) means a component (a malt) is not expressing the theme correctly.
