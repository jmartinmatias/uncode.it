# SPEC: genesis

## Purpose
Factory-of-factories. Takes a domain specification and produces a specialized L6 factory. Decomposes the domain into subsystems, maps subsystems to existing primitives via known primitives list, identifies gaps (subsystems with no matching primitives), and spawns a new factory with domain-specific primitives pre-loaded.

## Composed From (Level 6)
- `factory` + `council` + `evolver` — the spawned factory template

## Composed From (Level 5)
- `agent` — domain decomposition intelligence

## Composed From (Level 4)
- `task-engine` — factory construction DAG

## Interface (pseudocode)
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

## Behavior
- analyze() decomposes a domain spec into subsystems by splitting on sentence/line boundaries
- Each subsystem's words are matched against the known primitives set (case-insensitive)
- Subsystems with no matching primitives are recorded as gaps
- Coverage = (subsystems with at least one mapped primitive) / total subsystems
- Domain name is extracted from the first line/sentence of the spec, sanitized to alphanumeric/spaces/hyphens, capped at 50 chars
- analyze() emits primitive:mapped for each match and primitive:gap for each gap
- spawn() calls analyze() (or uses provided existingAnalysis), then creates an L6 factory
- Spawned factory name is auto-generated: "factory-{domain}-{timestamp}"
- Gap primitives are extracted from gap descriptions and used as the factory's initial primitive set
- If no gaps found, factory starts with ["domain-core"] as default primitive
- Factory config merges factoryTemplate with any extraConfig overrides
- spawn() throws if domainSpec is empty
- spawn() throws if maxSpawned limit reached
- If factory creation fails, factory:failed event is emitted and error is re-thrown
- spawned() returns a copy of all spawned factories
- status() aggregates: total spawned, total subsystems across all spawned, total gaps across all spawned
- destroy() clears spawned factories list and event handlers

## Rules proved (29 Nov 2026)
Proved in Lean (`genesis_*` in `proofs/lean/Uncode/Level7.lean`) on a model of the analysis: a spec
is its sections, each a list of words; a section with no word is not a subsystem. A subsystem names
the known primitives among its words; a gap stands for its first word that is not a common word.
How text is cut into sentences and words, the domain name, the factory itself and the events are
outside the model. The code is tested against these rules.
- **A subsystem names exactly the known primitives among its words, each once;** it is a gap exactly when it names none.
- **The covered subsystems and the gaps are all of them;** full coverage is exactly no gap.
- **A spawned factory starts with at least one primitive, each once:** "domain-core" exactly when no gap gives one, else only words of the gaps that are not common words.
- **A spec with no subsystem, or a spawn past `maxSpawned`, is refused;** the spawned factories never pass the limit.
- **The status adds up the spawned analyses.**

Choices made (29 Nov 2026): a subsystem's primitives come in the order they are named; a gap's
primitive is its first word of letters that is not one of the common words (the list TypeScript
had), in small letters; a spec that is not empty as text but gives no subsystem (only dots) is
refused like an empty one.

**What a subsystem is (6 Dec 2026).** A sentence (the text between dots or line ends) is a
subsystem when it holds a word: at least one letter or digit. Its length does not matter. Before, a
sentence had to be longer than 3 characters, so the specs "CRM", "API" and "CRM.\nETL." were refused
as having no subsystem, and a longer sentence of signs only ("----") was a subsystem and a gap. A
spec is refused only when none of its sentences holds a word. This is the model's own rule ("a
section with no word is not a subsystem"; the model does not count letters).

### The code against the definition itself (29 Nov 2026)
`scripts/genesis_diff.py` runs the definition, through Lean's interpreter (`proofs/lean/diff/GenesisDiff.lean`),
beside the genesis in Python, TypeScript and Go, on random specs written as text (words in capitals
now and then, a comma or a space between words, empty sentences, specs of only dots, the empty
spec), with analyses, spawns past the limit and status. The subsystems' primitives, the coverage,
the gaps and the first primitives a factory gets must agree. In the test suite: 800 cases, all three
agree, and on two more seeds. The old code agreed on 130 cases of 800 in Python, 422 in TypeScript
and 156 in Go. Of 17 planted faults, 16 were caught on 300 cases, three only once specs of dots were
in the cases. The one missed lets a section of three letters or fewer be a subsystem in Python: the
model does not count letters.

### Fixed (29 Nov 2026, each shown by a test that fails on the old code)
- **All three: a spec with no subsystem spawned a factory; a primitive named twice came twice (Python: in a random order).**
- **Python and Go: a gap's primitive was its first word, even "the"; the domain name was not cleaned; there was no `destroy()` and no spawning from an analysis made before.**
- **Python: there was no spawn limit, and the factory template was not used. Go: spawns at once could pass the limit, and a failed builder sent no `factory:failed`.**
