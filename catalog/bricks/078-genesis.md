# 078 · genesis

Level 7 (Ecosystem) · family: Self-building · introduced 2026-03-19

## What it is

Factory-of-factories. Takes a domain specification and produces a specialized L6 factory. Decomposes the domain into subsystems, maps subsystems to existing primitives via known primitives list, identifies gaps (subsystems with no matching primitives), and spawns a new factory with domain-specific primitives pre-loaded.

## Interface

```
genesis(config) -> Genesis

Config:
  knownPrimitives: string[]              (available primitives for mapping)
  factoryTemplate: Partial<FactoryConfig> (template config for spawned factories)
  maxSpawned: number                     (maximum spawnable factories, default 100)

genesis.analyze(domainSpec)              -> DomainAnalysis
genesis.spawn(domainSpec, extraConfig?, existingAnalysis?)  -> Promise<SpawnedFactory>
genesis.spawned()                        -> SpawnedFactory[]
genesis.status()                         -> GenesisStatus
genesis.on(event, handler)               -> unsubscribe
genesis.destroy()                        -> void

DomainAnalysis:
  domain: string
  subsystems: Subsystem[]
  coverage: number        (0-1, fraction of subsystems with mapped primitives)
  gaps: string[]          (subsystems with no matching primitives)

Subsystem:
  name: string
  description: string
  mappedPrimitives: string[]
  gaps: string[]

SpawnedFactory:
  name: string
  domain: string
  factory: Factory
  analysis: DomainAnalysis
  spawnedAt: number

GenesisStatus:
  spawned: number
  totalSubsystems: number
  totalGaps: number

Events:
  'domain:analyzed'
  'factory:spawning', 'factory:spawned', 'factory:failed'
  'primitive:mapped', 'primitive:gap'
```

## Built from

Imports, in the TypeScript code: [factory](076-factory.md) (level 6).

## Used by

No other brick imports it.

## Rules proved

8 theorems in `proofs/lean/Uncode/Level7.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `genesis_mapped_exact`: A subsystem names exactly the known primitives among its words, each once.
- `genesis_gap_iff`: A subsystem is a gap exactly when none of its words is a known primitive.
- `genesis_coverage`: The subsystems are the sections that are not empty, in order; the covered ones and the gaps together are all of them.
- `genesis_full_coverage_iff`: Full coverage is exactly no gap.
- `genesis_initial`: A spawned factory starts with at least one primitive, each once: the default exactly when no gap gives one, else only words of the gaps that are not common words.
- `genesis_spawn`: A spec with no subsystem, or a spawn past the limit, is refused; any other spawn adds one, so the spawned ones never pass the limit.
- `genesis_status`: The status adds up the spawned analyses: a spawn adds its subsystems and its gaps.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-7/genesis` |
| Python | `implementations/python/level-7/genesis` |
| Go | `implementations/go/level-7/genesis` |
| Rust | `implementations/rust/level-7/src/genesis.rs` |
| lunna | `implementations/lunna/level-7/genesis.lunna` |
| Reasoning pattern | `implementations/reasoning/level-7/genesis` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/genesis_diff.py`, 800 cases.

## Faults found

13 rows in `BUGS.md`: 3 failed the spec as it stood, 8 were choices where the spec was silent, 2 were missing parts, 0 were wrong statements in the spec. Rows 383 to 391, 424, 438, 532, 833.

## Spec

`specs/level-7/genesis/SPEC.md`, `specs/level-7/genesis/SCENARIOS.md`
