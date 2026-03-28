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
- **Sensory panel** — trained tasters; established reference standards; systematic evaluation protocols
- **Analytical instruments** — spectrophotometer (color), hydrometer/density meter, pH meter, dissolved oxygen meter, CO2/carbonation meter
- **Microbiological testing** — forced fermentation tests (pre-fermentation), plating (post-fermentation), microscopy
- **In-process sampling** — gravity checks at mash, pre-boil, and fermentation; pH at mash; DO at package
- **Finished beer specification** — defined target ranges for all measurable parameters
- **Corrective action protocol** — defined response to each type of out-of-spec result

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
