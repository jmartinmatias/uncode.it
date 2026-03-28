# untell.it Council

The storytelling council evaluates primitives on 5 dimensions reflecting what matters in stories that change audiences.

## Dimensions

| Dimension | Question | Gate |
|-----------|----------|------|
| **Truth** | Is it emotionally and structurally honest? Does it earn its moments? | Primary gate |
| **Coherence** | Does it integrate with the larger narrative? Are causes and effects connected? | Structural |
| **Economy** | Does it achieve maximum effect with minimum? Is every element doing two jobs? | Craft |
| **Impact** | Does it land with the intended emotional force? Will the audience remember it? | Core function |
| **Responsibility** | Does it avoid harmful stereotypes, manipulative framing, or exploitative content? | Hard gate |

## Scoring

- **Pass threshold:** average ≥4.0, no individual dimension below 3.0
- **Primary gate:** Truth — a story that isn't honest with itself fails regardless of craft
- **Hard gate:** Responsibility — harmful representation fails regardless of other scores
- **Scores:** 1.0–5.0 per dimension, one decimal place

## Usage

Each agent file is a standalone judge prompt. Run the relevant agent against a story primitive to get a scored verdict. Run all five to get a full council evaluation.

## Files

- `truth.md` — Emotional and structural honesty
- `coherence.md` — Causal integrity and internal consistency
- `economy.md` — Efficiency and purposeful use of every element
- `impact.md` — Emotional force and memorability
- `responsibility.md` — Dignity, representation, and ethical framing
