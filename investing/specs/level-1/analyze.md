---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: apply
---

# Analyze — L1 Investing Primitive

## Primitive
Examine an asset in depth — its business model, competitive position, financial health, management quality, and valuation — to form a view on its quality and intrinsic worth.

## Role
Analysis is the core value-producing operation of active investing. It transforms raw information (financial statements, industry reports, competitive intelligence, management interviews) into a structured view of what the asset is worth and whether it is worth owning. Good analysis is not more analysis — it is the right analysis, focused on the key variables that determine business value in this specific case. The investor who reads ten thousand pages about a mediocre business knows more about it than someone who spends two hours on a great one; more analysis of the wrong thing is worse than less analysis of the right thing.

## Properties
- **Framework application** — analysis applies an analytical framework (fundamental analysis, DCF, comparables) to a specific asset
- **Key variable identification** — the first task of analysis is identifying which 2–3 variables most determine business value; focus analysis there
- **Information asymmetry** — analysis adds value only to the extent it produces a view that differs from the market consensus; replicating consensus analysis produces consensus returns
- **Falsifiability** — the analytical output must include explicit conditions under which the investment thesis would be wrong
- **Qualitative-quantitative integration** — financial analysis and business quality assessment must be integrated; neither alone is sufficient
- **Uncertainty acknowledgment** — good analysis acknowledges what is unknown and quantifies the sensitivity of the conclusion to uncertain assumptions

## Behavior
```
Given: a candidate asset from the screening process and access to public information
Apply: systematic examination of business model, competitive position, financials, management, and valuation
Yield: a written analytical view including estimated intrinsic value, quality assessment, and explicit thesis with falsification conditions
```

## Interactions
- **screen** — screen produces candidates; analyze applies depth to each candidate
- **DCF-valuation** — the primary technique for quantitative analysis
- **fundamental-analysis** — the technique framework that structures analysis
- **thesis** — analysis produces the basis for the thesis
- **due-diligence** — analysis is the core activity within due diligence

## Failure Modes
- **Analysis paralysis** — spending so much time analyzing that no investment is ever made; perfect analysis is impossible and the attempt consumes all action
- **Confirmation analysis** — beginning analysis with a conclusion and finding evidence that supports it; motivated reasoning produces biased outputs
- **Depth without focus** — comprehensive analysis of irrelevant details while missing the key variable (e.g., analyzing every product line while missing that the competitive moat is eroding)
- **Expert overconfidence** — becoming so deeply knowledgeable about an investment that judgment about its quality deteriorates through familiarity bias

## Composes Into
- **due-diligence** — analysis is the central activity within due diligence
- **thesis** — analysis produces the basis for the investment thesis
- **investment-thesis** — the pattern that formalizes the output of analysis
- **research-process** — analysis is the core stage of the research process

## uncode.it Analog
**apply** — Analyze is `apply`: it takes the analytical framework (the function) and applies it to the specific asset (the argument), producing a view (the result). Like `apply(framework, asset)`, analyze produces a result whose quality depends entirely on the quality of both the framework and the data. Apply without a good function produces garbage; analyze without a good framework produces noise.
