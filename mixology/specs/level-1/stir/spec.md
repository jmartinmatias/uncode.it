---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: apply
---

# Stir — L1 Mixology Primitive

## Primitive
Rotate with ice in a mixing glass; chills and dilutes without aeration; preserves clarity and silky texture.

## Role
Stirring is the low-energy, high-precision operation for spirit-forward cocktails. Where shaking aerates and emulsifies, stirring chills and dilutes without introducing air bubbles. The result is a crystal-clear, silky, cold cocktail where the spirit's character is front and center. The technique requires a bar spoon, a mixing glass, and enough ice for 30 rotations. The bartender controls the outcome by counting seconds and feeling the mixing glass temperature.

## Properties
- **Duration** — 25–35 rotations (approximately 30 seconds); adjusted based on desired dilution
- **Technique** — bar spoon traces the inner wall of the mixing glass in smooth, continuous circles; spoon back against glass
- **No aeration** — stirring does not introduce air; the liquid remains clear and dense
- **Dilution rate** — slower than shaking; requires more rotations to achieve target dilution
- **Texture** — produces silky, thick, weighted mouthfeel appropriate for spirit-forward cocktails

## Behavior
```
Given: all-spirit cocktail ingredients in mixing glass with large ice
Apply: bar spoon stirring 30 rotations; strain into chilled glass
Yield: crystal-clear, ice-cold cocktail at approximately -3°C with 20–25% dilution;
       silky mouthfeel; spirit character preserved; no air bubbles or cloudiness
```

## Interactions
- **ice** — large cubes preferred; slow dilution rate allows precise control
- **strain** — follows stir; separates the clear cocktail from ice
- **spirit** — stir is the correct technique for all-spirit cocktails where clarity and texture matter
- **temperature** — a cold mixing glass and cold ice reduce dilution required for target temperature

## Failure Modes
- **Under-stirring** — insufficient dilution; harsh, hot spirit-forward; flavors not integrated
- **Over-stirring** — over-dilution; spirit-forward cocktail becomes thin and watery
- **Stirring shaken cocktails** — citrus juice turns opaque and separates without aeration
- **Warming the mixing glass with hands** — reduces chill efficiency; requires more stirring to compensate
- **Incorrect bar spoon technique** — spinning the spoon rather than rotating it; creates turbulence and air incorporation

## Composes Into
- **old-fashioned** — classic stir preparation for spirit + sugar + bitters
- **martini-family** — stir is the traditional technique for the Martini and Manhattan
- **negroni-family** — equal parts stirred cocktails benefit from stir's silky texture

## uncode.it Analog
**apply** — Stir is also the apply primitive, but applied at low energy: it executes the chilling and diluting transformation with minimal side effects (no aeration, no emulsification). Where shake applies transformation aggressively, stir applies it gently and precisely. Both are apply — the energy parameter distinguishes them. Stir is apply with a minimal-footprint contract: transform temperature and dilution while leaving everything else unchanged.
