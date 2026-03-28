---
type: operator
symbol: model
arity: 2
layer: 4
---

# model — Brewing Algebra Operator

## Signature
```
model(process: brewing_mechanism, data: [experimental_records]) → predictive_function
```

## What It Does

Builds a predictive representation of a brewing process from accumulated experimental data. The model is a function: given specified input parameters, it predicts the output with quantified uncertainty. A well-built model allows the brewer to design a recipe on paper and predict what it will produce before brewing it.

`model` transforms accumulated experience — `fix` series results, `sense` data, derivation logs — into an explicit, queryable prediction system. Brewers who work without formal models still have implicit models (intuitions, rules of thumb, accumulated pattern recognition). `model` makes those implicit models explicit, testable, and improvable.

**Key question before applying:** Is there sufficient data to support a reliable model? A model built on 3 data points is not a model — it is an extrapolation with very high uncertainty. The minimum data requirement depends on the model's complexity (number of parameters) and the precision required. More complex models require more data.

---

## Parameters

| Parameter | What to specify |
|---|---|
| `process` | The brewing mechanism being modeled |
| `data` | The experimental records being used to fit the model |
| `model_type` | The functional form (linear, polynomial, mechanistic, machine learning) |
| `validation_method` | How the model's predictive accuracy is assessed |

---

## Classes of Brewing Models

### Physics-based (mechanistic) models
Derived from physical and chemical principles; require few data points to calibrate because the form is already known.

**Color prediction — Morey formula:**
```
SRM = 1.4922 × MCU^0.6859
MCU = Σ(malt_color_EBC × malt_weight_kg) / wort_volume_L
```
A mechanistic model with one empirical coefficient (1.4922, 0.6859) calibrated from brewing data. Predictive with ±10% accuracy for most grists.

**IBU prediction — Tinseth formula:**
```
IBU = utilization × alpha_acid_fraction × hop_mass_g × 1000 / wort_volume_L
utilization = f(boil_time, wort_gravity)
```
Mechanistic form; empirical utilization table from Tinseth's data. Calibrated on specific boiling conditions; requires adjustment for system-specific differences.

**Carbonation — Henry's Law:**
```
CO₂_dissolved = k_H × p_CO₂
k_H = f(temperature)
```
Direct physical law; no calibration required; predicts dissolved CO₂ from headspace pressure and temperature exactly.

**Attenuation — enzyme kinetics:**
```
predicted_FG = OG × (1 - apparent_attenuation_fraction)
apparent_attenuation = f(mash_temperature, mash_duration, yeast_strain, pitch_rate)
```
Partial mechanistic model; the enzyme kinetics component is known; the strain-specific attenuation fraction requires empirical calibration.

### Empirical (data-fit) models
No assumed functional form; fit directly to experimental data. Require sufficient data; may overfit if data is sparse.

**Fermentation curve model:**
```
gravity(t) = OG × e^(-k × t^n) + FG
k, n = strain-specific rate constants fitted from historical fermentation curves
```
Exponential decay model fitted to observed gravity data. After 10+ fermentations with this strain, k and n are well-characterized; the model predicts when the next fermentation will complete.

**Hop biotransformation model:**
```
thiol_ppb = f(dry_hop_rate, contact_temperature, OG_at_addition, strain_biotransformation_activity)
```
Empirical model requiring GC-MS data from multiple dry-hop experiments. Cannot be derived from first principles; must be fitted to data. Requires 10–20 data points for initial characterization.

**Sensory panel score prediction:**
```
panel_score_hop_aroma = a × dry_hop_rate + b × thiol_ppb + c × biotransformation_temp + intercept
```
Linear regression on panel score vs. measurable inputs. Simple but often predictive within the explored range.

### Calibration models (system-specific adjustments)
Adjustments that account for the specific behavior of one brewing system.

**System efficiency:**
```
actual_OG = recipe_OG × system_efficiency
system_efficiency = measured from historical data (typically 65–85%)
```

**Hop utilization correction:**
```
actual_IBU = Tinseth_IBU × system_utilization_factor
system_utilization_factor = calibrated from historical measurements (typically 0.85–1.10 × Tinseth)
```

**Volume loss per process stage:**
```
packaging_volume = boil_volume × (1 - evaporation) × (1 - trub_loss) × (1 - yeast_loss) × (1 - transfer_loss)
each factor calibrated from historical measurements
```

---

## Model Building Process

```
1. Define the prediction target (what you want to predict)
2. Identify the input variables (what you will measure and control)
3. Collect training data (fix series, historical records, sense data)
   → Minimum: 10× the number of model parameters
4. Choose a model form (mechanistic if known; empirical if not)
5. Fit the model to training data (least squares, maximum likelihood, or Bayesian)
6. Validate on held-out data (data not used in fitting)
7. Document uncertainty (confidence intervals on predictions)
8. Update as new data arrives
```

---

## Limits

**Garbage in, garbage out:** A model is only as good as its training data. Inconsistently measured data, confounded experiments, or a non-representative sample produces a model that fits its training data but fails to generalize. Data quality and experimental design are prerequisites.

**Extrapolation is dangerous:** A model calibrated on mash temperatures of 63–70°C should not be used to predict FG at 75°C. The model knows the region it was calibrated on; outside that region, it is guessing. Always check whether a prediction is within the model's calibrated range.

**Models become stale:** When the brewing system changes (new kettle, new malt supplier, new yeast propagation protocol), historical model calibrations may no longer apply. Models must be re-validated when significant process changes occur.

---

## Composes With

- `sense` — `sense` generates the data; `model` extracts the pattern; they are the data-collection and interpretation pair
- `optimize` — `model` provides the objective function that `optimize` uses to find optimal parameters
- `benchmark` — `model` predictions can be benchmarked against observed results to assess model accuracy and identify where the model fails
- `document` — the model is a summary of accumulated `document` records; `document` must precede `model`
