---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: call
---

# Enzyme — L0 Brewing Atom

## Primitive
Exogenous enzyme preparations added to wort or beer to catalyze specific biochemical reactions beyond what malt's endogenous amylases and proteases can achieve; biological catalysts that accelerate defined reactions without being consumed, inactivated by heat.

## Role
Malt contains its own enzymatic system: alpha-amylase breaks starch chains into dextrins; beta-amylase converts dextrins to fermentable maltose; proteases break down proteins for yeast nutrition. These endogenous enzymes operate within the constraints of mash temperature and time. Exogenous enzyme additions extend beyond those constraints.

Amyloglucosidase (glucoamylase) converts residual dextrins to glucose after mashing and during fermentation, achieving near-zero residual sugar for brut IPA or extremely light beer. Clarity Ferm (a protease) cleaves the proline-glutamine bonds in gluten proteins, producing gluten-reduced beer and reducing chill haze. Beta-glucanase breaks down the sticky beta-glucans in oats, rye, and unmalted wheat that would otherwise cause stuck sparges. Pectinase breaks down pectin in fruit additions, improving extraction and clarity.

Exogenous enzymes are distinct from adjuncts (which contribute flavor or fermentables) and from yeast (a living organism with metabolic breadth). They are highly specific biological catalysts: each enzyme acts on one class of substrate, produces one class of product, and is inactivated by heat above approximately 75–80°C.

## Properties
- **Amyloglucosidase** — converts alpha-1,4 and alpha-1,6 bonds to glucose; achieves FG near 1.000; used in brut IPA, light beer, gluten-free brewing; dose 0.1–0.5 mL/L at pitch
- **Clarity Ferm (protease)** — cleaves proline-glutamine gluten bonds; gluten-reduced beer; also reduces chill haze protein; no flavor effect; dose per manufacturer spec
- **Beta-glucanase** — breaks beta-glucan polysaccharides from oats, rye, wheat; prevents viscous mash and stuck sparge; add at mash-in; dose 0.1–0.3 mL/L
- **Pectinase** — breaks pectin in fruit; improves clarity and extraction in fruit beers; add with fruit at secondary
- **Heat inactivation** — all brewing enzymes denatured above 75–80°C; boiling fully inactivates; enzymes in fermenter remain active until pasteurization or packaging filtration
- **Substrate specificity** — each enzyme acts on one substrate class only; amyloglucosidase does not affect proteins; protease does not affect starch

## Behavior
```
Given: wort or beer with defined substrate; target outcome beyond endogenous enzyme capability
Apply: add enzyme at defined dose at the appropriate process point
       (mash, fermentor pitch, fruit addition vessel)
       → allow contact time for substrate conversion
       → inactivate via heat if needed before packaging
Yield: substrate converted to target state; outcome inaccessible through mash alone
```

## Interactions
- **mash** — endogenous malt enzymes activate during the mash; exogenous additions extend or supplement; beta-glucanase must be added before beta-glucan gelation
- **fermentation-profile** — amyloglucosidase added at pitch continues converting dextrins throughout fermentation; FG is significantly lower than standard mash produces
- **adjunct** — high-adjunct grain bills (oats, rye, unmalted wheat) are primary use case for beta-glucanase
- **fruit-addition** — pectinase added with fruit improves extraction and prevents pectin haze
- **heat** — heat is both the activator of endogenous malt enzymes (in the mash) and the inactivator of exogenous enzymes (post-fermentation if needed)

## Failure Modes
- **Over-attenuation** — amyloglucosidase without calculating expected FG; beer ferments past intended dryness; unintended thin body
- **Active enzyme in package** — not heat-treating or filtering before packaging; enzyme continues activity; over-carbonation or continued fermentation in sealed container
- **Beta-glucanase too late** — added after beta-glucans have already gelled and caused a stuck sparge; timing is critical
- **Protease attacking foam proteins** — excessive Clarity Ferm degrading foam-positive proteins; reduced head retention in styles where foam matters

## Composes Into
- **exogenous-enzyme** — the L3 technique governing enzyme addition timing and protocols
- **enzyme-attenuation** — the L4 pattern using enzyme for defined fermentability control
- **fruit-addition** — pectinase as a component of fruit addition practice

## uncode.it Analog
**call** — Enzyme is `call`: it invokes a specific biochemical function on a defined substrate and returns a transformed result. Like a function `call` that executes a specific operation and returns, an enzyme addition calls a specific reaction into being — amyloglucosidase calls the glucose production pathway; Clarity Ferm calls the gluten cleavage reaction — and continues calling until inactivated. The enzyme does not change; the substrate is transformed.
