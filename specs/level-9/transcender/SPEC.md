# SPEC: transcender

## Purpose
Cross-domain application. Applies the L0-L8 model to non-software domains. Takes a domain description and generates a complete primitive hierarchy for that domain — identifying its axioms, molecules, organisms, and higher-order structures. Discovers universal patterns (composition, recursion, state, flow) that persist across domains.

## Composed From (Level 8)
- `discoverer` — autonomous exploration of the target domain's possibility space

## Composed From (Level 7)
- `genesis` — primitive generation used to create domain-specific primitives at each layer
- `federation` — cross-system coordination used to map between software and target domain hierarchies

## Composed From (Level 6)
- `factory` — assembly pipeline used to compose domain-specific primitives into higher-order constructs

## Interface (pseudocode)
```
createTranscender(options) -> Transcender

Options:
  layerCount: number                   (number of hierarchy layers to generate, default 9 to match L0-L8)
  universalPatterns: string[]          (patterns to look for, default ['composition', 'recursion', 'state', 'flow', 'constraint', 'emergence'])
  mappingStrictness: number            (0-1, how strictly to enforce mappings to existing primitives, default 0.5)
  specDetail: 'minimal' | 'standard' | 'full'  (detail level for generated specs, default 'standard')

transcender.analyze(domainSpec)                  -> Promise<DomainAnalysis>
transcender.decompose(analysis)                  -> Promise<Decomposition>
transcender.map(decomposition, existingPrimitives) -> Promise<Mapping>
transcender.generate(decomposition)              -> Promise<GeneratedSpecs>
transcender.transcriptions()                     -> Transcription[]
transcender.on(event, handler)                   -> unsubscribe
transcender.destroy()                            -> void

DomainSpec:
  name: string
  description: string
  concepts: Concept[]                  (known concepts in the domain)
  relationships: DomainRelationship[]  (how concepts relate)
  constraints: string[]                (rules / laws of the domain)
  examples: string[]                   (concrete instances to guide analysis)

Concept:
  id: string
  name: string
  description: string
  complexity: 'atomic' | 'compound' | 'emergent'

DomainRelationship:
  from: string                         (concept id)
  to: string                           (concept id)
  type: 'builds-on' | 'constrains' | 'enables' | 'transforms' | 'competes'

DomainAnalysis:
  domain: string                       (domain name)
  conceptCount: number
  identifiedPatterns: PatternMatch[]   (universal patterns found in this domain)
  complexityDistribution: Record<string, number>  (atomic/compound/emergent counts)
  suggestedLayers: number              (recommended hierarchy depth)
  confidence: number                   (0-1, confidence in the analysis)

PatternMatch:
  pattern: string                      (which universal pattern, e.g. 'composition')
  instances: string[]                  (concept ids that exhibit this pattern)
  strength: number                     (0-1, how clearly this pattern manifests)

Decomposition:
  domain: string
  layers: Layer[]                      (ordered from most fundamental to most emergent)
  crossLayerDependencies: LayerDependency[]

Layer:
  level: number                        (0-indexed, 0 = most fundamental)
  name: string                         (e.g. 'axioms', 'molecules', 'organisms', 'ecosystems')
  concepts: string[]                   (concept ids assigned to this layer)
  description: string

LayerDependency:
  fromLayer: number
  toLayer: number
  concepts: { from: string, to: string }[]

Mapping:
  domainPrimitive: string              (concept id from target domain)
  softwarePrimitive: string            (primitive id from existing L0-L8)
  similarity: number                   (0-1, structural similarity)
  description: string                  (how they correspond)

GeneratedSpecs:
  domain: string
  specs: GeneratedSpec[]
  totalGenerated: number

GeneratedSpec:
  conceptId: string
  name: string
  layer: number
  purpose: string
  composedFrom: string[]               (ids of lower-layer concepts it builds on)
  interface: string                    (pseudocode interface)
  behavior: string[]                   (behavioral rules)

Transcription:
  id: string
  domain: string
  analysis: DomainAnalysis
  decomposition: Decomposition
  mappings: Mapping[]
  specs: GeneratedSpecs
  completedAt: number

Events:
  'domain:analyzed'                    (analysis of a domain completed)
  'decomposition:complete'             (domain decomposed into layers)
  'mapping:complete'                   (mapping to existing primitives done)
  'spec:generated'                     (a single spec generated for a concept)
  'transcription:complete'             (full transcription pipeline finished)
```

## Behavior
- analyze() takes a domain specification and identifies universal patterns, complexity distribution, and recommended hierarchy depth
- analyze() throws if domainSpec is null or missing name/concepts
- analyze() scans all concepts and relationships for instances of each universal pattern (composition, recursion, state, flow, constraint, emergence)
- Complexity distribution counts how many concepts are atomic, compound, and emergent
- suggestedLayers is computed based on the complexity distribution: more emergent concepts suggest deeper hierarchies, minimum 3 layers
- Confidence is higher when the domain has clear pattern matches and well-defined relationships; lower when concepts are vague or relationships sparse
- decompose() takes an analysis and assigns concepts to layers, building the hierarchy
- decompose() throws if analysis is null or has confidence < 0.1 (domain too unclear to decompose)
- Layer 0 always contains the most atomic concepts (those with no 'builds-on' incoming relationships)
- Each subsequent layer contains concepts that build on the previous layer's concepts
- Concepts that span multiple layers are assigned to the highest applicable layer
- crossLayerDependencies track all 'builds-on' and 'enables' relationships that cross layer boundaries
- map() takes a decomposition and a set of existing software primitives, finding structural correspondences
- map() returns mappings sorted by similarity descending; only mappings with similarity >= mappingStrictness are included
- map() does not require every domain concept to have a software mapping; unmapped concepts represent genuinely novel domain ideas
- map() throws if decomposition is null
- generate() takes a decomposition and produces specs for each concept at each layer
- generate() produces specs at the detail level specified in options (minimal: purpose only, standard: purpose + interface, full: purpose + interface + behavior)
- generate() ensures composedFrom references are valid within the decomposition
- generate() throws if decomposition is null or has zero layers
- Each generated spec follows the format established by the project's existing SPEC.md files
- transcriptions() returns all completed transcriptions (full pipeline runs) sorted by completedAt descending
- A transcription is recorded when analyze() + decompose() + generate() have all been run for the same domain; map() is optional
- destroy() clears all state (analyses, decompositions, mappings, specs, transcriptions) and removes all event listeners
- destroy() on an already-destroyed transcender throws
- on() returns an unsubscribe function; calling it prevents future handler invocations
- Events are emitted synchronously within the operation that triggers them
- 'spec:generated' fires once per concept during generate(), before the full GeneratedSpecs is assembled
