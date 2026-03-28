---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: test-suite
---

# Quality Control — L6 Brewing Primitive

## Primitive
The integrated system of sensory evaluation, analytical measurement, and microbiological testing that ensures every batch of beer meets specification before leaving the brewery.

## Role
Quality control is the system that makes the gap between intent and reality visible. The brewer intends a beer with specific gravity, color, carbonation, pH, and flavor character; quality control measures whether that intention was achieved and catches deviations before they reach the consumer. A complete QC system has three layers: sensory (trained tasters evaluating samples against reference standards), analytical (instruments measuring gravity, pH, dissolved oxygen, carbonation, color), and microbiological (microscopy, ATP testing, plating for contamination). Each layer catches different classes of failure. The investment in QC is a direct investment in the brewery's reputation — every defective beer that reaches a consumer costs brand equity that takes years to rebuild.

## Properties
- **Sensory panel protocol** — trained tasters evaluate samples against a reference standard in standardized conditions (neutral temperature, no competing aromas, identical glassware, blind presentation); structured evaluation using the Beer Flavor Wheel (Meilgaard, 1979; updated BJCP Flavor Map) provides consistent vocabulary; triangle testing (identify which of three samples is different, two identical) is more sensitive than side-by-side comparison and is used when detecting subtle batch differences or validating recipe changes
- **Analytical instrumentation** — density meter or hydrometer (gravity: ±0.001 SG precision required); pH meter calibrated against two-point buffer (4.0 and 7.0 pH); dissolved oxygen meter (electrochemical or optical, <1 ppb resolution required for meaningful packaging QC); carbonation meter (pressure + temperature method or inline CO₂ sensor); spectrophotometer for SRM color (reference at 430 nm wavelength, 1 cm path length); turbidity meter (NTU or EBC) for haze monitoring
- **Forced fermentation test** — wort sample is fermented at elevated temperature (30–35°C) with excess yeast (5–10% slurry by volume) for 24–48 hours; result is an accelerated approximation of final terminal gravity; used to predict expected FG before primary fermentation completes and to identify underattenuation risk before it occurs; standard practice in commercial breweries to catch recipe or yeast health issues within 48 hours of pitching rather than after 14 days
- **Microbiological testing** — ATP bioluminescence (instant contamination detection — any cellular debris produces light in a luminometer, relative light units correlate with contamination load; useful for surface swabs and CIP verification); plate counting (pour plates or membrane filtration on selective media, 48–72 hour incubation; quantifies bacterial colony-forming units); microscopy (cell counts, viability via methylene blue staining, contamination identification); PCR (definitive identification of Lactobacillus, Pediococcus, Brett, wild yeast by genetic signature)
- **In-process sampling schedule** — mash pH (15 minutes post-rest; target 5.2–5.4); pre-boil gravity and volume; post-boil gravity and volume; wort DO at pitching (target <100 ppb); fermentation gravity at 24h, 48h, and terminal (two consecutive 48h readings ±0.001 SG); diacetyl check (forced diacetyl test at 60°C, 10–15 min); conditioning gravity, pH, DO; DO at packaging fill; carbonation at package
- **Finished beer specification** — complete numerical targets for every measurable parameter: OG, FG, ABV, SRM color, IBU (calculated), pH, CO₂ volumes, DO at fill, turbidity (NTU), sensory PASS/FAIL; documented in the recipe management system linked to each batch record; deviation from spec triggers corrective action protocol before release approval
- **Corrective action protocol** — documented response for each failure mode: over-carbonation (controlled venting, re-check, adjust service pressure), off-flavor (sensory investigation by source — mash, fermentation, packaging — before deciding blend, rework, or dump), microbiological contamination (trace to source using CIP records and ATP swabs; quarantine batch until species identified)
- **Hold-and-release procedure** — no beer is packaged or shipped without QC release authorization; sensory and analytical data are reviewed against specification; a designated QC authority (head brewer or QC manager) provides formal release; this is the control that prevents defective beer from reaching the consumer and the single most important business protection in the QC system

## Behavior
```
Given: in-process or finished beer; specification with defined acceptable ranges
Apply: sensory evaluation; analytical measurement; microbiological testing
Yield: pass/fail determination against specification; corrective action triggered for failures
```

## Interactions
- **process-consistency** — QC is how process consistency is measured
- **off-flavor-diagnosis** — sensory QC generates the raw data for off-flavor diagnosis
- **packaging-line** — DO measurement at package is a critical QC checkpoint

## Failure Modes
- **No sensory baseline** — no reference beer established; tasters cannot calibrate
- **Instrument calibration neglect** — uncalibrated pH or DO meters; false readings; missed defects
- **Releasing out-of-spec beer** — economic pressure overrides QC verdict; brand damage
- **QC without feedback** — measuring but not correcting; process not improved; same defects recur

## Composes Into
- **process-consistency** — QC is the measurement system that enables consistency
- **recipe-management** — QC results drive recipe adjustments

## uncode.it Analog
**test-suite** — Quality control is the `test-suite` primitive: the systematic application of defined tests to verify that outputs match specifications and that failures are caught before release. Like a `test-suite` that runs assertions against code behavior and fails the build when they are not met, the QC system runs assertions against beer at multiple stages and blocks release when specifications are not met.
