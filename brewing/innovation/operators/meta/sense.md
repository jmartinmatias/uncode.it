---
type: operator
symbol: sense
arity: 2
layer: 4
---

# sense — Brewing Algebra Operator

## Signature
```
sense(variable: process_parameter, resolution: measurement_frequency | precision | instrument) → monitored_process
```

## What It Does

Instruments a process variable at higher resolution than previously practiced. The act of measurement changes what can be controlled: a variable that was previously estimated, inferred, or not tracked at all becomes a precisely monitored parameter that can be responded to in real time.

`sense` is a meta-operator — it does not change the recipe, it changes the information available to the brewer making recipe decisions. By measuring something that was not measured before, or by measuring it more precisely or more frequently, the brewer gains the ability to make decisions that were previously impossible.

**Key question before applying:** What decisions would this measurement enable that are currently unavailable? If the data from a new sensor produces no actionable response — if the brewer would not change anything based on what they learn — the sensor produces noise, not knowledge. Measurement is only productive when it enables a decision.

---

## Parameters

| Parameter | What to specify |
|---|---|
| `variable` | The process parameter being measured |
| `resolution` | Precision (significant figures), frequency (continuous, hourly, daily), and instrument (inline, offline, manual) |
| `decision_enabled` | What actionable decision the measurement makes possible |

---

## Measurement Dimensions

### What can be measured and what it enables

| Variable | Measurement method | Resolution upgrade | Decision enabled |
|---|---|---|---|
| pH | Inline pH electrode (continuous) | pH ±0.05 every minute vs. once per day manually | Detect souring onset, MLF activity, acidification rate in real time |
| Dissolved oxygen (DO) | Inline DO probe | ppb-level continuous vs. spot checks | Catch oxygen pickup at any transfer point; target <20 ppb for NEIPA |
| Specific gravity | Inline density meter (e.g., Anton Paar) | Continuous gravity curve vs. daily hydrometer | Detect fermentation stall, predict terminal gravity, optimize dry-hop timing |
| Temperature | Multi-point thermocouples | Every zone of a large fermenter, continuous | Detect temperature stratification; verify glycol coverage; prevent hot spots |
| Pressure | Inline pressure transducers | Continuous vs. manual gauge reading | Spunding valve management; CO₂ retention during dry-hop; over-pressure detection |
| Yeast cell count | Hemocytometer + microscopy vs. flow cytometry | Accuracy and speed | Precise pitch rate; viability quantification |
| Volatile compounds (esters, thiols) | GC-MS (gas chromatography–mass spectrometry) | ppt-level thiol detection | Verify 3-MH/3-MHA production; quantify ester profile; detect off-flavor compounds below sensory threshold |
| Turbidity / haze | Inline nephelometer | NTU continuous vs. visual assessment | NEIPA haze development monitoring; flocculation tracking |
| IBU / polyphenols | Spectrophotometric analysis | Quantified vs. calculated from recipe | Verify hop utilization; detect polyphenol contribution from dry-hop |
| Alcohol content | Distillation + hydrometer vs. NIR analysis | Rapid and precise ABV | Accurate ABV labeling; alcohol development tracking |
| Microbial population | qPCR (quantitative PCR) | Species-level identification and quantification | Distinguish Saccharomyces, Lactobacillus, Brett, Pediococcus in mixed fermentation |

### Resolution types

**Temporal resolution** — measurement frequency:
- Daily manual sample: 24-hour lag before detecting changes
- Hourly automated sample: 1-hour lag
- Continuous inline: real-time detection

**Precision resolution** — measurement accuracy:
- Hydrometer: ±0.002 SG
- Refractometer (with wort correction): ±0.001–0.003 SG
- Inline density meter (Anton Paar): ±0.0001 SG

**Spatial resolution** — where in the vessel the measurement is taken:
- Single probe: one-point data; assumes vessel is uniform
- Multi-point probe array: detects stratification, gradients, and variation across the vessel volume

---

## Sense as Learning Infrastructure

The most important function of `sense` is not process control — it is learning. A brewery that measures the same variable across 50 batches accumulates empirical data that changes what it knows:

- 50 fermentation curves reveal the shape of a healthy vs. stressed fermentation for this yeast in this wort
- 50 DO measurements at each transfer reveal where the oxygen pickup is happening in the production line
- 50 pH traces during spontaneous fermentation reveal the souring organism succession timeline

This accumulated data is the foundation for `model` and `optimize`. Without `sense`, `model` has no input data; without `model`, `optimize` has nothing to optimize.

---

## Limits

**Sensor accuracy degrades:** Inline pH probes drift and require regular calibration. DO probes foul. Temperature probes drift after repeated thermal cycles. Sensor data is only reliable if maintenance schedules are followed and calibration is documented. Uncalibrated sensors produce false precision.

**Data without analysis is noise:** Collecting continuous pH, DO, gravity, and temperature data from every fermentation produces large datasets. Without analysis — trending, anomaly detection, correlation with outcomes — the data is not converted into knowledge. `sense` must be paired with `document` and `model` to be productive.

**Sensor limitations at biological complexity:** Some of the most important variables in brewing cannot be measured directly with current commercial instruments: specific ester concentrations (require laboratory GC), specific thiol precursor conversion (require specialized analytical), microflora population dynamics (require qPCR or sequencing). The most interesting questions are often the least measurable ones.

---

## Composes With

- `model` — `sense` provides the data; `model` extracts the pattern; together they produce predictive capability
- `optimize` — `sense` provides the feedback signal that `optimize` uses to evaluate and adjust parameters
- `document` — `sense` without `document` produces data that cannot be recalled or analyzed; every sensor reading should be logged to the derivation record
- `fix` — `sense` makes `fix` experiments more informative: a `fix(yeast_strain)` series with continuous gravity monitoring produces a fermentation kinetics comparison across strains, not just final gravity comparison
