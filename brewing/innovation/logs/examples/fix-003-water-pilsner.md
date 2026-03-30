---
id: fix-003
date: 2026-01-10
brewer: house
layer: 1
operator: fix
base_spec: pilsner/L8, water-chemistry/L2
prior_log: null
status: hypothesis
---

# Water chemistry rebuild from RO base for soft pilsner mouthfeel

## Observation

House tap water has SO4 at 80 ppm and moderate carbonate. Bohemian Pilsner on this water consistently
presents with a slight mineral sharpness and reduced malt softness compared to commercial references.
Water chemistry is the most likely culprit.

## Hypothesis

**Mechanism:** Pilsner mouthfeel softness requires low sulfate (<10 ppm), low carbonate (<30 ppm as CaCO3),
and Ca2+ in the 40-60 ppm range. RO base allows precise reconstruction without residual mineral
interference. High Cl:SO4 ratio (>6:1) emphasizes malt roundness and suppresses sulfurous sharpness.

**Expected delta:** Malt softness score +1.0 on 5-pt scale. Hop sharpness score -0.5. Overall
"smoothness" score improvement vs tap water batch.

## Method

Build water from RO: Ca 50 ppm, Mg 5 ppm, Na 10 ppm, Cl 60 ppm, SO4 8 ppm, HCO3 40 ppm (using CaCl2
and small lactic acid addition). Run same Bohemian Pilsner recipe (100% Pilsner malt, Saaz, WLP800)
against tap water control batch. Assess at 8 weeks lagering.
