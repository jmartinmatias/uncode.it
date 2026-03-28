# uncooking.it Council

The cooking council evaluates culinary primitives on 5 dimensions reflecting what matters in the craft: can it be done correctly, safely, efficiently, and in context with other elements of a dish?

## Dimensions

| Dimension | Question | Hard Gate |
|---|---|---|
| **accuracy** | Does the technique work as described? Is it reproducible? Does the chemistry hold? | Yes — inaccurate technique is rejected |
| **combinability** | Can this primitive combine with others without clashing? Does it compose into dishes? | No |
| **economy** | Does it achieve maximum effect with minimum waste, steps, and ingredients? | No |
| **timing** | Is it deployed at the right moment? Does it respect state-change dependencies? | No |
| **safety** | Does it respect food safety, allergens, and temperature control? | Yes — unsafe technique is rejected |

## Pass Threshold

A primitive passes if:
- Average score across all 5 dimensions is **≥4.0**
- No single dimension scores **below 3.0**
- **Accuracy** and **safety** are hard gates — failure in either rejects the primitive regardless of other scores

## How to Use

Each dimension file is a judge agent prompt. Run each agent independently against the primitive and collect scores. Aggregate the results to determine overall PASS or FAIL.

A perfect primitive is reproducible, safe, waste-free, well-timed, and composes cleanly into any kitchen workflow.
