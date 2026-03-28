---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: apply
---

# Shake — L1 Mixology Primitive

## Primitive
Agitate with ice in a shaker; chills, dilutes, aerates, and emulsifies simultaneously.

## Role
Shaking is the high-energy operation. It is used for cocktails that contain citrus juice, egg, cream, or other ingredients that benefit from aeration and emulsification. A properly shaken cocktail is ice-cold, appropriately diluted, and has a light, slightly foamy texture from aeration. The shaking time, vigor, and ice quantity determine the final dilution and temperature. Bartenders who shake everything are wrong; bartenders who shake nothing are also wrong.

## Properties
- **Duration** — 10–15 seconds standard; longer for egg white (dry-shake + wet-shake); longer = more dilution
- **Vigor** — aggressive shaking breaks ice into smaller pieces, aerates more, dilutes faster
- **Ice type** — full ice is standard; crushed ice aerates differently and produces more dilution
- **Temperature achieved** — typically -4°C to 0°C in the strained drink after 12 seconds of vigorous shaking
- **Aeration** — air incorporated during shaking produces light, slightly foamy texture and appearance

## Behavior
```
Given: cocktail ingredients in shaker with ice
Apply: seal shaker; agitate vigorously for 10–15 seconds
Yield: ice-cold liquid with 20–25% dilution; aerated texture with fine bubbles;
       ingredients emulsified; citrus integrated with spirit; served through strainer
```

## Interactions
- **ice** — ice performs chilling and dilution during shaking; fresh, cold ice is critical
- **strain** — always follows shake; separates the chilled liquid from ice shards and solids
- **dry-shake** — precedes wet shake for egg white cocktails; produces stable foam before dilution
- **temperature** — shake achieves target serving temperature and dilution simultaneously

## Failure Modes
- **Under-shaking** — insufficient chill and dilution; flavors not integrated; citrus tastes separate from spirit
- **Over-shaking** — over-dilution; drink becomes watery and flat
- **Shaking spirit-only cocktails** — introduces aeration and cloudiness inappropriate for clear, spirit-forward drinks
- **Inadequate ice** — not enough ice = rapid melting = over-dilution before target temperature
- **Weak seal** — shaker opens during shaking; mess; lost cocktail; safety hazard

## Composes Into
- **sour** — standard shaken preparation for all citrus-containing cocktails
- **dry-shake** — shake's high-energy technique adapted for egg white emulsification
- **fizz-family** — shake + strain + top with carbonation

## uncode.it Analog
**apply** — Shake is the apply primitive: it takes the cocktail ingredients (the function arguments) and applies high mechanical energy to them, producing a transformed state (cold, diluted, emulsified, aerated). Just as apply executes a function on its arguments, shake executes the transformation contract — chilling, diluting, aerating — on the ingredients. Without shake, the transformation does not occur; the ingredients remain unmixed and at room temperature.
